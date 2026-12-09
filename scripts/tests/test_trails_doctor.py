# -*- coding: utf-8 -*-
"""trails 结构门的守卫：未启用即绿、坏行必红、超软帽只提示。

判据正本在 `scripts/trails.py`（`lint()`），本文件的用例守的是 doctor 侧集成：
落点选取、错误归集标签、以及「还没开始记」不被误判成「记坏了」。
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from doctorlib.checks_trails import chk_trails  # noqa: E402


def _root(tmp_path: Path, with_parser: bool = True) -> Path:
    """造一个最小仓根：只放结构门需要的 scripts/trails.py。"""
    root = tmp_path / "repo"
    (root / "scripts").mkdir(parents=True)
    if with_parser:
        shutil.copyfile(REPO / "scripts" / "trails.py", root / "scripts" / "trails.py")
    return root


def _write_log(root: Path, lines: list[str]) -> Path:
    log = root / "state" / "trails" / "trails.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return log


@pytest.fixture(autouse=True)
def _no_central_root(monkeypatch):
    """中央库落点只由环境变量开闸，测试里必须关掉，否则会去校验本机真文件。"""
    monkeypatch.delenv("KAI_AGENT_DATA_ROOT", raising=False)


def test_missing_parser_without_log_is_skip(tmp_path):
    """本仓没 trails 机制：跳过，不能判红——判红会把弱模型仓与非 kai-mode 仓一律打红。"""
    status, detail = chk_trails(str(_root(tmp_path, with_parser=False)), {})
    assert status == "skip"
    assert "无 trails 机制" in detail


def test_log_without_parser_is_fail(tmp_path):
    """有账本却丢了解析器：真红，账本没人能校验。"""
    root = _root(tmp_path, with_parser=False)
    log = root / "state" / "trails" / "trails.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("2026-12-09 | + | svc-ok | works\n", encoding="utf-8")
    status, detail = chk_trails(str(root), {})
    assert status == "fail"
    assert "scripts/trails.py" in detail


def test_no_log_is_ok(tmp_path):
    status, detail = chk_trails(str(_root(tmp_path)), {})
    assert status == "ok"
    assert "未启用" in detail


def test_good_log_is_ok(tmp_path):
    root = _root(tmp_path)
    _write_log(root, [
        "2026-12-09 | ~ | svc-quota | rate limited until:2026-12-20 req:quota_reset",
        "2026-12-09 | x | vendor-x | unsigned route rejected signoff:kaige 2026-12-09",
        "2026-12-09 | + | svc-ok | works",
    ])
    status, detail = chk_trails(str(root), {})
    assert status == "ok"
    assert "state/trails/trails.log" in detail


def test_short_row_is_fail(tmp_path):
    root = _root(tmp_path)
    _write_log(root, ["2026-12-09 | + | svc-ok"])
    status, detail = chk_trails(str(root), {})
    assert status == "fail"
    assert "fewer than 4" in detail


def test_veto_without_signoff_is_fail(tmp_path):
    root = _root(tmp_path)
    _write_log(root, ["2026-12-09 | x | svc-ok | no human sign"])
    status, detail = chk_trails(str(root), {})
    assert status == "fail"
    assert "unsigned veto" in detail


def test_blank_line_is_fail(tmp_path):
    root = _root(tmp_path)
    log = _write_log(root, ["2026-12-09 | + | svc-ok | works"])
    with open(log, "a", encoding="utf-8") as fh:
        fh.write("\n")
    status, detail = chk_trails(str(root), {})
    assert status == "fail"
    assert "blank line" in detail


def test_over_soft_cap_warns_only(tmp_path):
    root = _root(tmp_path)
    lines = [f"2026-12-09 | + | svc-{i:03d} | ok" for i in range(151)]
    _write_log(root, lines)
    status, detail = chk_trails(str(root), {})
    assert status == "ok"
    assert "提示" in detail
