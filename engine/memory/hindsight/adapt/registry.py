# -*- coding: utf-8 -*-
"""hindsight 适配转接层的工具注册表。

设计约束（2026-12-01 定稿）：
- 原生 Hindsight MCP 与适配层是两个独立 service：本层只装"我们自己的改动"，
  不侵入、不代理原生工具，原生仍以 http://127.0.0.1:8888/mcp 对外。
- 以后新增转接能力（不止 fts）时，只在 adapters/ 下加一个模块并实现 register()，
  不改 server.py、不改原生工具、不改已发布工具名。
"""
from __future__ import annotations

from typing import Any, Callable


class ToolError(Exception):
    """adapter 内部的业务错误：转成 isError 文本返回，不打断 stdio 循环。"""


class Registry:
    """工具名 -> (schema, handler) 的注册表。"""

    def __init__(self, server_name: str) -> None:
        self.server_name = server_name
        self._schemas: dict[str, dict] = {}
        self._handlers: dict[str, Callable[[dict], Any]] = {}

    def tool(self, name: str, description: str, input_schema: dict) -> Callable:
        """装饰器：把 handler 注册为 MCP 工具。

        handler 签名 handler(args: dict) -> (text: str, is_error: bool)。
        工具名是外部契约（agent 的 AGENTS.md 直接写死），一旦发布不得改名。
        """

        def deco(fn: Callable[[dict], Any]) -> Callable[[dict], Any]:
            if name in self._schemas:
                raise RuntimeError("adapt layer duplicate tool: %s" % name)
            self._schemas[name] = {
                "name": name,
                "description": description,
                "inputSchema": input_schema,
            }
            self._handlers[name] = fn
            return fn

        return deco

    def names(self) -> list[str]:
        return sorted(self._schemas)

    def list_tools(self) -> list[dict]:
        return [self._schemas[n] for n in self.names()]

    def has(self, name: str) -> bool:
        return name in self._handlers

    def call(self, name: str, args: dict) -> Any:
        return self._handlers[name](args)
