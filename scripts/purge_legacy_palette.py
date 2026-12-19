#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把退役色值清到 0：产物与生成器同步替换，避免下次生成又回潮。

替换目标只认 ui/tokens.css 已定版的令牌色值，不动变量名与结构，
因此视觉不变、语义不变，改的是「用哪一版色板」。

用法：
  python scripts/purge_legacy_palette.py          # 执行替换
  python scripts/purge_legacy_palette.py --check  # 只报告不写盘
"""
from __future__ import annotations

import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 退役色值 → 令牌色值（ui/tokens.css 浅色版）
MAP = {
    "#faf9f5": "#FFFFFF",   # 旧纸白 → --paper
    "#141413": "#141310",   # 旧墨黑 → --ink
    "#d97757": "#BE9344",   # 旧陶橙 → --ochre
    "#b3542f": "#BE9344",   # 旧深陶橙 → --ochre
    "#4c8dff": "#BE9344",   # 旧品牌蓝 → --ochre（不引入蓝）
    "#2563eb": "#BE9344",   # 旧品牌蓝 → --ochre
    "#22d3ee": "#C9B8FF",   # 旧青 → --lilac
    "#67e8f9": "#C9B8FF",   # 旧浅青 → --lilac
    "#3fb950": "#6C8544",   # 旧绿 → --olive
    "#3ddc84": "#6C8544",   # 旧绿 → --olive
    "#0f172a": "#0B0A09",   # 旧深底 → --paper(深)
    "#0f1216": "#0B0A09",
    "#0f1115": "#0B0A09",
    "#f6f8fa": "#F2F2F0",   # 旧浅灰底 → --card
}

# 产物 + 生成器（前者是被生成的，后者是源头，必须同改）
TARGETS = [
    "kai-mode-manual.html",
    "kai-mode-structure-flow.html",
    "apps/skills/board/boarddata/assets/render.css",  # R5：board 技能已迁 apps/skills/  # 皮肤源：漏登=漂移根因（见 handoff/20-plan/2026-12/2026-12-13-board-token-drift-fixplan.md）
    "boards/kai-mode/index.html",
    "state/jobs/dashboard.html",
    "engine/memory/hindsight/ui/index.html",
    "engine/memory/hindsight/console_artifact.html",
    "manual/assets/full-map.html",
    "scripts/board_shell.html",
    "scripts/build_kai_mode_map.py",
    "scripts/publish_structure.py",
    "scripts/jobs-dashboard.py",
    "scripts/inject_entries.py",
    "scripts/build_manual_page.py",
    "scripts/manual-gen.py",
]


def main(argv: list[str]) -> int:
    check = "--check" in argv
    total = 0
    for rel in TARGETS:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print("  [跳过] %s 不存在" % rel)
            continue
        text = io.open(path, encoding="utf-8", errors="ignore").read()
        before = 0
        out = text
        for old, new in MAP.items():
            n = out.lower().count(old)
            if n:
                before += n
                # 大小写不敏感替换
                import re

                out = re.sub(re.escape(old), new, out, flags=re.I)
        if before:
            total += before
            print("  %-46s %2d 处 → %s" % (rel, before, "仅报告" if check else "已替换"))
            if not check and out != text:
                with io.open(path, "w", encoding="utf-8", newline="") as fh:
                    fh.write(out)
        else:
            print("  %-46s 0 处" % rel)
    print("\n合计命中 %d 处%s" % (total, "（未写盘）" if check else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
