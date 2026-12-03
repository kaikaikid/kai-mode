# -*- coding: utf-8 -*-
"""转接能力：L1 本地 FTS 粗筛（memory_fts_search）＋显式同步（memory_fts_sync）。

R10：读接口纯读——
- 不 spawn 子进程、不写盘、不等同步（旧 lazy 同步已删除）；
- stale 只报告（index_stale + age），修索引是调用方的显式动作；
- limit 收敛到 1..50，越界稳定拒绝（is_error=True），不透成无限制查询。

逻辑与原 fts/fts_mcp_server.py 一致，仅从"独立 server"改成"适配层里的插件"。
索引异常一律返回指向 Hindsight recall 的回退提示，主召回链路永不被拖坏。
"""
import datetime
import json
import os
import sqlite3
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_HINDSIGHT_DIR = os.path.dirname(os.path.dirname(_HERE))
_FTS_DIR = os.path.join(_HINDSIGHT_DIR, "fts")
if _FTS_DIR not in sys.path:
    sys.path.insert(0, _FTS_DIR)

from hindsight_fts import DB_PATH, LIMIT_MAX, LIMIT_MIN, search  # noqa: E402

PYTHON = sys.executable

# 索引新鲜度阈值（秒）：meta.last_sync/last_full_rebuild 距今超过它即报 stale。
# 阈值只是"报告线"不是"动作线"——读路径永远不触发同步。
INDEX_STALE_AFTER_SEC = 300

TOOL_NAME = "memory_fts_search"
TOOL_DESCRIPTION = (
    "L1 本地 FTS 粗筛：在指定 assistant bank 的记忆索引里做关键词检索，"
    "纯读（不触发同步、不写盘）。返回 envelope "
    '{"results": [{memory_id, snippet, score}], "index_stale": bool, ...}，零模型 token。'
    "开场记忆注入优先用本工具；命中不足（<3 条或 score 普遍低）时再 fallback 到 Hindsight recall 做语义精查；"
    "index_stale=true 表示索引过期，结果仅供参考，修索引请调 memory_fts_sync（显式）。"
    "bank_id 用 banks 列表里的真实 id（如 assistant:nordrassil）。"
)
TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "bank_id": {"type": "string", "description": "目标 bank id，如 assistant:nordrassil"},
        "query": {"type": "string", "description": "检索词（关键词式，≥3 字符效果最好）"},
        "limit": {"type": "integer", "description": "返回条数，1..50，默认 5",
                  "default": 5, "minimum": 1, "maximum": 50},
    },
    "required": ["bank_id", "query"],
}

SYNC_TOOL_NAME = "memory_fts_sync"
SYNC_TOOL_DESCRIPTION = (
    "显式维护 L1 FTS 索引（增量 sync）：读路径（memory_fts_search）永远不调它；"
    "由 job/人工在明确时机调用。返回 hindsight_fts.py sync 的回执 JSON。"
)
SYNC_TOOL_SCHEMA = {"type": "object", "properties": {}}

# 依赖注入点：默认走子进程跑 hindsight_fts.py sync；测试可 set_sync_runner 换掉，
# 读路径单测从不需要起进程。
_SYNC_RUNNER = None


def set_sync_runner(fn):
    """注入/替换 sync 执行器（fn() -> (text, is_error)）。传 None 恢复默认。"""
    global _SYNC_RUNNER
    _SYNC_RUNNER = fn


def _default_sync_runner():
    import subprocess
    try:
        proc = subprocess.run(
            [PYTHON, "-I", "hindsight_fts.py", "sync"],
            cwd=_FTS_DIR, timeout=120,
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        return proc.stdout.strip() or "{} (no output)", proc.returncode != 0
    except Exception as e:
        return "%s failed: %s" % (SYNC_TOOL_NAME, e), True


def _meta_value(name):
    """只读 meta 表。读不到返回 None（调用方判 stale），绝不写盘。"""
    try:
        con = sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"),
                              uri=True, timeout=3)
        try:
            row = con.execute("SELECT v FROM meta WHERE k=?", (name,)).fetchone()
        finally:
            con.close()
        return row[0] if row else None
    except Exception:
        return None


def index_staleness(now=None):
    """纯读新鲜度：返回 (stale: bool, detail: str|None)。不写盘、不起进程。

    last_sync 与 last_full_rebuild 取较新者为"上次维护"；都没有/读不出/
    解析失败一律判 stale（宁可多报一次，不让调用方以为索引是新鲜的）。
    """
    now = now if now is not None else time.time()
    if not os.path.exists(DB_PATH):
        return True, "fts index missing"
    stamps = []
    for key in ("last_sync", "last_full_rebuild"):
        raw = _meta_value(key)
        if not raw:
            continue
        try:
            stamps.append(datetime.datetime.strptime(raw, "%Y-%m-%dT%H:%M:%S").timestamp())
        except ValueError:
            continue
    if not stamps:
        return True, "no last_sync/last_full_rebuild in meta"
    age = now - max(stamps)
    if age > INDEX_STALE_AFTER_SEC:
        return True, "index age %.0fs exceeds %ds" % (age, INDEX_STALE_AFTER_SEC)
    return False, None


def _check_limit(limit):
    """limit 收敛 1..50；越界/非整数返回错误文本（稳定拒绝，不钳制）。"""
    if isinstance(limit, (bool, float)):
        return None, ("limit 必须是 1..%d 的整数，收到 %r"
                      % (LIMIT_MAX, limit))
    try:
        n = int(limit)
    except (TypeError, ValueError):
        return None, ("limit 必须是 1..%d 的整数，收到 %r"
                      % (LIMIT_MAX, limit))
    if not (LIMIT_MIN <= n <= LIMIT_MAX):
        return None, ("limit 越界：%r（允许 %d..%d），已拒绝（不做无限制查询）"
                      % (limit, LIMIT_MIN, LIMIT_MAX))
    return n, None


def register(registry):
    @registry.tool(name=TOOL_NAME, description=TOOL_DESCRIPTION, input_schema=TOOL_SCHEMA)
    def memory_fts_search(args):
        # 纯读：无 lazy 同步、无 subprocess、无写盘。
        bank_id = str(args["bank_id"])
        query = str(args["query"])
        limit, err = _check_limit(args.get("limit", 5))
        if err is not None:
            return ("%s: %s" % (TOOL_NAME, err), True)
        results = search(bank_id, query, limit)
        stale, detail = index_staleness()
        if not results:
            # Zero hits must route the caller to recall — never silent empty.
            msg = ("%s: 0 hits for %r in %s — fallback to Hindsight recall"
                   % (TOOL_NAME, query, bank_id))
            if stale:
                msg += " (index stale: %s)" % detail
            return (msg, True)
        return (json.dumps({"results": results, "index_stale": stale,
                            "stale_detail": detail}, ensure_ascii=False), False)

    @registry.tool(name=SYNC_TOOL_NAME, description=SYNC_TOOL_DESCRIPTION,
                   input_schema=SYNC_TOOL_SCHEMA)
    def memory_fts_sync(args):  # noqa: ARG001
        # 显式维护入口：唯一会写索引的地方。读路径永不调用。
        runner = _SYNC_RUNNER or _default_sync_runner
        return runner()
