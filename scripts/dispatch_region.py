#!/usr/bin/env python3
"""kai.task 直调入口（2026-12-17 自 autoloop 规则切出，见迁移方案第三节第 4 步）。

用法示例：
  python scripts/dispatch_region.py --text "region:kai-mode 修 doctor"
  python scripts/dispatch_region.py --subject "修登录" --detail "region:kai-vass …" --dry-run

只做一件事：按 .coding/regions.json 把任务文本匹配成一个 region，
输出现成的 kai.task.<region> 任务包（JSON 一行对象）。不调模型、不写任何文件、
不往任何事件总线发射；--dry-run 只是把包标 dry_run=true（本入口本来就不派活）。
匹配口径与旧 .coding/dispatch.py 逐字一致（显式 region 优先，其次最长别名命中）。
"""
import argparse
import json
import os
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
REGIONS_FILE = pathlib.Path(os.environ.get("KAI_REGIONS_FILE") or (REPO_ROOT / ".coding" / "regions.json"))


def load_regions(path: pathlib.Path = REGIONS_FILE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["regions"]


def preset_of(text: str):
    m = re.search(r"preset\s*[:：=]\s*([a-z][a-z0-9-]*)", text, re.I)
    return m.group(1) if m else None


def match_region(text: str, regions: list[dict]):
    explicit = [m.lower() for m in re.findall(r"(?:region|地区|项目)\s*[:：=]\s*([a-z][a-z0-9-]*)", text, re.I)]
    if explicit:
        return [r for r in regions if r["id"] in explicit]
    lowered = text.lower()
    scored = []
    for r in regions:
        for token in [r["id"], r.get("name", ""), *r.get("aliases", [])]:
            if token and token.lower() in lowered:
                scored.append((len(token), r))
    if not scored:
        return []
    best = max(score for score, _ in scored)
    hits, seen = [], set()
    for score, r in scored:  # 同一 region 命中多个别名只算一次（旧 dispatch.py 会重复计数）
        if score == best and r['id'] not in seen:
            seen.add(r['id']); hits.append(r)
    return hits


def build_pack(subject: str, detail: str, regions: list[dict], dry_run: bool) -> dict:
    text = f"{subject}\n{detail}"
    hits = match_region(text, regions)
    if len(hits) != 1:
        ids = "、".join(r["id"] for r in regions)
        if len(hits) > 1:
            reason = f"任务同时提到多个项目（{'、'.join(r['id'] for r in hits)}），请只留一个 region-id"
        else:
            reason = f"没认出要交给哪个项目，请在任务里写 region:<id>。可选：{ids}"
        return {"ok": False, "dry_run": dry_run, "reason": reason}
    r = hits[0]
    pack = {
        "ok": True,
        "dry_run": dry_run,
        "type": f"kai.task.{r['id']}",
        "region": r["id"],
        "name": r["name"],
        "path": r.get("path", ""),
        "guide": r.get("guide", "AGENTS.md"),
        "trust": r.get("trust", "review-required"),
        "subject": subject or r["id"],
        "detail": detail,
    }
    pname = preset_of(text)
    if pname:
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import dispatch_preset as dp
        proj = pathlib.Path(r["path"]) if r.get("path") else None
        pack["preset"] = dp.dispatch_view(dp.load_preset(REPO_ROOT, pname, proj))
    return pack


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="kai.task 直调入口：文本 -> kai.task.<region> 任务包")
    ap.add_argument("--text", default="", help="整段任务文本（无 subject/detail 之分时用）")
    ap.add_argument("--subject", default="")
    ap.add_argument("--detail", default="")
    ap.add_argument("--dry-run", action="store_true", help="只出包不派活（本入口本来就不派活，仅标记）")
    args = ap.parse_args(argv)
    subject = args.subject or args.text[:60]
    detail = args.detail or args.text
    pack = build_pack(subject, detail, load_regions(), args.dry_run)
    print(json.dumps(pack, ensure_ascii=False))
    return 0 if pack.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
