# -*- coding: utf-8 -*-
"""转接能力：资源溯源索引（WikiTrace 落地 P4）。

问题：资源（图片、图稿、素材、外部链接）散落在各项目目录，事后无法回答
「这张图是哪来的、依据哪几条记忆、属于哪个项目」。Hindsight 的 memory unit
只记文字事实，不记文件级溯源；把溯源塞进人物仓库又会违反
`roles/memory-bank-policy.md` 的项目事实红线。

做法：独立一个只记录"资源 <-> 证据记忆 <-> 项目"三元关系的本地索引，
不侵入 Hindsight 本体、不改原生工具、不写入任何 assistant bank。
写：memory_wikitrace_link（登记一条溯源）
读：memory_wikitrace_trace（按资源 / 证据记忆 / 项目 + 关键词反查）

边界（硬约束）：
- 本模块只建自己的 sqlite，不读也不写 Hindsight 数据库；
- 一条溯源只挂 bank_id（项目库或团队库），不允许挂 assistant:* 人物仓库
  （人物仓库收"关于这个人"的事实，不收资源出处）；
- 路径类资源的 asset_key 一律 normcase(abspath)，跨大小写与相对路径可比。
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
import uuid

TOOL_LINK = "memory_wikitrace_link"
TOOL_TRACE = "memory_wikitrace_trace"

DEFAULT_DB = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")),
    "OpenBot",
    "hindsight-wikitrace",
    "wikitrace.sqlite3",
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS trace (
    trace_id     TEXT PRIMARY KEY,
    asset_key    TEXT NOT NULL,
    asset_kind   TEXT NOT NULL DEFAULT 'file',
    bank_id      TEXT NOT NULL,
    project_id   TEXT,
    memory_ids   TEXT NOT NULL DEFAULT '[]',
    evidence     TEXT,
    title        TEXT,
    note         TEXT,
    tags         TEXT NOT NULL DEFAULT '[]',
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS trace_asset  ON trace(asset_key);
CREATE INDEX IF NOT EXISTS trace_bank   ON trace(bank_id);
CREATE INDEX IF NOT EXISTS trace_project ON trace(project_id);
"""

PERSON_BANK_PREFIX = "assistant:"


def _db_path() -> str:
    return os.environ.get("WIKITRACE_DB") or DEFAULT_DB


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def _connect() -> sqlite3.Connection:
    path = _db_path()
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    con = sqlite3.connect(path, timeout=5)
    con.executescript(SCHEMA_SQL)
    return con


def _asset_key(raw: str, kind: str) -> str:
    """资源键规范化：路径类走 normcase+abspath，其他原样去空白。"""
    raw = str(raw or "").strip()
    if not raw:
        raise ValueError("asset 不能为空")
    if kind == "file":
        return os.path.normcase(os.path.abspath(raw))
    return raw


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value] if value.strip() else []
    return [str(v).strip() for v in value if str(v).strip()]


def _row_to_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    for k in ("memory_ids", "tags"):
        try:
            d[k] = json.loads(d.get(k) or "[]")
        except Exception:
            d[k] = []
    return d


def register(registry):
    @registry.tool(
        name=TOOL_LINK,
        description=(
            "登记一条资源溯源：资源（文件路径/素材 id/链接）出自哪个项目、依据哪几条记忆。"
            "用于素材复用前追出处、跨项目引用前查冲突。"
            "bank_id 用项目库或团队库（kai-mode / kai-studio / agent-30bc9422），"
            "不要用 assistant:* 人物仓库。重复登记同一资源+同一 bank 时更新原条目而非新增。"
        ),
        input_schema={
            "type": "object",
            "properties": {
                "asset": {"type": "string", "description": "资源：本地文件绝对路径、素材 id 或 URL"},
                "asset_kind": {
                    "type": "string",
                    "description": "资源类型：file / image / url / other，默认 file",
                    "default": "file",
                },
                "bank_id": {"type": "string", "description": "归属 bank：项目库或团队库，如 kai-studio"},
                "project_id": {"type": "string", "description": "项目 id（跨项目溯源用），可空"},
                "memory_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "这条资源依据的记忆 id 列表（Hindsight memory unit id）",
                },
                "evidence": {"type": "string", "description": "证据文件或链接（设计稿、需求单、页面地址）"},
                "title": {"type": "string", "description": "人类可读标题"},
                "note": {"type": "string", "description": "补充说明"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "标签，用于资源逻辑组归类（如 illustration-brand）",
                },
            },
            "required": ["asset", "bank_id"],
        },
    )
    def memory_wikitrace_link(args):
        try:
            kind = str(args.get("asset_kind") or "file").strip() or "file"
            key = _asset_key(args.get("asset"), kind)
            bank_id = str(args.get("bank_id") or "").strip()
            if not bank_id:
                return ("%s: bank_id 不能为空" % TOOL_LINK, True)
            if bank_id.startswith(PERSON_BANK_PREFIX):
                return (
                    "%s: %s 是人物仓库，不收资源出处；请用项目库（如 kai-studio）或团队库"
                    % (TOOL_LINK, bank_id),
                    True,
                )
            memory_ids = _as_list(args.get("memory_ids"))
            tags = _as_list(args.get("tags"))
            project_id = (str(args.get("project_id")).strip() or None) if args.get("project_id") else None
            now = _now()
            con = _connect()
            try:
                row = con.execute(
                    "SELECT trace_id FROM trace WHERE asset_key=? AND bank_id=?",
                    (key, bank_id),
                ).fetchone()
                if row:
                    trace_id = row[0]
                    # 部分更新：未传的字段保留原值，避免二次登记把 tags/evidence 清空
                    sets, params = ["asset_kind=?"], [kind]
                    if args.get("project_id") is not None:
                        sets.append("project_id=?")
                        params.append(project_id)
                    if args.get("memory_ids") is not None:
                        sets.append("memory_ids=?")
                        params.append(json.dumps(memory_ids, ensure_ascii=False))
                    if args.get("tags") is not None:
                        sets.append("tags=?")
                        params.append(json.dumps(tags, ensure_ascii=False))
                    for col in ("evidence", "title", "note"):
                        if args.get(col) is not None:
                            sets.append("%s=?" % col)
                            params.append(args.get(col))
                    sets.append("updated_at=?")
                    params.append(now)
                    params.append(trace_id)
                    con.execute(
                        "UPDATE trace SET %s WHERE trace_id=?" % ", ".join(sets),
                        params,
                    )
                    action = "updated"
                else:
                    trace_id = "wt-" + uuid.uuid4().hex[:16]
                    con.execute(
                        "INSERT INTO trace (trace_id, asset_key, asset_kind, bank_id, project_id,"
                        " memory_ids, evidence, title, note, tags, created_at, updated_at)"
                        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (
                            trace_id,
                            key,
                            kind,
                            bank_id,
                            project_id,
                            json.dumps(memory_ids, ensure_ascii=False),
                            args.get("evidence"),
                            args.get("title"),
                            args.get("note"),
                            json.dumps(tags, ensure_ascii=False),
                            now,
                            now,
                        ),
                    )
                    action = "created"
                con.commit()
            finally:
                con.close()
            return json.dumps(
                {
                    "trace_id": trace_id,
                    "action": action,
                    "asset_key": key,
                    "bank_id": bank_id,
                    "memory_ids": memory_ids,
                    "tags": tags,
                },
                ensure_ascii=False,
            ), False
        except Exception as exc:  # noqa: BLE001
            return ("%s: %s" % (TOOL_LINK, exc), True)

    @registry.tool(
        name=TOOL_TRACE,
        description=(
            "查资源溯源：按 asset（资源）或 memory_id（证据记忆）或 bank_id+关键词反查"
            "「这条资源出自哪个项目、依据哪几条记忆」。至少给 asset 或 memory_id 之一。"
            "返回 [{trace_id, asset_key, bank_id, project_id, memory_ids, title, tags, updated_at}]。"
        ),
        input_schema={
            "type": "object",
            "properties": {
                "asset": {"type": "string", "description": "资源路径/id/URL，按 asset 精确匹配"},
                "asset_kind": {"type": "string", "description": "asset 的类型，默认 file", "default": "file"},
                "memory_id": {"type": "string", "description": "反查：哪条记忆关联了资源"},
                "bank_id": {"type": "string", "description": "限定 bank"},
                "project_id": {"type": "string", "description": "限定项目"},
                "keyword": {"type": "string", "description": "在 title/note/tags 里模糊匹配"},
                "limit": {"type": "integer", "description": "返回条数，默认 10", "default": 10},
            },
            "required": [],
        },
    )
    def memory_wikitrace_trace(args):
        try:
            where, params = [], []
            if args.get("asset"):
                kind = str(args.get("asset_kind") or "file").strip() or "file"
                where.append("asset_key=? AND asset_kind=?")
                params.extend([_asset_key(args.get("asset"), kind), kind])
            if args.get("memory_id"):
                where.append("memory_ids LIKE ?")
                # 精确匹配 JSON 数组里的单个 id，避免 mu-01 命中 mu-010
                params.append("%" + json.dumps(str(args.get("memory_id")).strip(), ensure_ascii=False) + "%")
            if args.get("bank_id"):
                where.append("bank_id=?")
                params.append(str(args.get("bank_id")).strip())
            if args.get("project_id"):
                where.append("project_id=?")
                params.append(str(args.get("project_id")).strip())
            if args.get("keyword"):
                kw = "%%%s%%" % str(args.get("keyword")).strip()
                where.append("(COALESCE(title,'') LIKE ? OR COALESCE(note,'') LIKE ? OR tags LIKE ?)")
                params.extend([kw, kw, kw])
            if not where:
                return (
                    "%s: 至少给 asset 或 memory_id 之一（避免全表扫）" % TOOL_TRACE,
                    True,
                )
            limit = int(args.get("limit") or 10)
            limit = max(1, min(limit, 50))
            con = _connect()
            con.row_factory = sqlite3.Row
            try:
                rows = con.execute(
                    "SELECT * FROM trace WHERE %s ORDER BY updated_at DESC LIMIT ?"
                    % " AND ".join(where),
                    params + [limit],
                ).fetchall()
            finally:
                con.close()
            if not rows:
                return ("%s: 0 hits — 该资源尚无溯源记录" % TOOL_TRACE, True)
            return json.dumps([_row_to_dict(r) for r in rows], ensure_ascii=False), False
        except Exception as exc:  # noqa: BLE001
            return ("%s: %s" % (TOOL_TRACE, exc), True)
