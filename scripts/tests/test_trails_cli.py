# -*- coding: utf-8 -*-
"""trails CLI 薄壳的守卫：闸门退出码、签核强拒、摘要与 lint 的返回码。

薄壳只做参数解析与落点选择，语义全在纯函数里（`test_trails` 无关：那层由
`trails.py` 内置 27 条自测守）。这里守的是「命令行能不能被门禁和无脑脚本依赖」：
gate 必须 rc=0/3 二值，x 必须被拒，lint 有 issue 必须非零。
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import trails  # noqa: E402


@pytest.fixture()
def log(tmp_path: Path) -> Path:
    return tmp_path / "trails.log"


def test_gate_passes_without_log(log):
    assert trails.main(["gate", "--target", "svc-a", "--path", str(log)]) == 0


def test_trail_rejects_veto_without_signoff(log, capsys):
    assert trails.main(["trail", "x", "svc-a", "no-sign", "--path", str(log)]) == 1
    assert "signoff" in capsys.readouterr().out


def test_gate_blocks_after_veto(log):
    assert trails.main(["trail", "x", "svc-a", "dead signoff:kaige 2026-12-09", "--path", str(log),
                        "--date", "2026-12-09"]) == 0
    assert trails.main(["gate", "--target", "svc-a", "--path", str(log),
                        "--today", "2026-12-09"]) == 3


def test_gate_passes_for_unknown_target(log):
    assert trails.main(["trail", "+", "svc-b", "works", "--path", str(log),
                        "--date", "2026-12-09"]) == 0
    assert trails.main(["gate", "--target", "svc-c", "--path", str(log),
                        "--today", "2026-12-09"]) == 0


def test_smell_lists_pinned_target(log, capsys):
    trails.main(["trail", "x", "svc-a", "dead signoff:kaige 2026-12-09",
                 "--path", str(log), "--date", "2026-12-09"])
    assert trails.main(["smell", "--path", str(log), "--today", "2026-12-09"]) == 0
    out = capsys.readouterr().out
    assert "INHIBITED" in out and "svc-a" in out


def test_lint_flags_short_row(log, capsys):
    log.write_text("2026-12-09 | + | svc-a\n", encoding="utf-8")
    assert trails.main(["lint", "--path", str(log)]) == 1
    assert "fewer than 4" in capsys.readouterr().out


def test_lint_clean_file(log, capsys):
    trails.main(["trail", "+", "svc-a", "ok", "--path", str(log), "--date", "2026-12-09"])
    assert trails.main(["lint", "--path", str(log)]) == 0
    assert "0 issue" in capsys.readouterr().out


def test_bom_saved_log_still_counts(log):
    """PowerShell 5.1 的 `Set-Content -Encoding utf8` 必带 BOM；带 BOM 不能让首条静默失效。"""
    log.write_text("2026-12-09 | x | svc-a | dead signoff:kaige 2026-12-09\n",
                   encoding="utf-8-sig")
    assert trails.main(["gate", "--target", "svc-a", "--path", str(log),
                        "--today", "2026-12-09"]) == 3

def test_gate_reads_central_log_via_memory_paths(monkeypatch, tmp_path):
    """默认落点必须真的经 memory.paths 的 trails_log 读中央库，而不是只认仓内账本。

    这是第 4 层的接线验证：键写了但没人读，等于没加。
    """
    import importlib

    mem_dir = str(trails.REPO_ROOT / "engine" / "memory")
    if mem_dir not in sys.path:
        sys.path.insert(0, mem_dir)
    memory_paths = importlib.import_module("memory_paths")
    monkeypatch.setattr(memory_paths, "_CACHE", None)  # load() 有进程级缓存，先清掉
    monkeypatch.delenv("KAI_AGENT_DATA_ROOT", raising=False)

    central = tmp_path / "central" / "trails.log"
    central.parent.mkdir(parents=True)
    central.write_text("2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09\n",
                       encoding="utf-8")
    paths_file = tmp_path / "memory.paths"
    paths_file.write_text(f"trails_log={central}\n", encoding="utf-8")
    monkeypatch.setenv("KAI_MEMORY_PATHS", str(paths_file))

    repo = tmp_path / "repo"  # 仓内账本不存在，只有中央库那一份
    monkeypatch.setattr(trails, "REPO_ROOT", repo)
    assert trails.main(["gate", "--target", "svc-z", "--today", "2026-12-09"]) == 3


# ---------------------------------------------- P0-1：读不到 ≠ 没有否决

def _hold_exclusive(path: Path):
    """Windows 上 dwShareMode=0 独占打开，模拟「账本存在但读不出来」。"""
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.restype = wintypes.HANDLE
    handle = k32.CreateFileW(str(path), 0x80000000, 0, None, 3, 0, None)
    assert handle != wintypes.HANDLE(-1).value, ctypes.get_last_error()
    return lambda: k32.CloseHandle(handle)


def test_gate_rc1_when_ledger_is_a_directory(tmp_path, capsys):
    """账本被建成目录：不许报 "no trail" 放行，必须 rc=1 且点名路径。"""
    bad = tmp_path / "trails.log"
    bad.mkdir()
    assert trails.main(["gate", "--target", "svc-a", "--path", str(bad)]) == 1
    err = capsys.readouterr().err
    assert "目录" in err and str(bad) in err


@pytest.mark.skipif(sys.platform != "win32", reason="独占锁是 Windows 语义")
def test_gate_rc1_when_ledger_unreadable(tmp_path, capsys):
    log = tmp_path / "trails.log"
    log.write_text("2026-12-09 | x | svc-a | dead signoff:kaige 2026-12-09\n",
                   encoding="utf-8")
    release = _hold_exclusive(log)
    try:
        assert trails.main(["gate", "--target", "svc-a", "--path", str(log)]) == 1
        assert "不可读" in capsys.readouterr().err
    finally:
        release()
    # 锁解除后同一份账本必须照常读得到（确认失败原因确实是读不到）
    assert trails.main(["gate", "--target", "svc-a", "--path", str(log),
                        "--today", "2026-12-09"]) == 3


def test_gate_rc1_when_central_import_fails(monkeypatch, tmp_path, capsys):
    """中央库读端导入失败不许静默退化成只读仓内。"""
    monkeypatch.setitem(sys.modules, "memory_paths", None)  # 让 import 直接炸
    monkeypatch.setattr(trails, "REPO_ROOT", tmp_path / "repo")
    assert trails.main(["gate", "--target", "svc-a"]) == 1
    assert "memory_paths" in capsys.readouterr().err


def test_gate_rc1_when_central_trails_log_raises(monkeypatch, tmp_path, capsys):
    import importlib

    mem_dir = str(trails.REPO_ROOT / "engine" / "memory")
    if mem_dir not in sys.path:
        sys.path.insert(0, mem_dir)
    memory_paths = importlib.import_module("memory_paths")

    def boom():
        raise RuntimeError("中央库路径正本坏了")

    monkeypatch.setattr(memory_paths, "trails_log", boom)
    monkeypatch.setattr(trails, "REPO_ROOT", tmp_path / "repo")
    assert trails.main(["gate", "--target", "svc-a"]) == 1
    assert "中央库读端" in capsys.readouterr().err


def test_missing_ledger_still_passes(tmp_path):
    """未启用（文件不存在）不是错：仓里没账本时 gate 仍 rc=0，别把缺省搞成红灯。"""
    assert trails.main(["gate", "--target", "svc-a",
                        "--path", str(tmp_path / "nope.log")]) == 0


def test_lint_rc1_when_ledger_is_a_directory(tmp_path, capsys):
    bad = tmp_path / "trails.log"
    bad.mkdir()
    assert trails.main(["lint", "--path", str(bad)]) == 1
    assert str(bad) in capsys.readouterr().err
