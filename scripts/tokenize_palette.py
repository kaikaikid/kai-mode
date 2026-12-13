#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把生成器 CSS 里的字面色值收敛到 ui/tokens.css 的令牌变量。

规则：
  1. 只改生成器里的 CSS 字符串块（XXX_CSS = \"\"\"...\"\"\"），不动 Python/JS 逻辑；
  2. 目标色一律来自 ui/tokens.css 的 :root 变量，页面不再自建色值；
  3. 灰阶（三通道极差 < 20）只映射到灰阶组，彩色只映射到语义色组，避免
     「灰被映射成淡紫」这类语义错配；
  4. --check 只报告不写盘。

用法（仓根执行）：
    python scripts/tokenize_palette.py --check
    python scripts/tokenize_palette.py
"""
from __future__ import annotations

import argparse
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKENS = os.path.join(ROOT, "ui", "tokens.css")
TARGETS = ["scripts/build_kai_mode_map.py", "scripts/inject_entries.py", "scripts/publish_structure.py"]

GREY = {"--paper", "--card", "--soft", "--ink", "--ink-72", "--ink-55", "--ink-42", "--ink-28", "--line"}
HUED = {"--olive", "--wine", "--ochre", "--lilac"}

CSS_BLOCK = re.compile(r'([A-Za-z_]*CSS)\s*=\s*(?:r?)"""(.*?)"""', re.S)
HEX = re.compile(r'#[0-9a-fA-F]{3,8}\b')


def _rgb(v: str):
    v = v.strip()
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))
    nums = [float(x) for x in re.findall(r'[\d.]+', v)][:3]
    return tuple(int(x) for x in nums)


def load_tokens():
    txt = io.open(TOKENS, encoding="utf-8").read()
    i = txt.find(":root {")
    j = txt.find("}", i)
    defs = re.findall(r'(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,8}|rgba?\([^)]*\))', txt[i:j])
    return [(n, _rgb(v)) for n, v in defs]


def _hue(rgb):
    r, g, b = [x / 255.0 for x in rgb]
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0:
        return 0
    if mx == r:
        h = ((g - b) / d) % 6
    elif mx == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return h * 60


def pick(rgb, tokens):
    """深色统一到墨、浅底统一到纸/卡、彩色按色相归语义色。"""
    r, g, b = rgb
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mx, mn = max(rgb), min(rgb)
    sat_r = (mx - mn) / mx if mx else 0
    if lum < 75:
        pool = [t for t in tokens if t[0] in GREY]
    elif sat_r < 0.25 or lum > 225:
        pool = [t for t in tokens if t[0] in GREY]
    else:
        h = _hue(rgb)
        if h < 50 or h >= 340:
            want = "--ochre" if h < 50 else "--wine"
        elif h < 195:
            want = "--olive"
        elif h < 290:
            want = "--lilac"
        else:
            want = "--wine"
        pool = [t for t in tokens if t[0] == want]
    pool = pool or tokens
    return min(pool, key=lambda t: sum((a - b) ** 2 for a, b in zip(t[1], rgb)))


def run(write: bool) -> int:
    tokens = load_tokens()
    print("[tokenize] 令牌 %d 个" % len(tokens))
    total = 0
    for rel in TARGETS:
        path = os.path.join(ROOT, rel.replace("/", os.sep))
        if not os.path.exists(path):
            continue
        src = io.open(path, encoding="utf-8").read()
        changed = [0]
        mapping = {}

        def fix_block(m):
            name, body = m.group(1), m.group(2)

            def repl(mm):
                hx = mm.group(0)
                tok = pick(_rgb(hx), tokens)[0]
                mapping[hx] = tok
                changed[0] += 1
                return "var(%s)" % tok

            return name + ' = """' + HEX.sub(repl, body) + '"""'

        out = CSS_BLOCK.sub(fix_block, src)
        if not changed[0]:
            print("[tokenize] %s 已合规（0 处）" % rel)
            continue
        total += changed[0]
        print("[tokenize] %s 命中 %d 处：%s" % (rel, changed[0], ", ".join("%s→%s" % kv for kv in sorted(mapping.items()))))
        if write:
            io.open(path, "w", encoding="utf-8", newline="\n").write(out)
    print("[tokenize] 合计 %d 处%s" % (total, "" if write else "（--check 未写盘）"))
    return 1 if (total and not write) else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="生成器 CSS 色值收敛到令牌")
    ap.add_argument("--check", action="store_true", help="只报告不写盘")
    a = ap.parse_args(argv)
    return run(not a.check)


if __name__ == "__main__":
    raise SystemExit(main())
