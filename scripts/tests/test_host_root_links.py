#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""宿主根入口形态判据（host-root-links）的测例。

断的是「形态漂移拦住了没」：宿主根 ~/.claude/skills 只允许软链，实体项和断链都要报红。
判据读 KAI_DOCTOR_FAKE_HOME（与 openbot-projection 同一约定），所以本测例不碰真机。

建软链在 Windows 上要开发者模式或管理员权限，没权限就 skip——不能把「测试环境建不出软链」
记成判据的失败。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import doctorlib  # noqa: E402
from doctorlib.checks_skills import chk_host_root_links  # noqa: E402


def _home(tmp_path, monkeypatch):
    """把宿主目录指到临时 home 下，返回 ~/.claude/skills 路径。"""
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path))
    host = tmp_path / ".claude" / "skills"
    host.mkdir(parents=True)
    return host


def _link(target: Path, link: Path):
    """建软链；没权限就 skip 掉这一例。"""
    try:
        os.symlink(target, link, target_is_directory=True)
    except (OSError, NotImplementedError) as exc:  # pragma: no cover - 环境相关
        pytest.skip(f"本机建不出软链：{exc}")


# ── 装在哪儿：没有宿主就是 skip，不红 ──────────────────────────────────────
def test_no_host_dir_is_skip(tmp_path, monkeypatch):
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path))
    ok, msg = chk_host_root_links(str(REPO), None)
    assert ok == "skip"
    assert ".claude/skills" in msg


def test_empty_host_dir_is_skip(tmp_path, monkeypatch):
    _home(tmp_path, monkeypatch)
    ok, msg = chk_host_root_links(str(REPO), None)
    assert ok == "skip"
    assert "空目录" in msg


# ── 绿：全是软链 ────────────────────────────────────────────────────────────
def test_all_symlinks_is_ok(tmp_path, monkeypatch):
    host = _home(tmp_path, monkeypatch)
    src = tmp_path / "central"
    for name in ("alpha", "beta"):
        (src / name).mkdir(parents=True)
        _link(src / name, host / name)
    ok, msg = chk_host_root_links(str(REPO), None)
    assert ok == "ok"
    assert "软链 2" in msg
    assert "实体 0" in msg
    assert "断链 0" in msg


# ── 红：漂移回实体 ──────────────────────────────────────────────────────────
def test_solid_dir_means_drift(tmp_path, monkeypatch):
    host = _home(tmp_path, monkeypatch)
    (host / "copied-by-hand").mkdir()
    ok, msg = chk_host_root_links(str(REPO), None)
    assert ok == "fail"
    assert "实体 1 项" in msg
    assert "copied-by-hand" in msg
    assert "magpie-sync" in msg  # 报红要给修法


def test_solid_file_also_counts_as_drift(tmp_path, monkeypatch):
    host = _home(tmp_path, monkeypatch)
    (host / "stray.txt").write_text("x", encoding="utf-8")
    ok, msg = chk_host_root_links(str(REPO), None)
    assert ok == "fail"
    assert "stray.txt" in msg


def test_broken_link_means_drift(tmp_path, monkeypatch):
    host = _home(tmp_path, monkeypatch)
    _link(tmp_path / "gone", host / "dangling")
    ok, msg = chk_host_root_links(str(REPO), None)
    assert ok == "fail"
    assert "断链 1 项" in msg
    assert "dangling" in msg


def test_solid_and_broken_reported_together(tmp_path, monkeypatch):
    host = _home(tmp_path, monkeypatch)
    (host / "solid-one").mkdir()
    _link(tmp_path / "gone", host / "dangling")
    ok, msg = chk_host_root_links(str(REPO), None)
    assert ok == "fail"
    assert "实体 1 项" in msg and "断链 1 项" in msg


# ── 契约：判据登记在册、顺序不变 ───────────────────────────────────────────
def test_check_is_registered_before_ui_group():
    """host-root-links 属于宿主链路组，后面不许再挂 host-* 判据；UI 面与产物面可续在后面。"""
    ids = [cid for cid, _t, _f in doctorlib.CHECKS]
    i = ids.index("host-root-links")
    tail = ids[i + 1:]
    assert tail, "host-root-links 现在不再是末项，尾部应有后续判据"
    assert not any(cid.startswith("host-") for cid in tail), tail
    assert "ui-registry" in tail
    titles = {cid: title for cid, title, _f in doctorlib.CHECKS}
    assert "软链" in titles["host-root-links"]
