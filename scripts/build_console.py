#!/usr/bin/env python3
"""构建 kai-mode 中控台：把 console/ 的四个分区 + 首页汇成一页自包含 HTML。

用法：
    python scripts/build_console.py                 # 写 console/dist/kai-console.html
    python scripts/build_console.py --check         # 不写盘，只比对产物是否最新（不一致非零退出）
    python scripts/build_console.py --out <path>    # 自定义输出位置

产物是单文件：tokens.css 与 kai-ui.js 内联，不引外链、不用相对路径，
既能 file:// 直开，也能整份发布成 artifact（T18 再登记）。

退出码：0 绿；1 产物过期或写入失败；2 构建期读数异常（仍会写盘，便于看现场）。
"""

import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(ROOT, "console", "dist", "kai-console.html")


def _prepare_paths(root=ROOT):
    """让 console 包与 ui/figures.py 可导入：构建期只读仓内源码，不碰宿主运行时。"""
    for path in (os.path.join(root, "ui"), root, os.path.join(root, "scripts")):
        if path not in sys.path:
            sys.path.insert(0, path)


def render(root=ROOT):
    """返回产物全文。同一份事实快照重复构建字节一致。"""
    _prepare_paths(root)
    from console import facts as F  # noqa: PLC0415 - 需先注入 sys.path
    from console import shell  # noqa: PLC0415

    ctx = {"facts": F.read_facts(root), "root": root}
    return shell.build_document(root, ctx)


def missing_facts(facts):
    """哪些数字取不到：交给调用方如实报告，不填零。"""
    out = []
    for key in ("skills", "plugins", "checks", "flights"):
        item = facts.get(key) or {}
        if item.get("value") is None:
            out.append("%s：%s" % (key, item.get("reason") or "数据源不在"))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="构建 kai-mode 中控台单文件产物")
    parser.add_argument("--out", default=DEFAULT_OUT, help="输出路径（默认 console/dist/kai-console.html）")
    parser.add_argument("--check", action="store_true", help="只比对产物是否为最新，不写盘")
    parser.add_argument("--root", default=ROOT, help="仓库根（默认本脚本上一级）")
    parser.add_argument("--quiet", action="store_true", help="只输出结论行")
    args = parser.parse_args(argv)

    _prepare_paths(args.root)
    from console import facts as F  # noqa: PLC0415

    facts = F.read_facts(args.root)
    gaps = missing_facts(facts)
    html = render(args.root)

    if args.check:
        if not os.path.exists(args.out):
            print("[过期] 产物不存在：%s" % args.out)
            return 1
        from console import shell  # noqa: PLC0415 - 需先注入 sys.path

        with open(args.out, encoding="utf-8", newline="") as fh:
            head = fh.read(4000)
        found = re.search(r'<meta name="kai-build-digest" content="([0-9a-f]{16})">', head)
        now = shell.source_digest(args.root)
        if not found:
            print("[过期] 产物没写源码指纹，重跑 python scripts/build_console.py")
            return 1
        if found.group(1) != now:
            print("[过期] 产物由旧源码生成（产物 %s / 当前 %s），请重跑 "
                  "python scripts/build_console.py" % (found.group(1), now))
            print("  产物：%s" % args.out)
            return 1
        print("[绿] 产物由当前源码生成（指纹 %s｜%d 字符）" % (now, len(html)))
        return 0 if not gaps else 2

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="") as fh:
        fh.write(html)
    if not args.quiet:
        print("[写盘] %s（%d 字符）" % (args.out, len(html)))
        print("[读数] 技能 %s｜插件 %s｜门禁项 %s｜在办票 %s"
              % (facts["skills"].get("value"), facts["plugins"].get("value"),
                 facts["checks"].get("value"), facts["flights"].get("value")))
    if gaps:
        for gap in gaps:
            print("[取不到] %s" % gap)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
