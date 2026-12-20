"""doctor coordination-ledger 项（#169）：真实账本结构验证、仓内 fixture 常态验证、
校验和被篡改必红、无账本 skip。

直接调 chk_coordination_ledger（不经 doctor 子进程，省时且可控 env）；
真实账本路径一律用 monkeypatch 的 KAI_COORD_LEDGER 指到 tmp 副本，
绝不读/写本机真实账本。篡改只改 tmp 副本与假仓内的 fixture 副本。
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from doctorlib.checks_coordination import chk_coordination_ledger, validate_ledger_data  # noqa: E402

FIXTURE = REPO / "scripts" / "tests" / "fixtures" / "coordination-ledger.json"


def _checksum(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "checksum"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _copy_fixture(dst: Path) -> dict:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    dst.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def test_fixture_ledger_is_valid_and_participates(tmp_path, monkeypatch):
    """仓内 fixture 四条合法（frozen/claimed + 终态 closed/expired）、至少一条 frozen 带 ac_hash，
    且 root=本仓时本项绿并点名 fixture。"""
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert data["schema"] == "coordination-ledger/1"
    assert len(data["entries"]) == 4
    statuses = {e["id"]: e["status"] for e in data["entries"]}
    assert statuses == {"CTR-0001": "frozen", "CTR-0002": "claimed",
                        "CTR-0003": "closed", "CTR-0004": "expired"}
    assert any(e["status"] == "frozen" and e.get("ac_hash") for e in data["entries"])
    for e in data["entries"]:
        assert e["checksum"] == _checksum(e), e["id"]
    monkeypatch.setenv("KAI_COORD_LEDGER", str(tmp_path / "missing-real.json"))
    status, detail = chk_coordination_ledger(str(REPO), None)
    assert status == "ok", detail
    assert "fixture" in detail


def test_terminal_entries_do_not_participate_in_overlap_check(tmp_path, monkeypatch):
    """终态 closed/expired 与进行中条目同 region 触碰面重叠也不判红（不进 ACTIVE）。"""
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    # CTR-0003(closed) / CTR-0004(expired) 的触碰面改成与 CTR-0001(frozen) 重叠
    for idx in (2, 3):
        data["entries"][idx]["touchset"] = ["engine/coding/cli.py"]
        data["entries"][idx]["checksum"] = _checksum(data["entries"][idx])
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "ok", detail


def test_real_ledger_copy_validates_ok(tmp_path, monkeypatch):
    """env 指到合法账本副本（无 fixture 的假仓）⇒ 绿，点名真实账本。"""
    ledger = tmp_path / "ledger.json"
    _copy_fixture(ledger)
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "ok", detail
    assert "真实账本" in detail


def test_tampered_checksum_is_red(tmp_path, monkeypatch):
    """负例：改条目正文不重算校验和 ⇒ 本项必须报红并点名条目与校验和。"""
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    data["entries"][0]["title"] = "被篡改的标题"
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "fail"
    assert "CTR-0001" in detail and "校验和不符" in detail


def test_frozen_without_ac_hash_is_red(tmp_path, monkeypatch):
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    e = data["entries"][0]
    e["ac_hash"] = ""
    e["checksum"] = _checksum(e)  # 重算成合法校验和，单独让 ac_hash 缺失触发红
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "fail"
    assert "ac_hash" in detail


def test_active_overlap_without_note_is_red(tmp_path, monkeypatch):
    """进行中条目同 region 触碰面重叠且无 overlap_note 留痕 ⇒ 红（cmd_check 同口径）。"""
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    e2 = data["entries"][1]
    e2["touchset"] = ["engine/coding/cli.py"]  # 与 CTR-0001(frozen) 同 region 重叠
    e2["checksum"] = _checksum(e2)
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "fail"
    assert "触碰面重叠未留痕" in detail


def test_active_overlap_across_regions_is_not_red(tmp_path, monkeypatch):
    """存活变异之一（医生 region 守卫）：跨 region 的触碰面重叠不判红。"""
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    e2 = data["entries"][1]
    e2["region_id"] = "other-project"
    e2["touchset"] = ["engine/coding/cli.py"]  # 与 CTR-0001(frozen) 同触碰面但不同 region
    e2["checksum"] = _checksum(e2)
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "ok", detail


def test_active_overlap_with_note_is_green(tmp_path, monkeypatch):
    """重叠但留了 overlap_note ⇒ 绿（留痕即放行）。"""
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    e2 = data["entries"][1]
    e2["touchset"] = ["engine/coding/cli.py"]
    e2["overlap_note"] = "CTR-0001: engine/coding/cli.py × engine/coding/cli.py"
    e2["checksum"] = _checksum(e2)
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "ok", detail


def test_unknown_status_is_red(tmp_path, monkeypatch):
    """存活变异之一（终态枚举校验）：状态不在 ACTIVE+TERMINAL 里 ⇒ 红。"""
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    e = data["entries"][0]
    e["status"] = "done"  # 既非进行中也非终态
    e["checksum"] = _checksum(e)
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "fail"
    assert "状态未知" in detail and "done" in detail


def test_terminal_statuses_are_known_and_inactive():
    """存活变异之一（终态枚举）：closed/released/expired 都算已知状态，且不进 ACTIVE。"""
    import doctorlib.checks_coordination as cc

    for state in ("closed", "released", "expired"):
        assert state in cc.KNOWN_STATUSES
        assert state not in cc.ACTIVE
    for state in cc.ACTIVE:
        assert state in cc.KNOWN_STATUSES


def test_missing_everywhere_is_skip_with_reason(tmp_path, monkeypatch):
    """真实账本与 fixture 都不在场 ⇒ skip 并写明原因，不假红。"""
    monkeypatch.setenv("KAI_COORD_LEDGER", str(tmp_path / "missing.json"))
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "skip"
    assert "未在场" in detail


"""doctor coordination-ledger 对账守卫补充：离线提示进详情但不判红。"""

def test_stale_active_hint_in_ok_detail(tmp_path, monkeypatch):
    """ACTIVE 超期+有票号：doctor 详情带「已 N 天未更新」提示，状态仍 ok（默认离线不判红）。"""
    import time as _time
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    e = data["entries"][0]
    e["status"] = "registered"
    e["ac_hash"] = ""
    e["ticket"] = "#156"
    e["updated_at"] = _time.strftime("%Y-%m-%dT%H:%M:%S", _time.localtime(_time.time() - 30 * 86400))
    e["checksum"] = _checksum(e)
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "ok", detail
    assert "CTR-0001" in detail and "30 天未更新" in detail and "registered" in detail and "#156" in detail
    assert "对账提示" in detail


def test_fresh_active_has_no_stale_hint(tmp_path, monkeypatch):
    """未超期条目不产生对账提示（fixture 其余条目日期近期时详情无该字样亦可）。"""
    ledger = tmp_path / "ledger.json"
    data = _copy_fixture(ledger)
    for e in data["entries"]:
        e["updated_at"] = "2999-01-01T00:00:00"
        e["checksum"] = _checksum(e)
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    fake_root = tmp_path / "repo"
    fake_root.mkdir()
    monkeypatch.setenv("KAI_COORD_LEDGER", str(ledger))
    status, detail = chk_coordination_ledger(str(fake_root), None)
    assert status == "ok", detail
    assert "对账提示" not in detail


def test_validate_rejects_bad_schema():
    problems = validate_ledger_data({"schema": "nope/9", "entries": []}, "x")
    assert problems and "schema" in problems[0]
