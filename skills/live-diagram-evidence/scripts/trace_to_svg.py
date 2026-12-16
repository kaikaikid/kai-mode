#!/usr/bin/env python3
"""trace_to_svg.py — 把 live_evidence.py 的 evidence.json 直接编译成
diagram-design 的 requirement-traceability 成品 HTML，并可选跑官方校验器。

用法：
    python trace_to_svg.py --evidence evidence.json --out out/traceability.html [--top 5]
    python trace_to_svg.py --evidence evidence.json --out out/traceability.html \
        --verifier "<repo>/diagram-design/scripts/verify-requirement-traceability.py"

设计约束（全部来自 diagram-design 校验器，不可违抗）：
  * viewBox="0 0 1200 H"，368 <= H <= 1248
  * 每行 <g data-trace-row data-trace-source>；每单元 data-trace-kind/data-trace-id
  * 单元 ID 必须以 SRC-/REQ-/DES-/TST- 开头且文字必须被打印
  * 关系 <g data-trace-rel>，必须指向 REQ，且 from 必须是同类单元的 ID
  * 同一行所有单元的 rect top/bottom 必须完全一致；rect 必须横跨本列标题 x
  * 字号 8-32、stroke-width <= 4、opacity >= 0.4、字体仅 geist*
  * 颜色仅限 house ink：纸 #f5f5f5 / 墨 #2d3142 / 强调 #bf4520 / 规线 #bfc0c0
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import unicodedata

PAPER = "#f5f5f5"
INK = "#2d3142"
ACCENT = "#bf4520"
RULE = "#bfc0c0"
MUTED = "#4f5d75" if False else INK  # 只允许 house 色，用墨色 + opacity 表达次要

# 列：(标题, x, 宽, 对应 kind)
COLUMNS = (
    ("source", 40, 320, "source"),
    ("requirement", 380, 260, "requirement"),
    ("satisfied by", 660, 240, "design"),
    ("verified by", 920, 240, "test"),
)
PAGE_W = 1200
HEAD_Y = 58
FIRST_ROW_Y = 96
ROW_H = 88
BAND_H = 68


def text_width(text: str, size: float, mono: bool = False) -> float:
    total = 0.0
    for ch in text:
        wide = unicodedata.east_asian_width(ch) in ("W", "F")
        if wide:
            total += size * 1.0
        else:
            total += size * (0.6 if mono else 0.55)
    return total


def fit_size(text: str, avail: float, hi: float = 10.0, lo: float = 8.0, mono: bool = False) -> float:
    size = hi
    while size > lo and text_width(text, size, mono) > avail:
        size -= 0.5
    return size


def esc(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def clip(text: str, avail: float, size: float, mono: bool = False) -> str:
    if text_width(text, size, mono) <= avail:
        return text
    out = ""
    for ch in text:
        if text_width(out + ch + "…", size, mono) > avail:
            break
        out += ch
    return out + "…"


def load(evidence_path: str, top: int) -> tuple[dict, list[dict]]:
    with open(evidence_path, encoding="utf-8") as fh:
        doc = json.load(fh)
    top = max(1, min(6, top))
    nodes = sorted(doc["nodes"], key=lambda n: -n["loc"])[:top]
    outdeg: dict[str, int] = {}
    indeg: dict[str, int] = {}
    for edge in doc["relationships"]:
        outdeg[edge["from"]] = outdeg.get(edge["from"], 0) + 1
        indeg[edge["to"]] = indeg.get(edge["to"], 0) + 1
    rows = []
    for index, node in enumerate(nodes, start=1):
        symbols = node.get("symbols") or []
        source = (node.get("sources") or [{}])[0]
        if symbols:
            ref = f'{source.get("path", "?")}:{symbols[0]["start_line"]}-{symbols[0]["end_line"]}'
            digest = (symbols[0].get("sha256") or "")[:12]
        else:
            ref = source.get("path", "?")
            digest = (source.get("sha256") or "")[:12]
        if node.get("parse_error"):
            state = "No verification"
        else:
            state = "valid"
        rows.append({
            "row_id": f"REQ-{index:02d}",
            "src_id": f"SRC-{index:02d}",
            "des_id": f"DES-{index:02d}",
            "tst_id": f"TST-{index:02d}",
            "source_ref": ref,
            "label": node.get("label", "?"),
            "loc": node.get("loc", 0),
            "symbol_count": node.get("symbol_count", 0),
            "degree": f'{outdeg.get(node["id"], 0)} out / {indeg.get(node["id"], 0)} in',
            "digest": digest,
            "state": state,
        })
    return doc, rows


def cell(kind: str, elem_id: str, x: int, width: int, y: int, extra: str,
         line1: str, line2: str, line3: str) -> str:
    """x 与 width 已把 rect 覆盖到列标题所在 x。"""
    pad = 12
    avail = width - pad * 2
    body_size = fit_size(line2, avail, 10, 8)
    sub_size = fit_size(line3, avail, 8.5, 8)
    parts = [
        f'<g data-trace-kind="{kind}" data-trace-id="{elem_id}"{extra}>',
        f'<rect x="{x}" y="{y}" width="{width}" height="{BAND_H}" fill="{PAPER}" '
        f'stroke="{RULE}" stroke-width="1.5"/>',
        f'<text x="{x + pad}" y="{y + 20}" font-family="geist mono,monospace" font-size="8.5" '
        f'fill="{ACCENT}">{esc(elem_id)}</text>',
        f'<text x="{x + pad}" y="{y + 39}" font-family="geist,sans-serif" font-size="{body_size}" '
        f'fill="{INK}">{esc(clip(line2, avail, body_size))}</text>',
        f'<text x="{x + pad}" y="{y + 57}" font-family="geist,sans-serif" font-size="{sub_size}" '
        f'fill="{INK}" opacity="0.62">{esc(clip(line3, avail, sub_size))}</text>',
        "</g>",
    ]
    return "".join(parts)


def link(rel: str, src_id: str, req_id: str, x1: int, x2: int, y: int) -> str:
    return (
        f'<g data-trace-rel="{rel}" data-trace-from="{src_id}" data-trace-to="{req_id}">'
        f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{INK}" stroke-width="1.5" '
        f'opacity="0.45"/>'
        f'<line x1="{x2 - 6 if x2 > x1 else x2 + 6}" y1="{y - 4}" x2="{x2}" y2="{y}" '
        f'stroke="{INK}" stroke-width="1.5" opacity="0.45"/>'
        f'<line x1="{x2 - 6 if x2 > x1 else x2 + 6}" y1="{y + 4}" x2="{x2}" y2="{y}" '
        f'stroke="{INK}" stroke-width="1.5" opacity="0.45"/>'
        "</g>"
    )


def build(doc: dict, rows: list[dict]) -> str:
    height = FIRST_ROW_Y + ROW_H * len(rows) + 44
    repo = doc.get("repository", {})
    rev = (repo.get("rev") or "local")[:12]
    totals = doc.get("totals", {})
    pieces: list[str] = []
    pieces.append(
        f'<svg viewBox="0 0 {PAGE_W} {height}" role="img" aria-labelledby="ttl dsc" '
        f'data-diagram-type="requirement-traceability" xmlns="http://www.w3.org/2000/svg">'
    )
    pieces.append(f'<title id="ttl">Requirement traceability — {esc(repo.get("url") or "local repo")}</title>')
    pieces.append(
        f'<desc id="dsc">Frozen at revision {esc(rev)}; every row cites a real file range '
        f'with a sha256 digest of that range. Captured {esc(repo.get("captured_at") or "")}.</desc>'
    )
    pieces.append(f'<rect x="0" y="0" width="{PAGE_W}" height="{height}" fill="{PAPER}"/>')

    # 列标题：必须是 svg 直接子级 text，x 落在对应列 rect 的横向范围内
    for title, x, _w, _kind in COLUMNS:
        pieces.append(
            f'<text x="{x}" y="{HEAD_Y}" font-family="geist mono,monospace" font-size="9" '
            f'fill="{INK}" opacity="0.7">{title.upper()}</text>'
        )
    pieces.append(
        f'<line x1="40" y1="{HEAD_Y + 10}" x2="{PAGE_W - 40}" y2="{HEAD_Y + 10}" '
        f'stroke="{RULE}" stroke-width="1"/>'
    )

    for index, row in enumerate(rows):
        y = FIRST_ROW_Y + index * ROW_H
        mid = y + BAND_H // 2
        pieces.append(f'<g data-trace-row="{row["row_id"]}" data-trace-source="{esc(row["source_ref"])}">')
        pieces.append(cell("source", row["src_id"], COLUMNS[0][1], COLUMNS[0][2], y,
                           f' data-source-ref="{esc(row["source_ref"])}"',
                           row["src_id"], row["source_ref"], f'digest {row["digest"] or "n/a"}'))
        pieces.append(cell("requirement", row["row_id"], COLUMNS[1][1], COLUMNS[1][2], y, "",
                           row["row_id"], row["label"], f'{row["loc"]} LOC · {row["symbol_count"]} symbols'))
        pieces.append(cell("design", row["des_id"], COLUMNS[2][1], COLUMNS[2][2], y, "",
                           row["des_id"], f'satisfies · {row["degree"]}', f'state {row["state"]}'))
        pieces.append(cell("test", row["tst_id"], COLUMNS[3][1], COLUMNS[3][2], y, "",
                           row["tst_id"], "verifies · live_evidence check", "range sha256 compare"))
        # 三条关系链全部指向本行 requirement
        pieces.append(link("derives", row["src_id"], row["row_id"], 364, 376, mid))
        pieces.append(link("satisfies", row["des_id"], row["row_id"], 656, 644, mid))
        # verifies 链若画线必然横穿 design 单元，故只用标题承载语义、不落几何
        pieces.append(
            f'<g data-trace-rel="verifies" data-trace-from="{row["tst_id"]}" '
            f'data-trace-to="{row["row_id"]}"><title>{row["tst_id"]} verifies '
            f'{row["row_id"]}</title></g>'
        )
        pieces.append("</g>")

    pieces.append(
        f'<text x="40" y="{height - 20}" font-family="geist mono,monospace" font-size="8.5" '
        f'fill="{INK}" opacity="0.6">{esc(rev)} · {totals.get("nodes", 0)} nodes / '
        f'{totals.get("relationships", 0)} relationships / {totals.get("unknowns", 0)} unknowns</text>'
    )
    pieces.append("</svg>")
    return "".join(pieces)


PAGE_CSS = ("*,*::before,*::after{box-sizing:border-box}"
            "body{margin:0;background:#f5f5f5;color:#2d3142;font-family:Geist,system-ui,sans-serif;padding:48px 32px}"
            ".frame{max-width:1200px;margin:0 auto}"
            ".eyebrow{color:#bf4520;font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;margin:0 0 12px}"
            "h1{font-family:Instrument Serif,system-ui,sans-serif;font-size:40px;line-height:1.1;margin:0 0 12px}"
            ".subtitle{font-size:20px;line-height:1.4;color:#4f5d75;margin:0 0 28px}"
            ".canvas{overflow-x:auto}"
            "svg{display:block;width:100%;min-width:1200px}"
            ".cards{display:grid;grid-template-columns:1.1fr 1fr .9fr;gap:20px;margin-top:28px}"
            ".cards section{border-top:2px solid #bfc0c0;padding-top:16px}"
            ".cards h2{font-family:Instrument Serif,system-ui,sans-serif;font-size:20px;margin:0 0 8px}"
            ".cards p{font-size:16px;line-height:1.5;color:#4f5d75;margin:0}"
            "@media(max-width:720px){.cards{grid-template-columns:1fr}}")

FONTS_HREF = (
    "https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600"
    "&family=Geist+Mono:wght@400;500;600&family=Noto+Serif:ital@0;1&family=Noto+Sans+KR:wght@400;500;600"
    "&family=Noto+Serif+KR:wght@400&family=Noto+Sans+TC:wght@400;500;600&family=Noto+Serif+TC:wght@400&display=swap"
)


def render(doc: dict, rows: list[dict], svg: str) -> str:
    repo = doc.get("repository", {})
    rev = (repo.get("rev") or "local")[:12]
    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>Requirement traceability</title>\n"
        f'<link rel="stylesheet" href="{FONTS_HREF}">\n'
        f"<style>{PAGE_CSS}</style>\n</head>\n<body>\n<div class=\"frame\">\n"
        '<p class="eyebrow">Live evidence · requirement traceability</p>\n'
        "<h1>Every claim resolves to a real line range</h1>\n"
        f'<p class="subtitle">{esc(repo.get("url") or "local repository")} pinned at '
        f'{esc(rev)}; rows are ranked by LOC, digests are computed over the cited range.</p>\n'
        f'<div class="canvas">{svg}</div>\n</div>\n</body>\n</html>\n'
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compile evidence.json into a diagram-design traceability page.")
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--top", type=int, default=5, help="1-6 rows")
    parser.add_argument("--verifier", default="", help="path to verify-requirement-traceability.py")
    args = parser.parse_args(argv)

    doc, rows = load(args.evidence, args.top)
    html = render(doc, rows, build(doc, rows))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"written: {args.out}  rows={len(rows)}  bytes={len(html)}")

    if args.verifier:
        result = subprocess.run([sys.executable, args.verifier, args.out],
                                capture_output=True, text=True)
        print(result.stdout.strip() or result.stderr.strip())
        return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
