# -*- coding: utf-8 -*-
"""pre-apply-check.ps1 的退出码守卫（P1-2）。

守一件事：`$LASTEXITCODE` 不许被复用。它是进程级残留量，命令没跑起来时保留上一次
的值——直接读就会把上一次的 0 当成本次成功，于是一个跑不起来的闸门被读成「放行」。
这里用真实 powershell 跑一遍：PATH 里没有 python 时，第 4 项必须判失败，不许绿。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent
PS1 = SCRIPTS / "pre-apply-check.ps1"
TRAILS = SCRIPTS / "trails.py"

pytestmark = pytest.mark.skipif(os.name != "nt", reason="pre-apply-check.ps1 只跑在 Windows")


def _powershell() -> str:
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        pytest.skip("找不到 powershell")
    return exe


def _minimal_path(*extra: Path) -> str:
    """只留 system32 + 指定的 git/python 目录：用来把某个命令从 PATH 里摘掉。"""
    parts = [str(p) for p in extra if p]
    parts += [r"C:\Windows\System32", r"C:\Windows"]
    return ";".join(parts)


def _git_dir() -> str:
    git = shutil.which("git")
    if not git:
        pytest.skip("找不到 git，本用例要 git 在而 python 不在")
    return str(Path(git).parent)


def _mini_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    shutil.copy2(PS1, repo / "scripts" / "pre-apply-check.ps1")
    shutil.copy2(TRAILS, repo / "scripts" / "trails.py")
    (repo / "VERSION").write_text("0.56.0\n", encoding="utf-8")
    return repo


def test_missing_python_is_not_read_as_pass(tmp_path):
    """PATH 里没有 python：第 4 项必须报「跑不起来」并 rc=1，绝不能沿用旧码当放行。"""
    repo = _mini_repo(tmp_path)
    env = dict(os.environ)
    env["PATH"] = _minimal_path(Path(_git_dir()))
    proc = subprocess.run(
        [_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(repo / "scripts" / "pre-apply-check.ps1"),
         "-TrailTarget", "svc-a"],
        cwd=str(repo), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    assert proc.returncode == 1, out
    assert "跑不起来" in out, out
    assert "四项全过" not in out, out


def test_gate_rc1_still_blocks(tmp_path):
    """python 在（用当前解释器）、但账本读端缺失：第 4 项按 rc=1 判失败并 rc=1。"""
    repo = _mini_repo(tmp_path)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    launcher = bindir / "python.cmd"
    launcher.write_text(f'@"{sys.executable}" %*\r\n', encoding="utf-8")
    env = dict(os.environ)
    env["PATH"] = _minimal_path(bindir, Path(_git_dir()))
    proc = subprocess.run(
        [_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(repo / "scripts" / "pre-apply-check.ps1"),
         "-TrailTarget", "svc-a"],
        cwd=str(repo), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    assert proc.returncode == 1, out
    assert "账本读不出来" in out or "闸门异常退出" in out, out
    assert "四项全过" not in out, out
