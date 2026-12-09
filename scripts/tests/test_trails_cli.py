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
