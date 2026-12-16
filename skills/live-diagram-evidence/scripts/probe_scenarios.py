#!/usr/bin/env python3
"""四场景漂移自测：验证 check 的 fresh/stale 判定与符号级摘要。

用法：
    python probe_scenarios.py --repo <被分析仓库> [--evidence evidence.json] [--keep]

流程：capture → A 基线 → B 头部插行 → C 改函数体 → D 文件消失 → 逐场景 check 并比对期望。
每个场景结束都把源文件按原字节写回；D 场景用 os.replace 改名模拟消失，随后改回。
--keep 保留中间 drift_*.json，默认写入系统临时目录。
零第三方依赖，只做可控扰动并立即复原，不修改业务代码。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, "live_evidence.py")
PY = sys.executable


def run(args):
    return subprocess.run([PY, CLI] + args, capture_output=True, text=True, encoding="utf-8")


def capture(repo, out):
    r = run(["capture", repo, "--out", out])
    if r.returncode != 0:
        raise SystemExit("capture failed: " + (r.stderr or r.stdout))
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def check(repo, evidence_path, out):
    r = run(["check", repo, "--evidence", evidence_path, "--out", out])
    if not os.path.exists(out):
        raise SystemExit("check produced nothing: " + (r.stderr or r.stdout))
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def pick_target(ev, repo):
    """挑被依赖最多的源文件，保证 D 场景能打出 missing。"""
    by_path = {}
    for rel in ev.get("relationships", []):
        for s in rel.get("sources", []):
            by_path[s["path"]] = by_path.get(s["path"], 0) + 1
    if by_path:
        rel = max(by_path, key=by_path.get)
        return os.path.join(repo, rel), rel
    for n in ev.get("nodes", []):
        for s in n.get("sources", []):
            return os.path.join(repo, s["path"]), s["path"]
    raise SystemExit("no source file found in evidence")


def summary(drift):
    s = drift.get("summary", {})
    sym = {"valid": 0, "moved": 0, "changed": 0, "missing": 0}
    for v in drift.get("nodes", {}).values():
        lv = (v.get("symbol_level") or {}).get("summary") or {}
        for k in sym:
            sym[k] += int(lv.get(k, 0) or 0)
    return {
        "verdict": s.get("verdict"),
        "nodes": s.get("nodes", {}),
        "rel": s.get("relationships", {}),
        "sym": sym,
        "abnormal": [k for k, v in drift.get("nodes", {}).items()
                     if v.get("status") not in (None, "valid")][:5],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()

    repo = os.path.abspath(a.repo)
    work = os.path.join(HERE, "drift-probe") if a.keep else tempfile.mkdtemp(prefix="live-evidence-probe-")
    os.makedirs(work, exist_ok=True)
    ev_path = a.evidence or os.path.join(work, "evidence.json")

    if a.evidence:
        with open(ev_path, encoding="utf-8") as f:
            ev = json.load(f)
    else:
        ev = capture(repo, ev_path)

    target, rel = pick_target(ev, repo)
    if not os.path.exists(target):
        raise SystemExit("target source missing in repo: " + rel)
    with open(target, "rb") as f:
        original = f.read()

    results = []

    def step(tag, label, expect):
        drift = check(repo, ev_path, os.path.join(work, "drift_%s.json" % tag))
        sm = summary(drift)
        results.append((tag, label, expect, sm, sm["verdict"] == expect))
        return sm

    try:
        step("A", "baseline", "fresh")

        text = original.decode("utf-8")

        # B 头部插两行：只该产生 moved，不该产生 changed
        with open(target, "wb") as f:
            f.write(("# probe-a\n# probe-b\n" + text).encode("utf-8"))
        step("B", "head-inserted-2-lines", "stale")
        with open(target, "wb") as f:
            f.write(original)

        # C 改一行内容：产生 changed
        lines = text.splitlines(keepends=True)
        idx = next((i for i, l in enumerate(lines)
                    if l.lstrip().startswith(("def ", "async def ", "class "))), None)
        if idx is None:
            idx = next((i for i, l in enumerate(lines) if l.strip()), 0)
        if lines:
            lines[idx] = lines[idx].rstrip("\r\n") + "  # probe-changed\n"
        with open(target, "wb") as f:
            f.write("".join(lines).encode("utf-8"))
        step("C", "line-changed", "stale")
        with open(target, "wb") as f:
            f.write(original)

        # D 文件消失：产生 missing
        hidden = target + ".probe-hidden"
        os.replace(target, hidden)
        try:
            step("D", "file-missing", "stale")
        finally:
            os.replace(hidden, target)
    finally:
        with open(target, "wb") as f:
            f.write(original)

    print("repo   :", repo)
    print("target :", rel)
    print("work   :", work)
    print("")
    print("%-3s %-24s %-7s %-7s %-11s %s" % ("#", "scenario", "expect", "actual", "nodes", "symbols / relationships"))
    for tag, label, expect, sm, ok in results:
        n, r, s = sm["nodes"], sm["rel"], sm["sym"]
        ns = "v%d c%d m%d" % (n.get("valid", 0), n.get("changed", 0), n.get("missing", 0))
        ss = "moved%d changed%d rel_missing%d" % (s["moved"], s["changed"], r.get("missing", 0))
        print("%-3s %-24s %-7s %-7s %-11s %s  %s" % (tag, label, expect, sm["verdict"], ns, ss, "PASS" if ok else "FAIL"))

    bad = [x for x in results if not x[4]]
    if bad:
        print("\nFAILED: %d scenario(s)" % len(bad))
        return 1
    print("\nALL PASS (%d scenarios), source restored" % len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
