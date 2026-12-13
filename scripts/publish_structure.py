#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kai-mode 结构快照 · 一键出图出页。

为什么要有这个脚本
------------------
结构页首屏那张「四层链路图」以前是四张 CSS 卡片手拼的，改一次数一次格子。
现在改成真矢量图：仓内源码 → architecture.json → archify 出 SVG → 内联进页面。
中间每一步都有坑（见下方 RULES），所以一步也不许人在命令行手敲。

RULES（踩过的坑，别改回去）
--------------------------
1. archify finalize 必须跑在 ext4（WSL 里）。在 Windows 的 DrvFs/overlay 上，
   finalize 的证据发布阶段会报 finalize-receipt-* 或 output/target-changed，
   并且是稳定复现，不是偶发。
2. archify 的配色规则挂在 [data-theme="dark"] 下，内联时必须给 <svg> 补
   data-theme="dark"，否则填充色全丢。
3. archify 的 CSS 变量定义在它自己的 :root 上，内联后不生效，必须重挂到
   svg[data-node-ui] 作用域，不能污染宿主页面。
4. 抽出来的 SVG 必须剥掉 <?xml?> / <!DOCTYPE>、不能带固定 width/height，
   否则页面缩放会失真。

用法
----
  python scripts/publish_structure.py                 # 全流程，出整页
  python scripts/publish_structure.py --skip-render   # 复用 temp/structure.html
  python scripts/publish_structure.py --svg-only      # 只更新内联 SVG
退出码：0 成功；2 环境不满足；3 取数失败；4 validate 失败；5 finalize 失败；
        6 SVG 抽取失败；7 页面门禁不达标。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DEFAULT = os.path.dirname(_HERE)

WORK_WIN = os.environ.get("KAI_ARCHIFY_WORK", r"D:\kaikaikid\temp\archify-run")
ARCHIFY_WSL = os.environ.get("ARCHIFY_WSL_DIR", "/root/archify")
ARCHIFY_WSL_WORK = "/root/work"

QUALITY = os.environ.get("KAI_ARCHIFY_QUALITY", "showcase")

# 页面门禁：不达标就不许出页（T4 doctor 用的是同一组阈值）
MIN_SVG = 1
MIN_LEGEND = 4
MIN_NODES = 12


def log(msg: str) -> None:
    print(f"[publish_structure] {msg}", flush=True)


def win_to_wsl(path: str) -> str:
    p = os.path.abspath(path)
    drive, rest = os.path.splitdrive(p)
    if not drive:
        return p.replace("\\", "/")
    return "/mnt/" + drive.rstrip(":").lower() + rest.replace("\\", "/")


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", **kw)


def run_wsl(args: list[str], log_path: str, timeout: int = 900) -> tuple[int, str]:
    """跑 wsl 命令并把输出落文件。

    不能对 wsl.exe 用 capture_output：它拉起的 wslhost 会继承管道句柄，
    communicate 会一直等不到 EOF，表现就是整条命令静默挂住。
    """
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    with open(log_path, "w", encoding="utf-8", errors="replace") as fh:
        p = subprocess.run(["wsl", "-u", "root", "-e"] + args,
                           stdin=subprocess.DEVNULL, stdout=fh,
                           stderr=subprocess.STDOUT, timeout=timeout)
    with open(log_path, encoding="utf-8", errors="replace") as fh:
        return p.returncode, fh.read()


def clean_stream(text: str) -> str:
    return "\n".join(ln for ln in (text or "").splitlines()
                     if "CLIXML" not in ln and not ln.startswith("<Objs"))


def check_wsl_archify(work_win: str) -> None:
    code, out = run_wsl(["bash", "-lc", f"test -f {ARCHIFY_WSL}/bin/archify.mjs && echo Y"],
                        os.path.join(work_win, "wsl-check.log"), timeout=120)
    if code != 0 or "Y" not in out:
        log(f"WSL 里没有 archify：{ARCHIFY_WSL}/bin/archify.mjs")
        log("先装：cp -a <archify 目录> /root/archify（必须在 ext4 上，不要放 /mnt）")
        log(clean_stream(out)[-800:])
        raise SystemExit(2)


def build_architecture(repo: str, work_win: str) -> str:
    out = os.path.join(work_win, "structure.architecture.json")
    r = run([sys.executable, os.path.join(_HERE, "archify_build.py"),
             "--repo", repo, "--out", out])
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.stderr.strip():
        print(r.stderr.strip(), file=sys.stderr)
    if r.returncode != 0 or not os.path.isfile(out):
        log("取数失败：archify_build.py 没产出 architecture.json")
        raise SystemExit(3)
    log(f"architecture.json -> {out} ({os.path.getsize(out)}B)")
    return out


RENDER_SH = """#!/bin/bash
set -u
export ARCHIFY_CHROME_NO_SANDBOX=1
ARCH={arch}
W={work_wsl}
O={out_wsl}
REPO={repo_wsl}
rm -rf "$W"; mkdir -p "$W"
cp "$O/structure.architecture.json" "$W/structure.architecture.json" || exit 3
cd "$ARCH" || exit 2
node bin/archify.mjs validate architecture "$W/structure.architecture.json" \
  --repo-root "$REPO" --json > "$W/validate.json" 2>&1
V=$?
if [ $V -ne 0 ]; then
  echo "VALIDATE_FAIL"; head -c 2400 "$W/validate.json"; exit 4
fi
node bin/archify.mjs finalize architecture "$W/structure.architecture.json" \
  "$W/structure.html" --repo-root "$REPO" --quality {quality} --json \
  > "$W/finalize.json" 2>"$W/err.log"
F=$?
cat "$W/err.log" >&2
if [ $F -ne 0 ] || ! grep -q '"status":"pass"' "$W/finalize.json"; then
  echo "FINALIZE_FAIL"; head -c 2400 "$W/finalize.json"; exit 5
fi
cp -f "$W/structure.html" "$O/structure.html"
cp -f "$W/finalize.json" "$O/finalize.json" 2>/dev/null
cp -f "$W/structure.browser-check.json" "$O/browser-check.json" 2>/dev/null
echo "RENDER_OK"
"""


def render_with_archify(repo: str, work_win: str) -> str:
    check_wsl_archify(work_win)
    os.makedirs(work_win, exist_ok=True)
    sh_path = os.path.join(work_win, "render.sh")
    body = RENDER_SH.format(
        arch=ARCHIFY_WSL,
        work_wsl=ARCHIFY_WSL_WORK,
        out_wsl=win_to_wsl(work_win),
        repo_wsl=win_to_wsl(repo),
        quality=QUALITY,
    )
    # 必须是 LF：CRLF 进 bash 会报 $'\r': command not found
    with open(sh_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)
    code, out = run_wsl(["bash", win_to_wsl(sh_path)],
                        os.path.join(work_win, "render.log"), timeout=900)
    out = clean_stream(out)
    print(out.strip()[:3000])
    html = os.path.join(work_win, "structure.html")
    if code != 0 or not os.path.isfile(html):
        log(f"archify 渲染失败（exit={code}），日志：{os.path.join(work_win, 'render.log')}")
        raise SystemExit(5)
    log(f"structure.html -> {html} ({os.path.getsize(html)}B)")
    return html


def extract_svg(html_text: str) -> str:
    """抽 <svg>，把 archify 的配色变量重挂到 svg 作用域，补 data-theme=dark。"""
    if "<svg" not in html_text:
        raise SystemExit(6)
    i = html_text.index("<svg")
    j = html_text.index("</svg>") + len("</svg>")
    svg = html_text[i:j]
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>", "", svg)

    # archify 的 :root 变量（页面根定义，内联后失效）→ 钉进 svg 作用域
    var_css = ""
    m = re.search(r":root\s*,\s*\[data-theme=\"dark\"\]\s*\{(.*?)\n\s*\}", html_text, re.S)
    if not m:
        m = re.search(r":root\s*\{(.*?)\n\s*\}", html_text, re.S)
    if m:
        pairs = re.findall(r"(--[A-Za-z0-9-]+)\s*:\s*([^;]+);", m.group(1))
        var_css = "svg[data-node-ui]{" + "".join(f"{k}:{v.strip()};" for k, v in pairs) + "}"
    if not var_css:
        log("警告：没在 archify 产物里找到 :root 变量，配色可能丢")

    if re.search(r"<style[^>]*>", svg):
        svg = re.sub(r"(<style[^>]*>)", r"\1\n" + var_css.replace("\\", "\\\\"), svg, count=1)
    else:
        svg = re.sub(r"(<svg\b[^>]*>)", r"\1<style>" + var_css.replace("\\", "\\\\") + "</style>", svg, count=1)

    # 配色规则挂在 [data-theme="dark"] 下，缺了就全丢
    if 'data-theme=' not in svg[: svg.index(">") + 1]:
        svg = svg.replace("<svg ", '<svg data-theme="dark" ', 1)
    svg = svg.replace('lang="en"', 'lang="zh-CN"', 1)
    # archify 把图例标题写死成英文 Legend，中文页面里该是「图例」。
    # 精确匹配到才换，archify 改文案后自动失效并留痕，不做模糊替换。
    if ">Legend</text>" in svg:
        svg = svg.replace(">Legend</text>", ">图例</text>")
    else:
        log("提示：没找到 >Legend</text>，图例标题保持 archify 原样")
    # 固定宽高会让内联后失真：只留 viewBox
    head_end = svg.index(">") + 1
    head = re.sub(r'\s(?:width|height)="\d+(?:px)?"', "", svg[:head_end])
    svg = head + svg[head_end:]

    # 旧版 archify 把图例压在图最底部（y≈1084），内联后首屏看不见，要整组平移上来。
    # 2026-12-13 起行距压到 160、viewBox 收到 840，图例已落在内容底边之内，整图进首屏即见；
    # 这里只在遇到旧版 1120 画布时兜底，正常不再触发。
    if '<g data-legend=""' in svg and 'y="1084"' in svg:
        svg = svg.replace('<g data-legend=""', '<g data-legend="" transform="translate(0 -1050)"', 1)
        svg, n = re.subn(r'viewBox="0 0 (\d+) 1120"', r'viewBox="0 0 \1 1060"', svg, count=1)
        log(f"图例上提 1050px、画布收高 60px（viewBox 改写 {n} 处）")
    else:
        log("提示：没找到图例组 y=1084，按新画布处理（图例应已落在内容底边内），不做整组平移")
    return svg


def page_stats(page: str) -> dict:
    return {
        "svg": page.count("<svg"),
        "legend": page.count("c-region") + page.count("图例"),
        "nodes": page.count("data-node-id="),
        "bytes": len(page.encode("utf-8")),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=REPO_DEFAULT)
    ap.add_argument("--out", default="kai-mode-structure-flow.html")
    ap.add_argument("--work", default=WORK_WIN)
    ap.add_argument("--svg-out", default=None, help="内联 SVG 落盘路径，默认 <repo>/temp/structure.inline.svg")
    ap.add_argument("--skip-render", action="store_true", help="复用 <work>/structure.html")
    ap.add_argument("--svg-only", action="store_true")
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    work = os.path.abspath(args.work)
    os.makedirs(work, exist_ok=True)

    if args.skip_render:
        html_path = os.path.join(work, "structure.html")
        if not os.path.isfile(html_path):
            log(f"--skip-render 但没找到 {html_path}")
            return 5
        log(f"复用 {html_path} ({os.path.getsize(html_path)}B)")
    else:
        build_architecture(repo, work)
        html_path = render_with_archify(repo, work)

    svg = extract_svg(open(html_path, encoding="utf-8").read())
    svg_out = args.svg_out or os.path.join(repo, "temp", "structure.inline.svg")
    os.makedirs(os.path.dirname(svg_out), exist_ok=True)
    with open(svg_out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(svg)
    log(f"内联 SVG -> {svg_out} ({len(svg.encode('utf-8'))}B, "
        f"节点 {svg.count('data-node-id=')} 个)")
    if args.svg_only:
        return 0

    out_path = args.out if os.path.isabs(args.out) else os.path.join(repo, args.out)
    env = dict(os.environ, KAI_STRUCTURE_SVG=svg_out)
    r = run([sys.executable, os.path.join(_HERE, "build_kai_mode_map.py"),
             "--out", out_path, "--doctor"], env=env)
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.stderr.strip():
        print(r.stderr.strip(), file=sys.stderr)
    if r.returncode != 0 or not os.path.isfile(out_path):
        log("页面生成失败")
        return 7

    page = open(out_path, encoding="utf-8").read()
    st = page_stats(page)
    log(f"页面 -> {out_path} ({st['bytes']}B) svg={st['svg']} 图例/区域={st['legend']} 节点={st['nodes']}")

    fails = []
    if st["svg"] < MIN_SVG:
        fails.append(f"<svg> {st['svg']} < {MIN_SVG}")
    if st["legend"] < MIN_LEGEND:
        fails.append(f"图例/区域 {st['legend']} < {MIN_LEGEND}")
    if st["nodes"] < MIN_NODES:
        fails.append(f"节点 {st['nodes']} < {MIN_NODES}")
    if fails:
        log("门禁不达标：" + "；".join(fails))
        return 7
    log("门禁通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
