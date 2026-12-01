# -*- coding: utf-8 -*-
"""Read-only MCP stdio server exposing exactly one tool: memory_fts_search.

Opens the FTS index in sqlite read-only mode; no write tool is exposed.
On any index failure it returns an error text telling the caller to
fallback to Hindsight recall — the main recall path is never touched.
"""
import json
import os
import sqlite3
import subprocess
import sys
import time

_FTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _FTS_DIR)
import _bootstrap  # noqa: E402,F401  # 向上找到 engine/memory 并挂进 sys.path
from hindsight_fts import DB_PATH, search  # noqa: E402

FTS_DIR = _FTS_DIR
PYTHON = sys.executable
SYNC_INTERVAL = 60  # lazy incremental sync: refresh if index older than this
_last_sync_attempt = 0.0

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "hindsight-fts", "version": "1.0.0"}

TOOLS = [{
    "name": "memory_fts_search",
    "description": (
        "L1 本地 FTS 粗筛：在指定 assistant bank 的记忆索引里做关键词检索，"
        "返回 [{memory_id, snippet, score}]，零模型 token。"
        "开场记忆注入优先用本工具；命中不足（<3 条或 score 普遍低）时再 fallback 到 Hindsight recall 做语义精查。"
        "bank_id 用 banks 列表里的真实 id（如 assistant:nordrassil）。"
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "bank_id": {"type": "string", "description": "目标 bank id，如 assistant:nordrassil"},
            "query": {"type": "string", "description": "检索词（关键词式，≥3 字符效果最好）"},
            "limit": {"type": "integer", "description": "返回条数，默认 5", "default": 5},
        },
        "required": ["bank_id", "query"],
    },
}]


def reply(msg_id, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result},
                                ensure_ascii=False) + "\n")
    sys.stdout.flush()


def reply_error(msg_id, code, message):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id,
                                 "error": {"code": code, "message": message}},
                                ensure_ascii=False) + "\n")
    sys.stdout.flush()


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
            con = sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"), uri=True, timeout=3)
            row = con.execute("SELECT v FROM meta WHERE k='last_sync'").fetchone()
            con.close()
            if row:
                import datetime
                t = datetime.datetime.strptime(row[0], "%Y-%m-%dT%H:%M:%S")
                age = time.time() - t.timestamp()
        if age is None or age > SYNC_INTERVAL:
            subprocess.run([PYTHON, "-I", "hindsight_fts.py", "sync"],
                           cwd=FTS_DIR, timeout=60,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def handle(req):
    method = req.get("method", "")
    msg_id = req.get("id")
    if method == "initialize":
        return reply(msg_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        })
    if method == "ping":
        return reply(msg_id, {})
    if method == "tools/list":
        return reply(msg_id, {"tools": TOOLS})
    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        if name != "memory_fts_search":
            return reply_error(msg_id, -32602, "unknown tool: %s" % name)
        try:
            maybe_lazy_sync()
            bank_id = str(args["bank_id"])
            query = str(args["query"])
            limit = int(args.get("limit") or 5)
            results = search(bank_id, query, limit)
            if not results:
                # Zero hits must route the caller to recall — never silent empty.
                return reply(msg_id, {"content": [{"type": "text",
                    "text": "memory_fts_search: 0 hits for %r in %s — fallback to Hindsight recall"
                            % (query, bank_id)}],
                    "isError": True})
        except KeyError as e:
            return reply(msg_id, {"content": [{"type": "text", "text": "missing argument: %s" % e}],
                                  "isError": True})
        except Exception as e:
            # index failure must not break the caller; message points at recall fallback
            return reply(msg_id, {"content": [{"type": "text", "text": "memory_fts_search failed: %s" % e}],
                                  "isError": True})
        return reply(msg_id, {"content": [{"type": "text",
                                           "text": json.dumps(results, ensure_ascii=False)}],
                              "isError": False})
    if msg_id is not None:
        return reply_error(msg_id, -32601, "method not found: %s" % method)
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        try:
            out = handle(req)
            if out:
                pass  # already written inside handle
        except Exception as e:  # never crash the loop
            msg_id = req.get("id") if isinstance(req, dict) else None
            if msg_id is not None:
                reply_error(msg_id, -32603, "internal error: %s" % e)


if __name__ == "__main__":
    main()
