#!/usr/bin/env python3
"""v8 角色层 CLI：validate / profiles / prompt。

v8 是「三层 + 零同步」：

- L0 ``core/protocol/agent-core-protocol.md``（全员逐字共用）
- L1 ``roles/role-instructions/<role>.md``（角色身份唯一家）
- Profile ``adapters/profiles.json``（人 × 运行空间）

canon × 皮肤矩阵已随 v8 退役（旧入口 ``rolelib.load_canon`` / ``load_skin`` 已从代码中删除），
所以本 CLI 不再提供任何写盘渲染：``prompt`` 现读现拼、不落文件、不比对 canonical。
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rolelib  # noqa: E402


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def cmd_validate(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else repo_root()
    bad = rolelib.validate(root)
    if args.json:
        print(json.dumps({"root": str(root), "ok": not bad, "problems": bad},
                         ensure_ascii=False, indent=2))
        return 1 if bad else 0
    if bad:
        print(f"v8 角色层不合契约（{len(bad)} 处）：")
        for b in bad:
            print(f"  - {b}")
        return 1
    profiles = rolelib.load_profiles(root)
    roles = sorted({str((pf or {}).get("role") or "") for pf in profiles.values()} - {""})
    print(f"v8 角色层契约通过：核心协议 1 份 × 角色指令 {len(roles)} 份 × Profile {len(profiles)} 条")
    return 0


def cmd_profiles(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else repo_root()
    try:
        profiles = rolelib.load_profiles(root)
    except rolelib.RoleError as e:
        print(str(e), file=sys.stderr)
        return 2
    if not profiles:
        print(f"{rolelib.PROFILES_REL} 没有可用 Profile", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(profiles, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    for pid in sorted(profiles):
        pf = profiles[pid] or {}
        print(f"{pid}\trole={pf.get('role')}\tstatus={pf.get('status')}\ttier={pf.get('tier')}")
    return 0


def cmd_prompt(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else repo_root()
    bad = rolelib.validate(root)
    if bad:
        print("角色层不合契约，拒绝拼装：", file=sys.stderr)
        for b in bad:
            print(f"  - {b}", file=sys.stderr)
        return 2
    try:
        text = rolelib.render_v8_prompt(root, args.profile, with_trails=args.with_trails)
    except rolelib.RoleError as e:
        print(str(e), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"root": str(root), "profile": args.profile,
                          "chars": len(text), "prompt": text},
                         ensure_ascii=False, indent=2))
        return 0
    print(text)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="v8 角色层：核心协议 + 角色指令 + Profile")
    ap.add_argument("--root", default=None, help="仓根（默认脚本所在仓）")
    ap.add_argument("--json", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("validate", help="校验 v8 三层契约（不写盘）")
    sub.add_parser("profiles", help="列出可用 Profile")

    pp = sub.add_parser("prompt", help="按 Profile 现读拼装提示词（零同步，不写盘）")
    pp.add_argument("--profile", required=True, help="Profile id，见 profiles 子命令")
    pp.add_argument("--with-trails", dest="with_trails", action="store_true",
                    help="注入路由账本的否决/前置条件两块（默认不注入，省 token）")

    args = ap.parse_args()
    handler = {"validate": cmd_validate, "profiles": cmd_profiles, "prompt": cmd_prompt}[args.cmd]
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
