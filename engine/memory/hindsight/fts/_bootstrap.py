"""把 engine/memory 挂进 sys.path，供 fts/ 下的脚本 import memory_paths。

fts/ 比 engine/memory 深三层，靠数 dirname 次数会随目录调整静默漂掉（2026-12-01 迁仓时
就漂过一次：hindsight_fts.py 少写了一层，`python -I hindsight_fts.py sync` 直接
ModuleNotFoundError）。这里改成向上找 memory_paths.py，找不到就大声失败。
"""

import os
import sys


def memory_root(start=None):
    """从 start（默认本文件所在目录）向上找到含 memory_paths.py 的目录。"""
    here = os.path.abspath(start or os.path.dirname(os.path.abspath(__file__)))
    cur = here
    while True:
        if os.path.isfile(os.path.join(cur, "memory_paths.py")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            raise RuntimeError(
                f"找不到 engine/memory：从 {here} 一路向上都没有 memory_paths.py")
        cur = parent


MEMORY_ROOT = memory_root()
if MEMORY_ROOT not in sys.path:
    sys.path.insert(0, MEMORY_ROOT)
