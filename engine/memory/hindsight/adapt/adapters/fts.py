# -*- coding: utf-8 -*-
"""转接能力：L1 本地 FTS 粗筛（memory_fts_search）。

逻辑与原 fts/fts_mcp_server.py 完全一致，仅从"独立 server"改成"适配层里的一个插件"。
只读：以 sqlite read-only 打开索引，不暴露任何写工具；索引异常一律返回
指向 Hindsight recall 的回退提示，主召回链路永不被拖坏。
"""
import datetime
import json
import os
import sqlite3
import subprocess
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_HINDSIGHT_DIR = os.path.dirname(os.path.dirname(_HERE))
_FTS_DIR = os.path.join(_HINDSIGHT_DIR, "fts")
if _FTS_DIR not in sys.path:
    sys.path.insert(0, _FTS_DIR)

from hindsight_fts import DB_PATH, search  # noqa: E402

PYTHON = sys.executable
SYNC_INTERVAL = 60  # lazy incremental sync: refresh if index older than this
_last_sync_attempt = 0.0

TOOL_NAME = "memory_fts_search"
TOOL_DESCRIPTION = (
    "L1 本地 FTS 粗筛：在指定 assistant bank 的记忆索引里做关键词检索，"
    "返回 [{memory_id, snippet, score}]，零模型 token。"
    "开场记忆注入优先用本工具；命中不足（<3 条或 score 普遍低）时再 fallback 到 Hindsight recall 做语义精查。"
    "bank_id 用 banks 列表里的真实 id（如 assistant:nordrassil）。"
)
TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "bank_id": {"type": "string", "description": "目标 bank id，如 assistant:nordrassil"},
        "query": {"type": "string", "description": "检索词（关键词式，≥3 字符效果最好）"},
        "limit": {"type": "integer", "description": "返回条数，默认 5", "default": 5},
    },
    "required": ["bank_id", "query"],
}


def maybe_lazy_sync():
    """Incremental-sync stand-in for the (admin-gated) per-minute task.

    Runs `hindsight_fts.py sync` when the index is stale; any failure is
    swallowed — the read path falls back to the existing index or errors
    with a recall hint, never breaking the caller.
    """
    global _last_sync_attempt
    if time.time() - _last_sync_attempt < SYNC_INTERVAL:
        return
    _last_sync_attempt = time.time()
    try:
        age = None
        if os.path.exists(DB_PATH):
            con = sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"),
                                  uri=True, timeout=3)
            row = con.execute("SELECT v FROM meta WHERE k='last_sync'").fetchone()
            con.close()
            if row:
                t = datetime.datetime.strptime(row[0], "%Y-%m-%dT%H:%M:%S")
                age = time.time() - t.timestamp()
        if age is None or age > SYNC_INTERVAL:
            subprocess.run([PYTHON, "-I", "hindsight_fts.py", "sync"],
                           cwd=_FTS_DIR, timeout=60,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def register(registry):
    @registry.tool(name=TOOL_NAME, description=TOOL_DESCRIPTION, input_schema=TOOL_SCHEMA)
    def memory_fts_search(args):
        maybe_lazy_sync()
        bank_id = str(args["bank_id"])
        query = str(args["query"])
        limit = int(args.get("limit") or 5)
        results = search(bank_id, query, limit)
        if not results:
            # Zero hits must route the caller to recall — never silent empty.
            return ("%s: 0 hits for %r in %s — fallback to Hindsight recall"
                    % (TOOL_NAME, query, bank_id), True)
        return json.dumps(results, ensure_ascii=False), False
