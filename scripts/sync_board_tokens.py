# -*- coding: utf-8 -*-
"""把 ui/tokens.css 的令牌段同步成 board 插件内的派生副本。

为什么要派生一份：board 是独立插件，随插件分发到别的仓时没有仓根 ui/tokens.css，
而看板产物必须单文件自包含（`<style>` 内联），运行时无处引用正本。
所以插件内带一份逐字副本，由本脚本生成、由门禁（doctor `board-tokens-sync`
与 tests/test_render_assets.py::test_tokens_derived_from_single_source）钉住不漂移。

用法：
    python scripts/sync_board_tokens.py          # 生成 / 覆盖副本
    python scripts/sync_board_tokens.py --check  # 只校验，不写盘（门禁用）

退出码：0 = 一致或已写入；1 = --check 模式下发现漂移。
"""
import argparse
import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO_ROOT, "ui", "tokens.css")
DST = os.path.join(REPO_ROOT, "apps", "skills", "board", "boarddata", "assets", "tokens.css")  # R5：board 技能迁 apps/skills/

HEADER = """/* kai-mode 看板皮肤 · 令牌派生副本（勿手改）
 * 派生来源：ui/tokens.css（全站唯一令牌来源）
 * 生成方式：python scripts/sync_board_tokens.py
 * 为什么落一份：board 是独立插件，随插件分发到别的仓时没有 ui/tokens.css，
 *   产物又要自包含（单文件内联），只能在插件内带一份逐字副本。
 * 防漂移：doctor 判据 board-tokens-sync 逐令牌比对值，不一致即红。
 */

"""


def _block_end(text, i):
    """从 i（指向 '{'）起算，返回匹配到的大括号之后的下标。"""
    depth = 0
    while i < len(text):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("ui/tokens.css 大括号不配对")


def render_tokens_css(src_text):
    """从正本里切出 `:root {}` 与 `html[data-theme=\"dark\"] {}` 两段，加派生头注释。"""
    start = src_text.find(":root {")
    dark = src_text.find('html[data-theme="dark"] {')
    if start < 0 or dark < 0 or dark < start:
        raise ValueError("ui/tokens.css 缺 :root 或 dark 段，结构变了请先修同步脚本")
    root_block = src_text[start:_block_end(src_text, start)]
    dark_block = src_text[dark:_block_end(src_text, dark)]
    return HEADER + root_block + "\n\n" + dark_block + "\n"


def tokens_of(text):
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", text))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验不写盘")
    args = ap.parse_args(argv)

    with open(SRC, encoding="utf-8") as f:
        want = render_tokens_css(f.read())

    if args.check:
        if not os.path.isfile(DST):
            print("红：缺 %s，请跑 python scripts/sync_board_tokens.py" % DST)
            return 1
        with open(DST, encoding="utf-8") as f:
            have = f.read()
        if have == want:
            print("绿：assets/tokens.css 与 ui/tokens.css 一致（%d 个令牌）"
                  % len(tokens_of(have)))
            return 0
        drift = {k: (tokens_of(want).get(k), v)
                 for k, v in tokens_of(have).items()
                 if tokens_of(want).get(k, "").strip() != v.strip()}
        print("红：assets/tokens.css 与 ui/tokens.css 漂移 %d 个令牌" % len(drift))
        for k, (a, b) in list(drift.items())[:10]:
            print("   %s  正本=%r  副本=%r" % (k, a, b))
        print("修：python scripts/sync_board_tokens.py")
        return 1

    with open(DST, "w", encoding="utf-8", newline="\n") as f:
        f.write(want)
    print("已同步 %s（%d 字节，%d 个令牌）" % (DST, len(want.encode("utf-8")), len(tokens_of(want))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
