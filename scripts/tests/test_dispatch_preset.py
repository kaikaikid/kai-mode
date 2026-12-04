#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""派活侧 preset 读取面（scripts/dispatch_preset.py）的测例。

尺子要能抓两件事：不合契约的 preset 派不出去、过期的 preset 派不出去。
每条断言都配一条反向：把病灶种回 tmp 副本，判据必须红（真仓绝不被改）。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[2]
REPO = Path(os.environ.get("KAI_MODE_REPO", WORKTREE)).resolve()
SCRIPTS = WORKTREE / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import dispatch_preset as dp  # noqa: E402
import rolelib as rl  # noqa: E402


@pytest.fixture()
def fake_root(tmp_path):
    """假仓只拷判据要用的面：preset、锁、角色映射。"""
    shutil.copytree(REPO / "roles" / "presets", tmp_path / "roles" / "presets")
    (tmp_path / "manifests").mkdir()
    shutil.copy2(REPO / "manifests" / "plugins.lock.json",
                 tmp_path / "manifests" / "plugins.lock.json")
    (tmp_path / "adapters").mkdir()
    for name in ("role-person-ids.json", "role-hosts.json"):
        src = REPO / "adapters" / name
        if src.is_file():
            shutil.copy2(src, tmp_path / "adapters" / name)
    return tmp_path


def _preset(root: Path, name: str = "review-only") -> dict:
    return json.loads((root / "roles" / "presets" / f"{name}.json").read_text(encoding="utf-8"))


def _write(root: Path, data: dict, name: str) -> None:
    data["name"] = name  # 契约要求 name 与文件名一致，变异也得守住这条
    (root / "roles" / "presets" / f"{name}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ── 正向：真仓三份 preset 都派得出去，派活视图字段齐 ─────────────────────
@pytest.mark.parametrize("name", ["content-small", "deep-build", "review-only"])
def test_real_presets_are_dispatchable(name):
    view = dp.dispatch_view(dp.load_preset(REPO, name))
    assert view["holder"] and view["expires_at"]
    assert view["posture"] in rl.PRESET_POSTURES
    assert set(view["permissions"]) <= set(rl.PRESET_PERMISSIONS)
    assert view["days_left"] is not None and view["days_left"] >= 0


# ── 反向一：过期就拒（无期限派活不再合法） ──────────────────────────────
def test_expired_preset_is_rejected(fake_root):
    data = _preset(fake_root)
    data["expires_at"] = "2026-01-01"
    _write(fake_root, data, "stale")
    with pytest.raises(rl.RoleError) as exc:
        dp.load_preset(fake_root, "stale")
    assert "已过期" in str(exc.value)


# ── 反向二：装备没登记就拒（D5 装备准入靠锁） ────────────────────────────
def test_unregistered_equipment_is_rejected(fake_root):
    data = _preset(fake_root)
    data["equipment"]["skills"] = ["final-review", "ghost-skill"]
    _write(fake_root, data, "ghosty")
    with pytest.raises(rl.RoleError) as exc:
        dp.load_preset(fake_root, "ghosty")
    assert "未在锁里登记" in str(exc.value)


# ── 反向三：缺派活字段就拒，不降级 ──────────────────────────────────────
def test_missing_holder_is_rejected(fake_root):
    data = _preset(fake_root)
    data.pop("holder")
    _write(fake_root, data, "no-holder")
    with pytest.raises(rl.RoleError) as exc:
        dp.load_preset(fake_root, "no-holder")
    # 缺字段由 validate_preset 先拦；dispatch_preset 那道检查是防它被绕过
    assert "holder" in str(exc.value)


# ── CLI：未知 preset 退 2，--json 输出可解析 ───────────────────────────
def test_cli_unknown_preset_exits_2():
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "dispatch_preset.py"), "--root", str(REPO),
         "--name", "no-such-preset"],
        capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 2
    assert "缺件" in (proc.stderr or "")


def test_cli_json_shape():
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "dispatch_preset.py"), "--root", str(REPO),
         "--name", "review-only", "--json"],
        capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    view = json.loads(proc.stdout)
    for key in ("holder", "posture", "permissions", "target", "equipment", "expires_at", "days_left"):
        assert key in view
