# -*- coding: utf-8 -*-
"""hindsight 适配转接层 —— 通用 MCP stdio server。

一个进程宿主 adapters/ 下所有转接工具；原生 Hindsight 工具不在此、
仍由 http://127.0.0.1:8888/mcp 提供。对外统一经 magpie hub
（http://127.0.0.1:3425/mcp/magpie/hub）暴露，客户端不直连本进程。

启动：python -I <repo>/engine/memory/hindsight/adapt/server.py
"""
import importlib
import json
import os
import pkgutil
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_HINDSIGHT_DIR = os.path.dirname(_HERE)
_FTS_DIR = os.path.join(_HINDSIGHT_DIR, "fts")

for _p in (_HINDSIGHT_DIR, _FTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _bootstrap  # noqa: E402,F401  # 向上找到 engine/memory 并挂进 sys.path

from adapt.registry import Registry  # noqa: E402

PROTOCOL_VERSION = "2024-11-05"
# serverInfo 用通用名：本层承载的是「我们自己的适配」，不止 fts
SERVER_INFO = {"name": "hindsight-adapt", "version": "2.0.0"}

REGISTRY = Registry(SERVER_INFO["name"])


def load_adapters() -> None:
    """自动发现 adapters/ 下的模块，逐个调用 register(registry)。

    新增转接能力只需落一个模块 + 实现 register()，无需改本文件。
    """
    pkg = importlib.import_module("adapt.adapters")
    for mod in sorted(pkgutil.iter_modules(pkg.__path__), key=lambda m: m.name):
        module = importlib.import_module("adapt.adapters.%s" % mod.name)
        register = getattr(module, "register", None)
        if callable(register):
            register(REGISTRY)


def reply(msg_id, result):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id, "result": result},
                                ensure_ascii=False) + "\n")
    sys.stdout.flush()


def reply_error(msg_id, code, message):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg_id,
                                 "error": {"code": code, "message": message}},
                                ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _normalize(name, payload):
    """adapter 返回值归一化为 (text, is_error)。

    约定：handler 返回 (text, is_error) 二元组；返回裸字符串视为成功。
    """
    if isinstance(payload, tuple) and len(payload) == 2:
        return str(payload[0]), bool(payload[1])
    return str(payload), False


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
        return reply(msg_id, {"tools": REGISTRY.list_tools()})
    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        if not REGISTRY.has(name):
            return reply_error(msg_id, -32602, "unknown tool: %s" % name)
        try:
            payload = REGISTRY.call(name, args)
        except KeyError as e:
            return reply(msg_id, {"content": [{"type": "text",
                                               "text": "missing argument: %s" % e}],
                                  "isError": True})
        except Exception as e:
            # 任一 adapter 失败都不许打断调用方：回 isError 文本，由 agent 决定回退
            return reply(msg_id, {"content": [{"type": "text",
                                               "text": "%s failed: %s" % (name, e)}],
                                  "isError": True})
        text, is_error = _normalize(name, payload)
        return reply(msg_id, {"content": [{"type": "text", "text": text}],
                              "isError": is_error})
    if method.startswith("notifications/"):
        # 通知无 id，禁止应答
        return None
    if msg_id is not None:
        return reply_error(msg_id, -32601, "method not found: %s" % method)
    return None


def main():
    load_adapters()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        try:
            handle(req)
        except Exception as e:  # never crash the loop
            msg_id = req.get("id") if isinstance(req, dict) else None
            if msg_id is not None:
                reply_error(msg_id, -32603, "internal error: %s" % e)


if __name__ == "__main__":
    main()
