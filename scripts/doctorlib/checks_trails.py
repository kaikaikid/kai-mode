"""trails.log 结构门：append-only 路由账本的格式校验。

判据正本在 `scripts/trails.py`（`lint()` 与 `TRAILS_HEADER`），本文件只做落点遍历与
结果归集，不复制第二份规则——改格式只改 `trails.py` 一处。

两个落点（口径见 docs/design/2026-12-09-trails-routing-ledger.md §四）：
- `<repo>/state/trails/trails.log`：单项目/单次发布信号，`/state/` 已被 .gitignore 排除；
- `<KAI_AGENT_DATA_ROOT>/memory/trails.log`：跨项目端点信号，仅当环境变量显式给出且
  文件存在时校验，不猜盘符（猜盘符会把门禁判红判到别人机器上）。

未启用即绿：两份都不存在时本项返回 ok 并注明「未启用」，避免把「还没开始记」误判为
「记坏了」。一旦有文件，坏行（列数不对、日期非法、符号越界、`x` 缺 signoff、空行）判红。
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path


def _load_trails_module(root):
    """按仓内脚本路径加载 trails.py，不依赖 sys.path 的当前状态。"""
    path = os.path.join(root, "scripts", "trails.py")
    if not os.path.isfile(path):
        return None
    name = "kai_scripts_trails_gate"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _trail_logs(root):
    """返回 [(标签, 绝对路径)]；标签用于报错定位，取相对语义名。"""
    out = [("state/trails/trails.log", os.path.join(root, "state", "trails", "trails.log"))]
    data_root = os.environ.get("KAI_AGENT_DATA_ROOT", "").strip()
    if data_root:
        out.append(("memory/trails.log", os.path.join(data_root, "memory", "trails.log")))
    return out


def chk_trails(root, ms):
    """trails 结构：列数/日期/符号/`x` 签核/空行，坏行判红，超软帽只提示。"""
    present = [(label, path) for label, path in _trail_logs(root) if os.path.isfile(path)]
    mod = _load_trails_module(root)
    if mod is None:
        # 双档：本仓根本没 trails 机制（两个前提都没有）算跳过；有账本无解析器才是红。
        if present:
            labels = "、".join(label for label, _ in present)
            return "fail", f"有 {labels} 但缺 scripts/trails.py（解析正本），账本无法校验"
        return "skip", "本仓无 trails 机制（无 scripts/trails.py，也无账本）"

    if not present:
        return "ok", "trails.log 未启用（两份落点都无文件）；写入后本项校验列数/日期/符号/`x` 签核"

    bad, warns = [], []
    for label, path in present:
        issues = mod.lint(Path(path))
        for line in issues:
            # lint 用 path.name 前缀，两份同名；换成相对语义标签便于定位
            detail = line.replace("trails.log:", "", 1)
            if "exceed soft cap" in line:
                warns.append(f"{label}：{detail}")
            else:
                bad.append(f"{label}:{detail}")

    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")

    labels = "、".join(label for label, _ in present)
    tail = ("；提示：" + "；".join(warns[:3])) if warns else ""
    return "ok", f"{labels} 结构合规（列数/日期/符号/`x` 签核/空行全过{',' + '超帽提示' if warns else ''}）{tail}"
