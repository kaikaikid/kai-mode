#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""散文棘轮判据（keep-fit-ratchet）的测例。

断的是「棘轮卡住了没」：安装面出现基线外的重复指纹就该红；基线里已冻结的不该红；
基线过期（指纹消失／判据脚本变了）不该红，但要在读数里留一句提示。

临时仓里拷贝真实 keep_fit_audit.py，判据与被判对象同一份实现——不复制指纹函数。
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import doctorlib  # noqa: E402
from doctorlib.checks_skills import _keep_fit_module, chk_keep_fit_ratchet  # noqa: E402

# keep-fit 插件 2026-12-11 退役，判据脚本归档进 .retired；测例继续拷归档里的真实实现。
_PLUGIN_ROOT = REPO / "keepfit"
if not _PLUGIN_ROOT.is_dir():
    _PLUGIN_ROOT = (REPO / "core" / "skills" / ".retired"
                    / "keepfit-20261211-插件退役")
AUDIT = _PLUGIN_ROOT / "skills" / "keep-fit" / "scripts" / "keep_fit_audit.py"
DUP_LINE = "- 必须先跑门禁再提交。"
STALE_FP = "ffffffffffffffff"


def _kit(tmp_path) -> Path:
    """造一个最小安装面：keepfit 插件（真实脚本）+ 两个技能里同一句强制词。"""
    repo = tmp_path / "repo"
    dst = repo / "keepfit" / "skills" / "keep-fit" / "scripts"
    dst.mkdir(parents=True)
    shutil.copy2(AUDIT, dst / "keep_fit_audit.py")
    for name in ("one", "two"):
        sk = repo / "alpha" / "skills" / name
        sk.mkdir(parents=True)
        (sk / "SKILL.md").write_text(f"# {name}\n\n{DUP_LINE}\n", encoding="utf-8")
    return repo


def _fp(repo: Path, text: str) -> str:
    mod, _root = _keep_fit_module(str(repo))
    return mod._fingerprint(text)


def _baseline(repo: Path, allow=None, schema="kai-mode-keep-fit-baseline/1", tool_fp=""):
    body = {"schema": schema, "allow": {} if allow is None else allow}
    if tool_fp:
        body["tool_fingerprint"] = tool_fp
    man = repo / "manifests"
    man.mkdir(exist_ok=True)
    (man / "keep-fit-baseline.json").write_text(
        json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")


def _entry(n: int) -> dict:
    return {"path": "alpha/skills/one/SKILL.md", "line": 3, "occurrences": n, "files": n}


# ── 装在哪儿：没有插件就是 skip，不红 ──────────────────────────────────────
def test_no_plugin_is_skip(tmp_path):
    ok, msg = chk_keep_fit_ratchet(str(tmp_path), None)
    assert ok == "skip"
    assert "keepfit" in msg


# ── 红：基线缺件／坏件 ─────────────────────────────────────────────────────
def test_missing_baseline_is_fail(tmp_path):
    repo = _kit(tmp_path)
    ok, msg = chk_keep_fit_ratchet(str(repo), None)
    assert ok == "fail"
    assert "keep-fit-baseline.json" in msg and "缺件" in msg


def test_unknown_schema_is_fail(tmp_path):
    repo = _kit(tmp_path)
    _baseline(repo, {STALE_FP: _entry(2)}, schema="something-else/1")
    ok, msg = chk_keep_fit_ratchet(str(repo), None)
    assert ok == "fail"
    assert "schema" in msg


def test_empty_allow_is_fail(tmp_path):
    repo = _kit(tmp_path)
    _baseline(repo, {})
    ok, msg = chk_keep_fit_ratchet(str(repo), None)
    assert ok == "fail"
    assert "allow" in msg


# ── 绿：重复指纹都在基线里 ─────────────────────────────────────────────────
def test_frozen_duplicate_is_ok(tmp_path):
    repo = _kit(tmp_path)
    _baseline(repo, {_fp(repo, DUP_LINE): _entry(2)})
    ok, msg = chk_keep_fit_ratchet(str(repo), None)
    assert ok == "ok", msg
    assert "基线外 0" in msg


# ── 红：基线外冒出新重复 ───────────────────────────────────────────────────
def test_new_duplicate_is_fail(tmp_path):
    repo = _kit(tmp_path)
    _baseline(repo, {STALE_FP: _entry(2)})
    ok, msg = chk_keep_fit_ratchet(str(repo), None)
    assert ok == "fail"
    assert "基线外新增重复指纹" in msg
    assert "alpha/skills/one/SKILL.md" in msg   # 报红要给得出位置
    assert "×2" in msg
    assert "重新冻结基线" in msg                # 报红要给修法


# ── 绿但留提示：基线过期 ───────────────────────────────────────────────────
def test_shrunk_baseline_is_ok_with_hint(tmp_path):
    repo = _kit(tmp_path)
    _baseline(repo, {_fp(repo, DUP_LINE): _entry(2), STALE_FP: _entry(2)})
    ok, msg = chk_keep_fit_ratchet(str(repo), None)
    assert ok == "ok", msg
    assert "基线可收缩 1 条" in msg


def test_tool_fingerprint_drift_is_ok_with_hint(tmp_path):
    repo = _kit(tmp_path)
    _baseline(repo, {_fp(repo, DUP_LINE): _entry(2)}, tool_fp="stale-fingerprint")
    ok, msg = chk_keep_fit_ratchet(str(repo), None)
    assert ok == "ok", msg
    assert "重新冻结" in msg


# ── 契约：登记在 adr-index 与 host-root-links 之间 ─────────────────────────
def test_registered_between_adr_and_host_root(monkeypatch):
    ids = [cid for cid, _t, _f in doctorlib.CHECKS]
    assert "keep-fit-ratchet" in ids
    i = ids.index("keep-fit-ratchet")
    assert ids[i - 1] == "adr-index"
    # 仍须落在 host-root-links 之前（结构页判据在两者之间，属既有排布）
    assert i < ids.index("host-root-links")
    titles = {cid: title for cid, title, _f in doctorlib.CHECKS}
    assert "棘轮" in titles["keep-fit-ratchet"]
