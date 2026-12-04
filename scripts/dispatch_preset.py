#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""派活侧读取 preset 的唯一入口（ADR-0049 D4：preset 必须有消费方）。

派活前先过这道：拿 `holder` / `posture` / `permissions` / `equipment` / `expires_at`，
不合契约或已过期就直接拒（fail-closed），不靠调用方自觉。

用法：
  python scripts/dispatch_preset.py --list [--project <项目根>]
  python scripts/dispatch_preset.py --name review-only [--project <项目根>] [--json]

退出码：0 可用 ／ 2 不合契约、已过期或缺件。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rolelib as rl  # noqa: E402

DISPATCH_KEYS = ("holder", "posture", "permissions", "target", "equipment", "expires_at")


def _age_days(expires: object) -> int | None:
    """expires_at 距今天的天数；已过期返回负数，解析不了返回 None。"""
    day = rl._iso_date(expires)
    if day is None:
        return None
    return (day - date.today()).days


def load_preset(root: Path, name: str, project: Path | None = None) -> dict:
    """读一份可派活的 preset；任何不合契约都抛 rl.RoleError（不降级、不猜默认）。"""
    data = rl.resolve_preset(root, name, project)
    missing = [k for k in DISPATCH_KEYS if k not in data]
    if missing:
        raise rl.RoleError(f"preset {name} 缺派活字段：{', '.join(missing)}")
    span = _age_days(data.get("expires_at"))
    if span is None:
        raise rl.RoleError(f"preset {name} 的 expires_at 读不出：{data.get('expires_at')!r}")
    if span < 0:
        raise rl.RoleError(f"preset {name} 已过期 {-span} 天，无期限派活不再合法（D3）")
    return data


def dispatch_view(data: dict) -> dict:
    """派活只需要看的字段，别把整份 preset 甩给下游。"""
    return {
        "name": data.get("name"),
        "source": data.get("_source"),
        "path": data.get("_path"),
        "holder": data.get("holder"),
        "lead": data.get("lead"),
        "posture": data.get("posture"),
        "permissions": data.get("permissions"),
        "target": data.get("target"),
        "equipment": data.get("equipment"),
        "expires_at": data.get("expires_at"),
        "days_left": _age_days(data.get("expires_at")),
        "warnings": rl.preset_warnings(data),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="派活侧 preset 读取入口（fail-closed）")
    ap.add_argument("--root", default=None, help="仓根，默认按脚本位置推断")
    ap.add_argument("--project", default=None, help="项目根（有 .ai/presets 时优先级最高）")
    ap.add_argument("--name", default=None, help="preset 名")
    ap.add_argument("--list", action="store_true", help="列出所有可见 preset 及来源")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    args = ap.parse_args(argv)

    root = Path(args.root) if args.root else Path(__file__).resolve().parents[1]
    project = Path(args.project) if args.project else None

    if args.list:
        rows = [
            {"name": name, "source": origin, "path": path.as_posix()}
            for name, (path, origin) in sorted(rl.preset_sources(root, project).items())
        ]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            for row in rows:
                print(f"{row['name']}（{row['source']}）：{row['path']}")
        return 0

    if not args.name:
        print("要么给 --name，要么给 --list", file=sys.stderr)
        return 2
    try:
        view = dispatch_view(load_preset(root, args.name, project))
    except rl.RoleError as exc:
        print(f"[拒] {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(view, ensure_ascii=False, indent=2))
    else:
        print(f"preset {view['name']}（{view['source']}）")
        for key in DISPATCH_KEYS:
            print(f"  {key}: {view[key]}")
        print(f"  days_left: {view['days_left']}")
        for warn in view["warnings"]:
            print(f"  ! {warn}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
