"""engine/memory/archive 是旧账本（ADR-0037 时代）的只读存档，见同目录 README。

存档里的 `test_*.py` 测的是早已下线的实现（`memory.daemon` / 旧 ledger 引擎），
不参与任何门禁，也不该在仓根 collect 时被当成活测试收进来——收进来就是一堆
ImportError，把真红项淹掉。

这里是第二道闸：即便有人把 pytest 直接指到本目录，也只收集零测试，不报错。
第一道闸在仓根 pyproject.toml 的 `norecursedirs`（已排除 archive）。
"""

collect_ignore_glob = ["test_*.py"]
