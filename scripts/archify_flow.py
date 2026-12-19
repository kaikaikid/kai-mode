#!/usr/bin/env python3
"""archify_flow.py — 把「代码分析 → 结构化数据 → 门禁校验 → 可交互交付物」串成一条链。

四阶段与本脚本的对应：

  1 代码分析   build_kai_mode_map.collect() 取仓内事实（archify_build.py 复用）
  2 结构化数据 产 <type>.architecture.json（schema-first 候选，不画坐标即不写样式）
  3 门禁校验   WSL ext4 内跑 validate → finalize，四道闸全 pass 才算过
  4 可交互交付 回取原生 Viewer HTML（不抽 SVG），校 sha256 与收据一致

归口交接（R5）：本链（取数→校验→交付）的 owner 不再是 smith 技能本身
（已迁应用层 `apps/skills/smith/`，只留使用说明）；脚本本身归口在
`scripts/archify_flow.py`＋`scripts/archify_build.py`，页面门禁归口在
`scripts/doctorlib/checks_page.py`。改链改这里，不改已迁出的技能正文。

与 publish_structure.py 的区别（后者保留，不要合并）：

  * 不抽 SVG。extract_svg 把 Viewer 拆成裸矢量图，再靠五处正则补丁
    （补 data-theme、重挂 :root、删 style、改图例文案、平移 y、改 viewBox）
    硬塞进页面，Viewer 一改就崩——结构快照页"崩"的技术根因就在这里。
  * 收据当证据。finalize 的 status / gates / artifact.sha256 逐项校验，
    非零退出与假 pass 一律失败，禁止"看着像成了"就算成。
  * 每次独立目录。收据是 sidecar，同目录重复跑会报
    finalize-receipt-changed-during-inspection；这里按 run-id 分目录。

平台硬约束（实测，不要试图绕过）：

  在 NTFS 上跑 validate / finalize 必失败，报 output/target-changed
  （candidate-identity-changed）。archify 的原子发布要对比候选文件与目标的
  stat 身份，Windows 上拿不到稳定 inode。所以第 3、4 阶段一律进 WSL ext4，
  候选与产物也必须在 ext4 侧生成再回取。

退出码：
  0 成功 / 2 环境不满足 / 3 取数失败 / 4 门禁失败 / 5 交付校验失败 / 6 产物漂移
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DEFAULT = os.path.dirname(HERE)

ARCHIFY_WSL = os.environ.get("ARCHIFY_WSL_DIR", "/root/archify")
WSL_WORK_ROOT = os.environ.get("ARCHIFY_WSL_WORK_ROOT", "/root/work")

GATE_KEYS = ("validate", "deliver", "check", "browser-check")


def log(msg: str) -> None:
    print("[archify_flow] %s" % msg, flush=True)


def win_to_wsl(path: str) -> str:
    p = os.path.abspath(path)
    drive, rest = os.path.splitdrive(p)
    if not drive:
        return p.replace("\\", "/")
    return "/mnt/" + drive.rstrip(":").lower() + rest.replace("\\", "/")


def run_wsl(args: list[str], log_path: str, timeout: int = 900) -> tuple[int, str]:
    """跑 wsl 命令并把输出落文件。

    不能对 wsl.exe 用 capture_output：拉起的 wslhost 继承管道句柄，
    communicate 等不到 EOF，整条命令静默挂住。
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


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


# ---------------------------------------------------------------- 阶段 1+2


def stage_collect(repo: str, run_dir: str) -> str:
    """取数并产结构化候选。失败即退出，不进入门禁。"""
    out = os.path.join(run_dir, "structure.architecture.json")
    r = subprocess.run([sys.executable, os.path.join(HERE, "archify_build.py"),
                        "--repo", repo, "--out", out],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in (r.stdout or "").strip().splitlines():
        log(line)
    for line in (r.stderr or "").strip().splitlines():
        print(line, file=sys.stderr)
    if r.returncode != 0 or not os.path.isfile(out):
        log("阶段2 失败：archify_build.py 没产出候选 JSON")
        raise SystemExit(3)
    try:
        data = json.load(open(out, encoding="utf-8"))
    except Exception as exc:
        log("阶段2 失败：候选 JSON 不可解析（%s）" % exc)
        raise SystemExit(3)
    n = len(data.get("components") or [])
    if n < 1:
        log("阶段2 失败：候选里 components 为 0，空图不许进闸")
        raise SystemExit(3)
    log("阶段2 通过：components=%d bytes=%d" % (n, os.path.getsize(out)))
    return out


# ---------------------------------------------------------------- 阶段 3


RENDER_SH = """#!/bin/bash
set -u
export ARCHIFY_CHROME_NO_SANDBOX=1
ARCH={arch}
SRC={src_wsl}
W={work_wsl}
REPO={repo_wsl}
QUALITY={quality}
mkdir -p "$W" || exit 2
cd "$ARCH" || exit 2
cp -f "$SRC" "$W/structure.architecture.json" || exit 3
node bin/archify.mjs validate architecture "$W/structure.architecture.json" \\
  --repo-root "$REPO" --json > "$W/validate.json" 2>&1
V=$?
if [ $V -ne 0 ]; then
  echo "VALIDATE_FAIL"; head -c 2400 "$W/validate.json"; exit 4
fi
node bin/archify.mjs finalize architecture "$W/structure.architecture.json" \\
  "$W/structure.html" --repo-root "$REPO" --quality "$QUALITY" --json \\
  > "$W/finalize.json" 2>"$W/err.log"
F=$?
cat "$W/err.log" 2>/dev/null >&2
if [ $F -ne 0 ]; then
  echo "FINALIZE_FAIL rc=$F"; head -c 2400 "$W/finalize.json"; exit 4
fi
echo "RENDER_DONE"
"""


def stage_gate(repo: str, run_dir: str, candidate: str, run_id: str,
               quality: str) -> dict:
    """在 WSL ext4 内跑 validate + finalize，回取收据并逐项校验。"""
    work_wsl = "%s/%s" % (WSL_WORK_ROOT, run_id)
    sh_path = os.path.join(run_dir, "render.sh")
    body = RENDER_SH.format(arch=ARCHIFY_WSL, src_wsl=win_to_wsl(candidate),
                            work_wsl=work_wsl, repo_wsl=win_to_wsl(repo),
                            quality=quality)
    # 必须 LF：CRLF 进 bash 会报 $'\r': command not found
    with open(sh_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)

    code, out = run_wsl(["bash", win_to_wsl(sh_path)],
                        os.path.join(run_dir, "gate.log"), timeout=900)
    out = clean_stream(out)
    if code != 0 or "RENDER_DONE" not in out:
        log("阶段3 失败（rc=%s）" % code)
        tail = out.strip().splitlines()[-40:]
        for line in tail:
            print("  " + line, file=sys.stderr)
        raise SystemExit(4)

    # 收据回取：finalize.json 是唯一合格证据
    local_fin = os.path.join(run_dir, "finalize.json")
    for name in ("finalize.json", "structure.finalize-summary.json",
                 "structure.browser-check.json", "structure.html"):
        run_wsl(["bash", "-lc", "cp -f %s/%s %s/ 2>/dev/null || true"
                 % (work_wsl, name, win_to_wsl(run_dir))],
                os.path.join(run_dir, "fetch.log"), timeout=120)
    if not os.path.isfile(local_fin):
        log("阶段4 失败：收据没回取到 %s" % local_fin)
        raise SystemExit(5)

    receipt = json.load(open(local_fin, encoding="utf-8"))
    if receipt.get("status") != "pass" or not receipt.get("ok"):
        log("阶段3 判负：finalize 收据 status=%s ok=%s"
            % (receipt.get("status"), receipt.get("ok")))
        for d in (receipt.get("diagnostics") or [])[:5]:
            print("  %s: %s" % (d.get("code"), d.get("message")), file=sys.stderr)
        raise SystemExit(4)

    gates = receipt.get("gates") or {}
    bad = [k for k in GATE_KEYS if gates.get(k) != "pass"]
    if bad:
        log("阶段3 判负：门禁未全绿 %s" % ", ".join("%s=%s" % (k, gates.get(k))
                                                   for k in bad))
        raise SystemExit(4)
    log("阶段3 通过：validate/deliver/check/browser-check 四闸全绿")

    html = os.path.join(run_dir, "structure.html")
    want = ((receipt.get("artifact") or {}).get("sha256") or "").lower()
    if not os.path.isfile(html):
        log("阶段4 失败：Viewer HTML 没回来")
        raise SystemExit(5)
    got = sha256_file(html)
    if want and got != want:
        log("阶段4 失败：产物指纹与收据不符（收据 %s… 实得 %s…）"
            % (want[:12], got[:12]))
        raise SystemExit(5)
    log("阶段4 校验：sha256 与收据一致 %s…（%d 字节）" % (got[:12], os.path.getsize(html)))

    rec = receipt.get("visualReviewRecommendation") or {}
    if rec.get("action") and rec.get("action") != "none":
        sig = rec.get("signals") or {}
        log("布局建议：%s（%s）；按 references/architecture-layout-repair.md "
            "修一轮再 finalize 一次，不要起第二轮摆位"
            % (rec.get("action"), json.dumps(sig, ensure_ascii=False)))
        for hint in (rec.get("hints") or [])[:3]:
            log("  hint: %s" % hint)
    return {"receipt": receipt, "html": html, "sha256": got}


# ---------------------------------------------------------------- 阶段 4


def stage_deliver(res: dict, run_dir: str, out: str) -> str:
    """交付原生 Viewer HTML，并留一份精简收据快照。"""
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    shutil.copyfile(res["html"], out)
    receipt = res["receipt"]
    slim = {
        "schema": "kai-mode/archify-delivery@1",
        "artifact": os.path.abspath(out),
        "sha256": res["sha256"],
        "bytes": os.path.getsize(out),
        "type": receipt.get("type"),
        "quality": receipt.get("quality"),
        "gates": receipt.get("gates"),
        "repositoryReferences": receipt.get("repositoryReferences"),
        "visualReviewRecommendation": {
            "action": (receipt.get("visualReviewRecommendation") or {}).get("action"),
            "signals": (receipt.get("visualReviewRecommendation") or {}).get("signals"),
        },
        "archifyVersion": (receipt.get("update") or {}).get("installedVersion"),
        "runDir": os.path.abspath(run_dir),
    }
    side = os.path.splitext(out)[0] + ".receipt.json"
    with open(side, "w", encoding="utf-8") as fh:
        json.dump(slim, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    log("阶段4 交付：%s" % out)
    log("  收据快照：%s" % side)
    return out


# ---------------------------------------------------------------- 漂移比对


def check_drift(out: str, run_dir: str, candidate_fingerprint: str) -> int:
    """候选变了或产物丢了，才算漂移；纯时间戳变化不算。"""
    side = os.path.splitext(out)[0] + ".receipt.json"
    if not os.path.isfile(out) or not os.path.isfile(side):
        log("漂移：产物或收据快照缺失（%s）" % out)
        return 6
    slim = json.load(open(side, encoding="utf-8"))
    if (slim.get("candidateFingerprint") or "") != candidate_fingerprint:
        log("漂移：候选 JSON 与上次交付时不一致，需重跑 archify_flow")
        return 6
    got = sha256_file(out)
    if slim.get("sha256") and got != slim["sha256"]:
        log("漂移：产物指纹变了（收据 %s… 实得 %s…）"
            % (slim["sha256"][:12], got[:12]))
        return 6
    log("无漂移：%s" % out)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="kai-mode 的 archify 四阶段链路：取数 → 候选 → 门禁 → 交付")
    ap.add_argument("--repo", default=REPO_DEFAULT, help="kai-mode 仓根")
    ap.add_argument("--out", default=os.path.join("workbench", "dist", "structure.html"),
                    help="Viewer HTML 交付路径")
    ap.add_argument("--quality", default="showcase", choices=["standard", "showcase"])
    ap.add_argument("--run-id", default="", help="运行标识，默认按时间戳生成")
    ap.add_argument("--check", action="store_true",
                    help="只比对漂移，不重跑门禁")
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    out = os.path.abspath(args.out if os.path.isabs(args.out)
                          else os.path.join(repo, args.out))
    run_id = args.run_id or ("run-" + re.sub(r"\D", "", __import__("time").strftime("%Y%m%d%H%M%S")))
    run_dir = os.path.join(repo, "temp", "archify-run", run_id)

    if args.check:
        cand = os.path.join(run_dir, "structure.architecture.json")
        if not os.path.isfile(cand):
            log("漂移：没有可比对的候选（%s）" % cand)
            return 6
        return check_drift(out, run_dir, sha256_file(cand))

    os.makedirs(run_dir, exist_ok=True)
    log("run_dir = %s" % run_dir)

    cand = stage_collect(repo, run_dir)
    fp = sha256_file(cand)
    res = stage_gate(repo, run_dir, cand, run_id, args.quality)
    stage_deliver(res, run_dir, out)

    # 候选指纹写进收据快照，供 --check 判漂移
    side = os.path.splitext(out)[0] + ".receipt.json"
    slim = json.load(open(side, encoding="utf-8"))
    slim["candidateFingerprint"] = fp
    with open(side, "w", encoding="utf-8") as fh:
        json.dump(slim, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
