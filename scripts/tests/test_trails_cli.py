# -*- coding: utf-8 -*-
"""trails CLI 薄壳的守卫：闸门退出码、签核强拒、摘要与 lint 的返回码。

薄壳只做参数解析与落点选择，语义全在纯函数里（`test_trails` 无关：那层由
`trails.py` 内置 27 条自测守）。这里守的是「命令行能不能被门禁和无脑脚本依赖」：
gate 必须 rc=0/3 二值，x 必须被拒，lint 有 issue 必须非零。
"""

from __future__ import annotations

import datetime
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


# ------------------------------------------------ P1：note 上限与 sys.path 去注入

def test_note_over_limit_is_truncated_with_warning(tmp_path, caplog):
    """note 加长度上限：超限截断并告警，不许写进一条顶破注入预算的长行。"""
    log = tmp_path / "trails.log"
    long_note = "很长的理由" * 40  # 200 字符
    with caplog.at_level("WARNING"):
        trails.append_line(log, "+", "svc-long", long_note, date_str="2026-12-09")
    line = [ln for ln in log.read_text(encoding="utf-8").splitlines()
            if ln and not ln.startswith("#")][-1]
    written = line.split("|", 3)[3].strip()
    assert len(written) <= trails.NOTE_MAX_CHARS
    assert written.endswith("…")
    assert any("超长已截断" in r.getMessage() for r in caplog.records), caplog.text
    # 截断后的行必须仍能被解析（不许截成半行）
    assert trails.parse_line(line) is not None


def test_note_truncation_keeps_semantic_tags(tmp_path, caplog):
    """截断先保 until:/req:/signoff: 标签：标签是程序读的，砍掉等于砍语义。"""
    log = tmp_path / "trails.log"
    long_note = "很长的理由" * 40 + " signoff:kaige req:quota-ok until:2026-12-30"
    with caplog.at_level("WARNING"):
        trails.append_line(log, "x", "svc-tags", long_note, date_str="2026-12-09")
    events = trails.load_events([log])
    assert len(events) == 1
    note = events[0]["note"]
    assert len(note) <= trails.NOTE_MAX_CHARS
    assert "signoff:kaige" in note
    assert "req:quota-ok" in note
    assert "until:2026-12-30" in note
    state = trails.evaluate(events, datetime.date(2026, 12, 9))
    assert trails.gate(state, "svc-tags", datetime.date(2026, 12, 9))[0] is False


def test_short_note_is_untouched(tmp_path):
    log = tmp_path / "trails.log"
    trails.append_line(log, "+", "svc-ok", "works fine", date_str="2026-12-09")
    assert "works fine" in log.read_text(encoding="utf-8")


def test_central_logs_loads_memory_paths_without_touching_sys_path(tmp_path, monkeypatch):
    """P1-4：按仓内约定的 importlib 加载，不再往 sys.path 里塞目录。

    用一个隔离的迷你仓验证：加载成功、拿到 trails_log()、且 sys.path 前后一致。
    """
    repo = tmp_path / "repo"
    mem_dir = repo / "engine" / "memory"
    mem_dir.mkdir(parents=True)
    (mem_dir / "memory_paths.py").write_text(
        "def trails_log():\n    return r'" + str(tmp_path / "central" / "trails.log") + "'\n",
        encoding="utf-8")
    monkeypatch.setattr(trails, "REPO_ROOT", repo)
    monkeypatch.delenv("KAI_AGENT_DATA_ROOT", raising=False)
    monkeypatch.delitem(sys.modules, "memory_paths", raising=False)
    before = list(sys.path)
    try:
        out = trails._central_logs()
    finally:
        monkeypatch.delitem(sys.modules, "memory_paths", raising=False)
    assert out == [tmp_path / "central" / "trails.log"]
    assert sys.path == before, "不许再改 sys.path"


def test_central_logs_raises_when_memory_paths_missing(tmp_path, monkeypatch):
    """读端源码不在＝读不出来，必须 TrailReadError，不许退化成「只有仓内账本」。"""
    repo = tmp_path / "repo"
    (repo / "engine" / "memory").mkdir(parents=True)
    monkeypatch.setattr(trails, "REPO_ROOT", repo)
    monkeypatch.delitem(sys.modules, "memory_paths", raising=False)
    try:
        trails._central_logs()
    except trails.TrailReadError as exc:
        assert "中央库读端不存在" in str(exc)
    else:
        raise AssertionError("缺读端时必须抛 TrailReadError")
    assert "memory_paths" not in sys.modules
