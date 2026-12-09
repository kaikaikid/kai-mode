"""合并读的守卫：按内容键幂等去重，两处各一份不许双倍计分。

为什么单开一层守：去重缺失时 `load_events` 会把同一行算两次，score 直接翻倍，
faded 会翻成 inhibited —— 分类翻转是账本最贵的错（要么白拦、要么白放）。
"""

from __future__ import annotations

import datetime
import logging
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import trails  # noqa: E402

TODAY = datetime.date(2026, 12, 9)
VETO = "2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09\n"
FADED = "2026-09-01 | - | svc-o | quota burned\n"


def _write(p: Path, text: str) -> Path:
    p.write_text(text, encoding="utf-8")
    return p


def test_same_row_twice_counts_once():
    """同一行（date/sym/target/note 全同）落在仓内与中央库各一份，只能算一条。"""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        repo = _write(Path(td) / "repo.log", VETO + FADED)
        central = _write(Path(td) / "central.log", VETO + FADED)
        alone = trails.load_events([repo])
        both = trails.load_events([repo, central])
        assert len(alone) == len(both) == 2


def test_dedupe_keeps_the_first_copy():
    """保留先出现的那份（仓内账本排在路径列表前），丢弃后到的一份。"""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        repo = _write(Path(td) / "repo.log", VETO)
        central = _write(Path(td) / "central.log", VETO)
        kept = trails.load_events([repo, central])
        assert len(kept) == 1
        assert kept[0]["seq"] == 1  # 第一份文件的第一行


def test_dedupe_does_not_flip_category():
    """去重后的分类必须与只有单份时逐字一致：faded 不许被翻成 inhibited。"""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        repo = _write(Path(td) / "repo.log", FADED)
        central = _write(Path(td) / "central.log", FADED)
        alone = trails.evaluate(trails.load_events([repo]), TODAY)
        both = trails.evaluate(trails.load_events([repo, central]), TODAY)
        assert alone["svc-o"]["score"] == both["svc-o"]["score"]
        assert trails.classify(alone["svc-o"], TODAY)[0] == "faded"
        assert trails.classify(both["svc-o"], TODAY)[0] == "faded"


def test_dedupe_announces_dropped_count(caplog):
    """丢弃条数要走 warning 提示，不许静默吞。"""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        repo = _write(Path(td) / "repo.log", VETO + FADED)
        central = _write(Path(td) / "central.log", VETO + FADED)
        with caplog.at_level(logging.WARNING, logger="trails"):
            trails.load_events([repo, central])
        assert "去重" in caplog.text
        assert "2 条" in caplog.text


def test_same_target_different_notes_both_count():
    """不同 note 是两条独立记录，不能被去重误杀。"""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        repo = _write(Path(td) / "repo.log", VETO)
        central = _write(Path(td) /
                         "central.log", "2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-10\n")
        assert len(trails.load_events([repo, central])) == 2
