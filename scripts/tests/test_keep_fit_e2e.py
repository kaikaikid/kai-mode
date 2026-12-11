#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""keep-fit 端到端测例：在临时仓上真跑 baseline／apply／check／report，并与门禁联动。

断的是「这条链跑通了没」：冻结基线 → 真写指针 → 账本落行 → 棘轮不误伤 → 白名单挡住
→ 账本坏了就中止。每个用例都 copytree 一份 keepfit 插件到 tmp_path，KAI_AGENT_DATA_ROOT
也指到 tmp_path 下的 data，账本与台账都不落到真实数据根，更不写真仓正文。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from doctorlib.checks_skills import _keep_fit_module, chk_keep_fit_ratchet  # noqa: E402

# keep-fit 插件 2026-12-11 退役，插件整体归档进 .retired；测例继续拷归档里的真实判据实现。
PLUGIN_ROOT = REPO / "keepfit"
if not PLUGIN_ROOT.is_dir():
    PLUGIN_ROOT = (REPO / "core" / "skills" / ".retired"
                   / "keepfit-20261211-插件退役")

AUDIT_REL = "keepfit/skills/keep-fit/scripts/keep_fit_audit.py"
A2_LINE = "- 先看证据链再收口 → 归档时对齐正本"
C2_LINE = "- 当前口径版本 1.7.0 已冻结"
B_LINE = "- 提交前必须跑 python scripts/doctor.py"
W4_LINE = "- 权限边界先看正本 → 归档时对齐正本"
FRONT_LINE = "approved_by: human:kaikaikid"


def _kit(tmp_path) -> Path:
    """临时仓：真实 keepfit 插件原样拷过去，判据与被判对象同一份实现。"""
    repo = tmp_path / "repo"
    shutil.copytree(PLUGIN_ROOT, repo / "keepfit")
    return repo


def _skill(repo: Path, plugin: str, slug: str, body: str) -> str:
    path = repo / plugin / "skills" / slug / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path.relative_to(repo).as_posix()


def _run(repo: Path, *args, data=None, cwd=None):
    env = os.environ.copy()
    env.pop("KAI_AGENT_DATA_ROOT", None)
    if data is not None:
        env["KAI_AGENT_DATA_ROOT"] = str(data)
    cmd = [sys.executable, str(repo / AUDIT_REL), *args, "--root", str(repo), "--json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env,
                          cwd=str(cwd or repo), timeout=180)
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stderr


def _fp(repo: Path, text: str) -> str:
    mod, _root = _keep_fit_module(str(repo))
    return mod._fingerprint(text)


def _dup_kit(tmp_path):
    """两处同指纹的散文：A2 → 判重后升 A1，且落在两个文件里。"""
    repo = _kit(tmp_path)
    rel_a = _skill(repo, "alpha", "one", "# one\n\n%s\n" % A2_LINE)
    rel_b = _skill(repo, "beta", "two", "# two\n\n%s\n" % A2_LINE)
    return repo, rel_a, rel_b


def _ledger(data: Path) -> Path:
    return data / "kai-mode" / "keep-fit.log"


def _rows(data: Path) -> list:
    path = _ledger(data)
    if not path.exists():
        return []
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_scope_paths_is_install_surface(tmp_path):
    """inventory 的文件集合必须等于安装面口径（与 payload-budget 第 3、4 层同一集合）。"""
    repo, _a, _b = _dup_kit(tmp_path)
    rc, payload, _err = _run(repo, "inventory", data=tmp_path / "data")
    assert rc == 0
    mod, root = _keep_fit_module(str(repo))
    scope = mod._scope_paths(root, "install")
    listed = {item["path"] for item in payload["files"]}
    assert listed == set(scope)
    assert payload["files"] and payload["schema"] == "kai-mode-keep-fit-inventory/1"


def test_baseline_freeze_then_ratchet_ok(tmp_path):
    """冻结基线后棘轮判 ok，且允许集与实扫重复指纹一一对上。"""
    repo, _a, _b = _dup_kit(tmp_path)
    data = tmp_path / "data"
    rc, payload, _err = _run(repo, "baseline", "--write", data=data)
    assert rc == 0 and payload["written"] is True
    man = json.loads((repo / "manifests" / "keep-fit-baseline.json").read_text(encoding="utf-8"))
    assert man["schema"] == "kai-mode-keep-fit-baseline/1"
    assert _fp(repo, A2_LINE) in man["allow"]
    assert man["totals"]["dup_fingerprints"] >= 1
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "ok", msg
    assert "重复指纹" in msg


def test_ratchet_fails_when_frozen_duplicate_grows(tmp_path):
    """已冻结的重复又抄一处：处数上涨就是扩散，必须红。"""
    repo, _a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    _skill(repo, "gamma", "three", "# three\n\n%s\n" % A2_LINE)
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "扩散" in msg and "基线 2 处 → 现 3 处" in msg


def test_ratchet_reports_grown_and_fresh_together(tmp_path):
    """扩散与新增同时发生：一次要把两类都报出来，不许只报一种、逼人跑第二轮。"""
    repo, _a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    fresh_line = "- 收口前先对齐台账再入库 → 归档时对齐正本"
    _skill(repo, "gamma", "three", "# three\n\n%s\n" % A2_LINE)      # 已冻结的又抄一处
    _skill(repo, "delta", "four", "# four\n\n%s\n" % fresh_line)     # 凭空新重复 ×2
    _skill(repo, "epsilon", "five", "# five\n\n%s\n" % fresh_line)
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "扩散" in msg and "基线 2 处 → 现 3 处" in msg   # 分支一：处数上涨
    assert "基线外新增重复指纹" in msg and "\u00d72" in msg  # 分支二：全新指纹
    assert "alpha/skills/one/SKILL.md:3" in msg             # 报红要给得出位置


def test_ratchet_accepts_occurrences_field(tmp_path):
    """老底账只写 occurrences 不写 count：处数上限照样生效，兼容分支不能是死代码。"""
    repo, _a, _b = _dup_kit(tmp_path)
    data = tmp_path / "data"
    _run(repo, "baseline", "--write", data=data)
    man_path = repo / "manifests" / "keep-fit-baseline.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    for entry in man["allow"].values():          # 改写成老字段名，等价基线
        entry["occurrences"] = entry.pop("count")
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "ok", msg
    _skill(repo, "gamma", "three", "# three\n\n%s\n" % A2_LINE)
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "扩散" in msg and "基线 2 处 → 现 3 处" in msg


def test_ratchet_str_and_float_count_limits_are_enforced(tmp_path):
    """`"2"` 与 `2.0` 不是「只放行」，而是真的当上限 2 用：再加一处必须报 2→3。"""
    for written in ("2", 2.0):
        base = tmp_path / ("s" + str(written).replace(".", "_"))
        repo, _a, _b = _dup_kit(base)
        _run(repo, "baseline", "--write", data=base / "data")
        man_path = repo / "manifests" / "keep-fit-baseline.json"
        man = json.loads(man_path.read_text(encoding="utf-8"))
        for entry in man["allow"].values():
            assert entry["count"] == 2, entry
            entry["count"] = written
        man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        status, msg = chk_keep_fit_ratchet(str(repo), None)
        assert status == "ok", f"{written!r} 应作上限 2 放行：{msg}"
        _skill(repo, "gamma", "three", "# three\n\n%s\n" % A2_LINE)
        status, msg = chk_keep_fit_ratchet(str(repo), None)
        assert status == "fail", f"{written!r} 上限未生效：{msg}"
        assert "基线 2 处 → 现 3 处" in msg, msg


def test_ratchet_fails_on_undecidable_allow_entry(tmp_path):
    """坏基线条目（缺处数／null／0）不许被容错当「不限制」放行，必须判红。"""
    repo, _a, _b = _dup_kit(tmp_path)
    data = tmp_path / "data"
    _run(repo, "baseline", "--write", data=data)
    man_path = repo / "manifests" / "keep-fit-baseline.json"
    good = json.loads(man_path.read_text(encoding="utf-8"))

    for broken in ({"path": "alpha/skills/one/SKILL.md", "line": 3},          # 双缺
                   {"count": None, "occurrences": None},                       # 全 null
                   {"count": 0},                                               # 0 处 = 无上限
                   {"count": True},                                            # 布尔冒充整数
                   {"count": 2.5},                                             # 小数不许截成 2
                   {"count": "2.5"},                                           # 字符串小数同样不认
                   {"count": "9" * 5000},                                      # 超长数字串：int() 只抛错，按坏条目红
                   {"count": "2"}):                                            # 纯整数字符串按约定可认
        expect = "ok" if broken == {"count": "2"} else "fail"
        man = json.loads(json.dumps(good))
        for entry in man["allow"].values():
            entry.clear()
            entry.update(broken)
        man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        status, msg = chk_keep_fit_ratchet(str(repo), None)
        if expect == "ok":
            assert status == "ok", f"{broken} 应放行，实得 {status}: {msg}"
            continue
        assert status == "fail", f"{broken} 应判红，实得 {status}: {msg}"
        assert "没有可用的处数上限" in msg


def test_ratchet_fails_when_duplicate_grows_inside_one_file(tmp_path):
    """同文件内再抄一处也算扩散：处数按命中行累计，不是按涉及文件数。"""
    repo, rel_a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    _skill(repo, "alpha", "one", "# one\n\n%s\n\n%s\n" % (A2_LINE, A2_LINE))  # 同一文件 2 处
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "扩散" in msg and "基线 2 处 → 现 3 处" in msg
    assert "%s:3" % rel_a in msg          # 点名的首现位置在同一文件里


def test_ratchet_reports_all_three_kinds_together(tmp_path):
    """处数上涨／基线外新增／坏 allow 条目三类并存：一条 msg 里三段都要在。"""
    repo, _a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    man_path = repo / "manifests" / "keep-fit-baseline.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    man["allow"]["0" * 32] = {"count": None}        # 坏条目：另塞一条取不到上限的指纹
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")

    fresh_line = "- 复盘先落台账再动正文 → 归档时对齐正本"
    _skill(repo, "gamma", "three", "# three\n\n%s\n" % A2_LINE)       # 分支一：已冻结的又抄一处
    _skill(repo, "delta", "four", "# four\n\n%s\n" % fresh_line)      # 分支二：凭空新重复 ×2
    _skill(repo, "epsilon", "five", "# five\n\n%s\n" % fresh_line)
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "没有可用的处数上限" in msg, msg     # 分支三：坏条目
    assert "基线 2 处 → 现 3 处" in msg, msg    # 分支一
    assert "基线外新增重复指纹" in msg, msg     # 分支二


def test_ratchet_checks_broken_entry_even_when_not_duplicated(tmp_path):
    """坏条目即使已掉到 1 处（不在重复名单里）也要红：全量校验 allow，不是只查还在重复的。"""
    repo, rel_a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    (repo / rel_a).unlink()                     # alpha 删掉 → A2 只剩 1 处，落不进 dup
    man_path = repo / "manifests" / "keep-fit-baseline.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    for entry in man["allow"].values():
        entry.clear()
        entry.update({"count": None})           # 掉出重复名单的坏条目
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "没有可用的处数上限" in msg, msg


def test_ratchet_treats_unicode_digit_limit_as_broken(tmp_path):
    """`"²".isdigit()` 为真但 `int("²")` 抛 ValueError：坏条目须判红，不许把检查器打成异常。"""
    repo, _a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    man_path = repo / "manifests" / "keep-fit-baseline.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    first = next(iter(man["allow"]))
    man["allow"][first]["count"] = "\u00b2"     # 上标 2：非 ASCII，取不到合法上限
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "没有可用的处数上限" in msg, msg


def test_ratchet_fails_on_brand_new_duplicate(tmp_path):
    """基线外凭空长出的新重复指纹：不在基线也不在允许集，属新增，必须红。"""
    repo, _a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    fresh_line = "- 收口前必须先跑门禁再提交 → 归档时对齐正本"
    _skill(repo, "gamma", "three", "# three\n\n%s\n" % fresh_line)
    _skill(repo, "delta", "four", "# four\n\n%s\n" % fresh_line)
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail", msg
    assert "基线外新增重复指纹" in msg and "\u00d72" in msg


def test_ratchet_fails_on_broken_baseline(tmp_path):
    """缺件／schema 不对／允许集为空：三种坏基线都该红，不许静默跳过。"""
    repo, _a, _b = _dup_kit(tmp_path)
    manifest = repo / "manifests" / "keep-fit-baseline.json"

    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "fail" and "缺件" in msg

    manifest.parent.mkdir(exist_ok=True)
    for body, needle in (
        ({"schema": "kai-mode-keep-fit-baseline/2", "allow": {"x": 1}}, "schema 不认识"),
        ({"schema": "kai-mode-keep-fit-baseline/1", "allow": {}}, "allow 不是非空对象"),
    ):
        manifest.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
        status, msg = chk_keep_fit_ratchet(str(repo), None)
        assert status == "fail" and needle in msg


def test_ratchet_notes_drift_but_stays_ok(tmp_path):
    """判据脚本变了只提示基线过期，不判红——棘轮管内容，不管脚本换代。"""
    repo, _a, _b = _dup_kit(tmp_path)
    _run(repo, "baseline", "--write", data=tmp_path / "data")
    manifest = repo / "manifests" / "keep-fit-baseline.json"
    body = json.loads(manifest.read_text(encoding="utf-8"))
    body["tool_fingerprint"] = "ffffffffffffffffffffffffffffffff"
    manifest.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "ok", msg
    assert "判据脚本已变" in msg


def test_apply_gates(tmp_path):
    """四道闸门：缺签字、target 形态、A1 缺指针、B 箱不收。"""
    repo, rel_a, _b = _dup_kit(tmp_path)
    data = tmp_path / "data"
    target = "%s:3" % rel_a

    rc, payload, _err = _run(repo, "apply", "--target", target, data=data)
    assert rc == 4 and payload["written"] is False
    assert "缺 --signoff" in payload["error"]

    rc, payload, _err = _run(repo, "apply", "--target", "no-line-no", "--signoff", "human:t", data=data)
    assert rc == 2 and "target 形态不对" in payload["error"]

    rc, payload, _err = _run(repo, "apply", "--target", target, "--signoff", "human:t", data=data)
    assert rc == 2 and "显式 --ptr" in payload["error"]

    rel_b = _skill(repo, "delta", "four", "# four\n\n%s\n" % B_LINE)
    rc, payload, _err = _run(repo, "apply", "--target", "%s:3" % rel_b,
                             "--signoff", "human:t", "--ptr", "docs/x.md:1", data=data)
    assert rc == 2 and "B 箱" in payload["error"]
    assert _rows(data) == []


def test_apply_writes_pointer_then_ledger_then_idempotent(tmp_path):
    """A1 收口：dry-run 不动；--write 先账本后正文；同 target 再跑即退出候选。"""
    repo, rel_a, rel_b = _dup_kit(tmp_path)
    data = tmp_path / "data"
    target = "%s:3" % rel_a
    before = (repo / rel_a).read_text(encoding="utf-8")
    _run(repo, "baseline", "--write", data=data)

    rc, payload, _err = _run(repo, "apply", "--target", target, "--signoff", "human:test",
                             "--ptr", "docs/method-pointers.md:12", data=data)
    assert rc == 0 and payload["written"] is False and payload.get("ledger_ready")
    assert (repo / rel_a).read_text(encoding="utf-8") == before
    assert _rows(data) == []

    rc, payload, _err = _run(repo, "apply", "--target", target, "--signoff", "human:test",
                             "--ptr", "docs/method-pointers.md:12", "--write", data=data)
    assert rc == 0 and payload["written"] is True and payload["box"] == "A1"
    assert (repo / rel_a).read_text(encoding="utf-8").splitlines()[2] == (
        "> 规则正本：docs/method-pointers.md:12")
    rows = _rows(data)
    assert len(rows) == 1 and rows[0].split("|")[1].strip() == ">"
    assert "signoff:human:test" in rows[0] and "ptr:docs/method-pointers.md:12" in rows[0]

    rc, payload, _err = _run(repo, "apply", "--target", target, "--signoff", "human:test",
                             "--ptr", "docs/method-pointers.md:12", "--write", data=data)
    assert rc == 2 and "不在三箱候选里" in payload["error"]
    assert len(_rows(data)) == 1

    status, msg = chk_keep_fit_ratchet(str(repo), None)
    assert status == "ok", msg
    assert (repo / rel_b).read_text(encoding="utf-8").count(A2_LINE) == 1


def test_apply_c2_uses_default_pointer(tmp_path):
    """C 箱指针由 C_POINTERS 兜底，不需要人给 --ptr。"""
    repo = _kit(tmp_path)
    rel = _skill(repo, "alpha", "one", "# one\n\n%s\n" % C2_LINE)
    data = tmp_path / "data"
    _run(repo, "baseline", "--write", data=data)
    rc, payload, _err = _run(repo, "apply", "--target", "%s:3" % rel,
                             "--signoff", "human:test", "--write", data=data)
    assert rc == 0 and payload["box"] == "C2" and payload["ptr"] == "VERSION"
    assert (repo / rel).read_text(encoding="utf-8").splitlines()[2] == "> 规则正本：VERSION"


def test_apply_whitelist_blocks_frontmatter_and_credentials(tmp_path):
    """W6 位置类与 W4 内容类：拒绝写盘、正文一字不动、账本记 ! 行。"""
    repo = _kit(tmp_path)
    front_a = _skill(repo, "alpha", "one",
                     "---\nname: one\n%s\n---\n\n# one\n" % A2_LINE)
    _skill(repo, "beta", "two", "---\nname: two\n%s\n---\n\n# two\n" % A2_LINE)
    data = tmp_path / "data"
    before = (repo / front_a).read_text(encoding="utf-8")

    rc, payload, _err = _run(repo, "apply", "--target", "%s:3" % front_a,
                             "--signoff", "human:test", "--ptr", "docs/x.md:1", "--write", data=data)
    assert rc == 4 and payload["blocked_by"] == "W6" and payload["written"] is False
    assert (repo / front_a).read_text(encoding="utf-8") == before
    assert _rows(data)[-1].split("|")[1].strip() == "!"

    rel_w4 = _skill(repo, "gamma", "three", "# three\n\n%s\n" % W4_LINE)
    rc, payload, _err = _run(repo, "apply", "--target", "%s:3" % rel_w4,
                             "--signoff", "human:test", "--ptr", "docs/x.md:1", "--write", data=data)
    assert rc == 4 and payload["blocked_by"] == "W4"
    assert W4_LINE in (repo / rel_w4).read_text(encoding="utf-8")


def test_apply_aborts_without_ledger_root(tmp_path):
    """账本根没设：rc=3 且正文不动 —— 绝不朝「假装写成功」的方向失败。"""
    repo, rel_a, _b = _dup_kit(tmp_path)
    before = (repo / rel_a).read_text(encoding="utf-8")
    rc, payload, _err = _run(repo, "apply", "--target", "%s:3" % rel_a,
                             "--signoff", "human:test", "--ptr", "docs/x.md:1", "--write", data=None)
    assert rc == 3 and "KAI_AGENT_DATA_ROOT" in payload["error"]
    assert (repo / rel_a).read_text(encoding="utf-8") == before


def test_ledger_rotates_at_line_cap(tmp_path):
    """账本满 2000 行：先轮转成按月的归档文件，新行落在新账本里。"""
    repo, rel_a, _b = _dup_kit(tmp_path)
    data = tmp_path / "data"
    path = _ledger(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(
        "2026-12-01 | ~ | alpha/skills/one/SKILL.md:%d | box:A2\n" % n for n in range(1, 2001)),
        encoding="utf-8")

    rc, payload, _err = _run(repo, "apply", "--target", "%s:3" % rel_a, "--signoff", "human:test",
                             "--ptr", "docs/x.md:1", "--write", data=data)
    assert rc == 0 and payload["written"] is True
    archived = sorted(p.name for p in path.parent.glob("keep-fit-*.log"))
    assert archived, "满行应轮转出归档账本"
    assert len(_rows(data)) == 1
    assert _rows(data)[0].split("|")[1].strip() == ">"


def test_check_strict_and_report_write(tmp_path):
    """B 箱归族／未兜住两态都对；report --write 落报告并读得出账本摘要。"""
    repo, rel_a, _b = _dup_kit(tmp_path)
    # 纯口号行：有强制词、无任何可测对象 —— 只能靠 rulebook 的 oath-line 人工评审兜
    oath_line = "- 表述必须克制，不许堆形容。"
    rel_b = _skill(repo, "delta", "four", "# four\n\n%s\n" % oath_line)
    data = tmp_path / "data"
    _run(repo, "baseline", "--write", data=data)

    # rulebook 登记了 oath-line：只含强制词的 B 行算兜住，但必须进 oath 单列，strict 不判红
    rc, payload, _err = _run(repo, "check", "--strict", data=data)
    assert rc == 0 and payload["b_total"] >= 1
    assert any(item["target"] == "%s:3" % rel_b for item in payload["oath"]), payload["oath"]
    assert payload["uncovered"] == []

    # 抹掉 oath-line 登记：同一行必须掉回未兜住，strict 判红 —— 兜住靠 rulebook，不靠代码惯着
    rb = repo / "keepfit/skills/keep-fit/references/rulebook.md"
    kept = [line for line in rb.read_text(encoding="utf-8").splitlines() if "oath-line" not in line]
    rb.write_text("\n".join(kept) + "\n", encoding="utf-8")
    rc, payload, _err = _run(repo, "check", "--strict", data=data)
    assert rc == 1 and payload["b_total"] >= 1 and payload["uncovered"]
    assert any(item["target"] == "%s:3" % rel_b for item in payload["uncovered"])

    _run(repo, "apply", "--target", "%s:3" % rel_a, "--signoff", "human:test",
         "--ptr", "docs/x.md:1", "--write", data=data)
    rc, payload, _err = _run(repo, "report", "--write", data=data)
    assert rc == 0 and payload["boxes"]["A"] >= 1 and payload["ledger"]["readable"] is True
    assert payload["ledger"]["counts"].get(">") == 1
    out = Path(payload["path"])
    assert out.is_file() and out.parent.name == "keep-fit"
    body = out.read_text(encoding="utf-8")
    for section in ("## 一、实审与跳过", "## 二、底账", "## 三、三箱",
                    "## 四、未兜住的 B 箱", "## 四之二、oath-line 人工评审待复评",
                    "## 五、收口行数"):
        assert section in body
    assert "已收口（`>`）1 行" in body
