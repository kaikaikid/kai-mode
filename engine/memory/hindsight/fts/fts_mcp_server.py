# -*- coding: utf-8 -*-
"""兼容 shim：旧的单工具 MCP 入口，已并入 adapt/server.py。

保留本文件是为了让仍指向旧路径的 magpie 库条目 / 客户端配置继续可用；
工具名与 schema 未变（memory_fts_search），行为完全一致。
新代码请直接指向 <repo>/engine/memory/hindsight/adapt/server.py。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ADAPT_DIR = os.path.join(os.path.dirname(_HERE), "adapt")
if _ADAPT_DIR not in sys.path:
    sys.path.insert(0, _ADAPT_DIR)

from server import main  # noqa: E402

if __name__ == "__main__":
    main()