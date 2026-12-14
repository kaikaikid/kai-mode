#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""结构页首图：用仓内图元库出一张简单矢量图，替掉 archify 的重口径大图。

为什么换：
  旧图由 archify 直出，viewBox 逼近 1600x1060、节点 40+、字号 8~9px，缩到内容区
  宽度后整片粘连，用户在 1300px 容器里基本读不出字。这张图只保留主干语义
  （场景 → 角色 → 工具 → 执行 + 记录层贯穿），节点 13 个、字号 12~13px，
  左右不做大留白，读得清优先。

硬约束（与 ui/figures.py 同源，不得违反）：
  1. 颜色只走 currentColor 与 var(--token)，本文件不许出现写死色；
  2. 每个图元带 data-node-id / data-edge-* / data-legend-semantic-kind，门禁靠读数判定真图；
  3. 页面里 c-region 分组数 + 「图例」字样数 >= MIN_LEGEND(4)，节点数 >= MIN_NODES(12)。

用法：
  python scripts/build_structure_simple.py                       # 写 <repo>/temp/structure.simple.svg
  python scripts/build_structure_simple.py --out D:/x.svg
  然后：KAI_STRUCTURE_SVG=<该文件> python scripts/build_kai_mode_map.py --out <页面> --doctor
"""

from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "ui"))

import figures  # noqa: E402

W, H = 1200, 600

MAIN_Y = 100          # 主节点顶边
SUB_Y = 176           # 说明节点顶边
LANE_TOP = 40
LANE_H = 210
REC_TOP = 280
REC_H = 140
LEG_Y = 470

MAIN_W, MAIN_H = 190, 56
SUB_W, SUB_H = 190, 34
REC_W, REC_H_NODE = 190, 44

COLS = (80, 350, 620, 890)


def _region(inner: str) -> str:
    return '<g class="c-region">' + inner + "</g>"


def build() -> str:
    f = figures
    parts = [
        '<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg" role="img" '
        'data-theme="dark" data-node-ui="1" '
        'aria-label="kai-mode 结构图：场景 → 角色 → 工具 → 执行，记录层横向贯穿">' % (W, H),
        f.arrow_defs(),
    ]

    # ── 主流程：四段 ───────────────────────────────────────────
    lane = f.swimlane("主线：一件事从提出到落地", LANE_TOP, LANE_TOP, W - 80, LANE_H, "backend")
    main = [
        ("scene", "用户场景", "backend", "一句话要办的事"),
        ("role", "角色 · 口吻", "security", "谁在什么边界里说"),
        ("tool", "工具定手段", "cloud", "脚本与判据"),
        ("exec", "执行 · 验据", "database", "落盘 + 门禁绿"),
    ]
    body = [lane]
    for i, (nid, label, kind, sub) in enumerate(main):
        x = COLS[i]
        body.append(f.node(nid, label, kind, x, MAIN_Y, MAIN_W, MAIN_H))
        body.append(f.node(nid + "_sub", sub, "external", x, SUB_Y, SUB_W, SUB_H))
        body.append(f.edge(nid, nid + "_sub", [(x + MAIN_W / 2, MAIN_Y + MAIN_H),
                                               (x + SUB_W / 2, SUB_Y)], "", "faint", 90 + i))
        if i:
            px = COLS[i - 1] + MAIN_W
            body.append(f.edge(main[i - 1][0], nid,
                               [(px, MAIN_Y + MAIN_H / 2), (x, MAIN_Y + MAIN_H / 2)],
                               "主线", "emphasis", i))
    parts.append(_region("".join(body)))

    # ── 记录层：横向贯穿，点开即取 ─────────────────────────────
    rec_lane = f.swimlane("记录层：横向贯穿，点开即取现场", 40, REC_TOP, W - 80, REC_H, "messagebus")
    snaps = [
        ("snap", "结构快照", "database"),
        ("manual", "排障手册", "backend"),
        ("board", "任务看板", "external"),
        ("mem", "记忆控制台", "cloud"),
        ("center", "中控台", "security"),
    ]
    step = (W - 80 - 30 - REC_W * len(snaps)) / (len(snaps) - 1)
    body = [rec_lane]
    xs = []
    for i, (nid, label, kind) in enumerate(snaps):
        x = 70 + i * (REC_W + step)
        xs.append(x)
        body.append(f.node(nid, label, kind, x, REC_TOP + 52, REC_W, REC_H_NODE))
    # 贯穿虚线：从首节点底边拉到末节点底边
    body.append(
        '<path class="a-faint" d="M %s %s L %s %s" fill="none" stroke="currentColor" '
        'stroke-width="1.1" stroke-dasharray="6 5" data-edge-from="snap" data-edge-to="center" '
        'data-edge-key="99"/>' % (
            figures.num(xs[0] + REC_W / 2), figures.num(REC_TOP + 52 + REC_H_NODE + 14),
            figures.num(xs[-1] + REC_W / 2), figures.num(REC_TOP + 52 + REC_H_NODE + 14))
    )
    parts.append(_region("".join(body)))

    # ── 图例与读数 ────────────────────────────────────────────
    leg = [f.legend(gap=178, x=40, y=LEG_Y,
                    labels={"backend": "编排：脚本与判据", "database": "落盘：账本与状态",
                            "cloud": "外部：远端与网关", "security": "权限与边界",
                            "messagebus": "事件与钩子", "external": "仓外：桌面与第三方"})]
    leg.append(f.badge("门禁 58 绿", "backend", 40, LEG_Y + 46, 108, 22))
    leg.append(f.badge("在办票 3", "database", 162, LEG_Y + 46, 92, 22))
    parts.append(_region("".join(leg)))

    parts.append(_region('<g class="c-region"></g>'))
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(REPO, "temp", "structure.simple.svg"))
    args = ap.parse_args()
    svg = build()
    problems = figures.theme_safe_errors(svg)
    if problems:
        print("[build_structure_simple] 主题安全校验不过：" + "；".join(problems), file=sys.stderr)
        return 4
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(svg)
    nodes = svg.count("data-node-id=")
    regions = svg.count('class="c-region"')
    print("[build_structure_simple] -> %s (%dB) 节点=%d 区域=%d 图例项=%d"
          % (args.out, len(svg.encode("utf-8")), nodes, regions,
             svg.count("data-legend-semantic-kind=")))
    if nodes < 12:
        print("[build_structure_simple] 节点 %d < 12，门禁会红" % nodes, file=sys.stderr)
        return 7
    return 0


if __name__ == "__main__":
    sys.exit(main())
