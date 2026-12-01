# -*- coding: utf-8 -*-
"""转接能力插件目录。

约定：每个模块实现 register(registry)，用 @registry.tool(...) 注册自己的工具。
server.py 会按模块名字典序自动发现，无需任何显式清单。

新增能力时：
  1. 在本目录落 <capability>.py；
  2. 实现 register(registry)；
  3. 工具名一经发布不得修改（agent 侧 AGENTS.md 直接引用）。
"""
