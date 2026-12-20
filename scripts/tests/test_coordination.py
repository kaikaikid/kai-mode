"""scripts/coordination.py 状态机补全（#169 第 3 件）：close 与 expire。

- close：claimed/closing → 终态 closed，--reason 留痕；终态拒绝重复 close。
- expire：超过 EXPIRE_DAYS 未更新的 registered/drafting/claimed/closing → 终态 expired，
  --reason 留痕；未超期或非可过期状态（frozen/终态）拒绝；显式命令，不自动释放。
  registered/drafting 纳入可过期（2026-12-20 对账守卫，防镜像票已关的僵尸条目）。
- check：离线对 ACTIVE 超期条目只提示；--reconcile 显式走 gh 对镜像票，
  票已关条目还活着判红，无 gh/无网 skip 不红。
- 两命令都走 stamp 重算 checksum，账本保持自洽（check 返回 0）。
- 终态 closed/expired/released 不进 ACTIVE，不参与触碰面重叠检查。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
COORD = SCRIPTS / "coordination.py"
PY = sys.executable


def _checksum(entry: dict) -> str:
    """独立重算（与正本同算法，避免实现与测试同错）：去 checksum、sort_keys、sha256[:16]。"""
    body = {k: v for k, v in entry.items() if k != "checksum"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def run(ledger: Path, *args: str, expect: int = 0) -> subprocess.CompletedProcess:
    r = subprocess.run([PY, str(COORD), "--ledger", str(ledger), *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == expect, (
        f"{args} -> rc={r.returncode} (expected {expect})\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
    return r


def read_ledger(ledger: Path) -> dict:
    return json.loads(ledger.read_text(encoding="utf-8"))


def entry_of(ledger: Path, eid: str) -> dict:
    return next(e for e in read_ledger(ledger)["entries"] if e["id"] == eid)


def _seed_entry(eid: str, status: str, *, touchset=("scripts/doctor.py",),
                updated_at: str = "2026-12-19T10:00:00") -> dict:
    e = {"id": eid, "title": f"seed {eid}", "region_id": "kai-mode",
         "touchset": list(touchset), "owner": "kai-team", "ticket": "#169",
         "status": status, "ac_hash": "abc123" if status in ("frozen", "claimed", "closing") else "",
         "created_at": "2026-12-19T10:00:00", "updated_at": updated_at}
    e["checksum"] = _checksum(e)
    return e


def write_ledger(path: Path, entries: list[dict]) -> Path:
    path.write_text(json.dumps({"schema": "coordination-ledger/1", "entries": entries},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# close

def test_close_claimed_entry_to_closed(tmp_path):
    ledger = tmp_path / "ledger.json"
    run(ledger, "register", "--title", "t", "--region", "kai-mode",
        "--touchset", "scripts/doctor.py", "--owner", "kai-team", "--ticket", "#169")
    run(ledger, "freeze", "CTR-0001", "--ac-text", "AC")
    run(ledger, "claim", "CTR-0001", "--by", "exec-lead")
    run(ledger, "close", "CTR-0001", "--reason", "已验收合并")
    e = entry_of(ledger, "CTR-0001")
    assert e["status"] == "closed"
    assert e["close_reason"] == "已验收合并"
    assert e["checksum"] == _checksum(e)  # stamp 重算，自洽
    assert run(ledger, "check").returncode == 0


def test_close_closing_entry_to_closed(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [_seed_entry("CTR-0001", "closing")])
    run(ledger, "close", "CTR-0001", "--reason", "收口中确认完成")
    e = entry_of(ledger, "CTR-0001")
    assert e["status"] == "closed" and e["checksum"] == _checksum(e)
    run(ledger, "check")


def test_close_rejects_duplicate_and_terminal(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "closed"),
        _seed_entry("CTR-0002", "released"),
        _seed_entry("CTR-0003", "expired"),
    ])
    for eid, state in (("CTR-0001", "closed"), ("CTR-0002", "released"), ("CTR-0003", "expired")):
        r = run(ledger, "close", eid, "--reason", "重复收口", expect=2)
        assert "拒绝收口" in r.stdout and "终态" in r.stdout and state in r.stdout
        assert entry_of(ledger, eid)["status"] == state
        assert entry_of(ledger, eid)["checksum"] == _checksum(entry_of(ledger, eid))


def test_close_rejects_non_claimed_states(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "registered"),
        _seed_entry("CTR-0002", "frozen"),
    ])
    for eid, state in (("CTR-0001", "registered"), ("CTR-0002", "frozen")):
        r = run(ledger, "close", eid, "--reason", "未认领", expect=2)
        assert "拒绝收口" in r.stdout and "claimed/closing" in r.stdout
        assert entry_of(ledger, eid)["status"] == state


def test_close_requires_reason(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [_seed_entry("CTR-0001", "claimed")])
    r = subprocess.run([PY, str(COORD), "--ledger", str(ledger), "close", "CTR-0001"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode != 0  # argparse 必填 --reason
    assert entry_of(ledger, "CTR-0001")["status"] == "claimed"


# ---------------------------------------------------------------------------
# expire

def _days_ago(days: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - days * 86400))


def test_expire_overdue_claimed_and_closing_to_expired(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "claimed", updated_at=_days_ago(10)),
        _seed_entry("CTR-0002", "closing", touchset=("docs/other.md",), updated_at=_days_ago(8)),
        _seed_entry("CTR-0003", "claimed", touchset=("docs/fresh.md",), updated_at=_days_ago(1)),
    ])
    r = run(ledger, "expire", "CTR-0001", "--reason", "超期人工过期")
    assert "CTR-0001" in r.stdout and "expired" in r.stdout
    e = entry_of(ledger, "CTR-0001")
    assert e["status"] == "expired" and e["expire_reason"] == "超期人工过期"
    assert e["checksum"] == _checksum(e)
    assert entry_of(ledger, "CTR-0002")["status"] == "closing"  # 未点名的不动
    assert entry_of(ledger, "CTR-0003")["status"] == "claimed"
    run(ledger, "check")

    # 不带 id：扫描全部 claimed/closing，只把已超期的转 expired
    run(ledger, "expire", "--reason", "批量超期")
    assert entry_of(ledger, "CTR-0002")["status"] == "expired"
    assert entry_of(ledger, "CTR-0002")["expire_reason"] == "批量超期"
    assert entry_of(ledger, "CTR-0003")["status"] == "claimed"  # 未超期不动
    for eid in ("CTR-0001", "CTR-0002", "CTR-0003"):
        assert entry_of(ledger, eid)["checksum"] == _checksum(entry_of(ledger, eid))
    run(ledger, "check")


def test_expire_rejects_not_overdue_and_wrong_status(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "claimed", updated_at=_days_ago(1)),   # 未超期
        _seed_entry("CTR-0002", "frozen", touchset=("docs/a.md",), updated_at=_days_ago(30)),
        _seed_entry("CTR-0003", "closed", touchset=("docs/b.md",), updated_at=_days_ago(30)),
        _seed_entry("CTR-0004", "expired", touchset=("docs/c.md",), updated_at=_days_ago(30)),
        _seed_entry("CTR-0005", "registered", touchset=("docs/d.md",), updated_at=_days_ago(30)),
    ])
    r = run(ledger, "expire", "CTR-0001", "--reason", "太早", expect=2)
    assert "拒绝过期" in r.stdout and "未超期" in r.stdout
    for eid, state in (("CTR-0002", "frozen"), ("CTR-0003", "closed"),
                       ("CTR-0004", "expired")):
        r = run(ledger, "expire", eid, "--reason", "非在途", expect=2)
        assert "拒绝过期" in r.stdout and "registered/drafting/claimed/closing" in r.stdout
        assert entry_of(ledger, eid)["status"] == state
        assert entry_of(ledger, eid)["checksum"] == _checksum(entry_of(ledger, eid))
    # registered 超期现在可 expire（对账守卫新增口径）
    run(ledger, "expire", "CTR-0005", "--reason", "僵尸条目回收")
    assert entry_of(ledger, "CTR-0005")["status"] == "expired"


def test_expire_without_id_rejects_when_nothing_overdue(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "claimed", updated_at=_days_ago(1)),
        _seed_entry("CTR-0002", "closed", touchset=("docs/a.md",), updated_at=_days_ago(30)),
    ])
    r = run(ledger, "expire", "--reason", "无超期", expect=2)
    assert "拒绝过期" in r.stdout
    assert entry_of(ledger, "CTR-0001")["status"] == "claimed"


# ---------------------------------------------------------------------------
# 终态不参与重叠检查 + checksum 自洽

def test_terminal_entries_do_not_block_new_registration(tmp_path):
    """closed/expired 终态不进 ACTIVE：同 region 同触碰面再登记不拦、check 不红。"""
    ledger = tmp_path / "ledger.json"
    run(ledger, "register", "--title", "a", "--region", "kai-mode",
        "--touchset", "scripts/doctor.py", "--owner", "kai-team")
    run(ledger, "freeze", "CTR-0001", "--ac-text", "AC")
    run(ledger, "claim", "CTR-0001", "--by", "exec-lead")
    run(ledger, "close", "CTR-0001", "--reason", "收口")

    run(ledger, "register", "--title", "b", "--region", "kai-mode",
        "--touchset", "scripts/doctor.py", "--owner", "kai-team")
    run(ledger, "freeze", "CTR-0002", "--ac-text", "AC2")
    run(ledger, "claim", "CTR-0002", "--by", "exec-lead")
    data = read_ledger(ledger)
    e2 = next(e for e in data["entries"] if e["id"] == "CTR-0002")
    e2["updated_at"] = _days_ago(10)
    e2["checksum"] = _checksum(e2)
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    run(ledger, "expire", "CTR-0002", "--reason", "超期")

    # 两条终态同触碰面都不拦新登记
    run(ledger, "register", "--title", "c", "--region", "kai-mode",
        "--touchset", "scripts/doctor.py", "--owner", "kai-team")
    run(ledger, "check")
    entries = read_ledger(ledger)["entries"]
    assert {e["status"] for e in entries[:2]} == {"closed", "expired"}
    for e in entries:
        assert e["checksum"] == _checksum(e), e["id"]


# ---------------------------------------------------------------------------
# 第四轮复审：缺陷 E（空/纯空白 reason 拒）+ 缺陷 F（钉住已验证行为）

def test_close_and_expire_reject_empty_reason(tmp_path):
    """--reason 空串/纯空白一律拒绝（rc=2），不留空痕；状态与 checksum 不变。"""
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "claimed", updated_at=_days_ago(30)),
        _seed_entry("CTR-0002", "closing", touchset=("docs/a.md",), updated_at=_days_ago(30)),
    ])
    before = read_ledger(ledger)["entries"]
    for eid in ("CTR-0001", "CTR-0002"):
        for bad in ("", "   ", "\t\n "):
            r = run(ledger, "close", eid, "--reason", bad, expect=2)
            assert "拒绝收口" in r.stdout and "必填留痕" in r.stdout, (eid, repr(bad), r.stdout)
            r = run(ledger, "expire", eid, "--reason", bad, expect=2)
            assert "拒绝过期" in r.stdout and "必填留痕" in r.stdout, (eid, repr(bad), r.stdout)
        # 批量 expire（不带 id）同样拒
        r = run(ledger, "expire", "--reason", "", expect=2)
        assert "拒绝过期" in r.stdout and "必填留痕" in r.stdout
    after = read_ledger(ledger)["entries"]
    assert [e["status"] for e in after] == ["claimed", "closing"]
    assert after == before  # 一字未改，账本不留空痕


def test_expire_scan_only_touches_inflight_states(tmp_path):
    """存活变异之一：批量 expire 只扫可过期四态，超期 frozen/终态不动。"""
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "registered", updated_at=_days_ago(30)),
        _seed_entry("CTR-0002", "frozen", touchset=("docs/a.md",), updated_at=_days_ago(30)),
        _seed_entry("CTR-0003", "closed", touchset=("docs/b.md",), updated_at=_days_ago(30)),
        _seed_entry("CTR-0004", "released", touchset=("docs/c.md",), updated_at=_days_ago(30)),
        _seed_entry("CTR-0005", "expired", touchset=("docs/d.md",), updated_at=_days_ago(30)),
        _seed_entry("CTR-0006", "drafting", touchset=("docs/e.md",), updated_at=_days_ago(30)),
    ])
    r = run(ledger, "expire", "--reason", "批量")
    assert "CTR-0001" in r.stdout and "CTR-0006" in r.stdout
    assert [entry_of(ledger, eid)["status"] for eid in
            ("CTR-0001", "CTR-0002", "CTR-0003", "CTR-0004", "CTR-0005", "CTR-0006")] == [
        "expired", "frozen", "closed", "released", "expired", "expired"]
    for eid in ("CTR-0001", "CTR-0006"):
        e = entry_of(ledger, eid)
        assert e["expire_reason"] == "批量"
    for eid in ("CTR-0002", "CTR-0003", "CTR-0004", "CTR-0005"):
        e = entry_of(ledger, eid)
        assert e["checksum"] == _checksum(e)
        assert "expire_reason" not in e


def test_terminal_entries_never_block_registration(tmp_path):
    """存活变异之一（终态不拦）：四条终态各占一触碰面，新登记同 region 同面一律不拦。"""
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "closed", touchset=("scripts/doctor.py",)),
        _seed_entry("CTR-0002", "released", touchset=("docs/a.md",)),
        _seed_entry("CTR-0003", "expired", touchset=("docs/b.md",)),
    ])
    for i, touch in enumerate(("scripts/doctor.py", "docs/a.md", "docs/b.md")):
        run(ledger, "register", "--title", f"new{i}", "--region", "kai-mode",
            "--touchset", touch, "--owner", "kai-team")
    entries = read_ledger(ledger)["entries"]
    assert [e["status"] for e in entries] == ["closed", "released", "expired",
                                              "registered", "registered", "registered"]
    run(ledger, "check")


def test_close_accepts_closing_state_directly(tmp_path):
    """存活变异之一（closing 状态）：closing 条目可直接 close，且拒绝非 claimed/closing。"""
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "closing"),
        _seed_entry("CTR-0002", "drafting", touchset=("docs/a.md",)),
    ])
    r = run(ledger, "close", "CTR-0002", "--reason", "草稿不能收口", expect=2)
    assert "拒绝收口" in r.stdout and "claimed/closing" in r.stdout
    assert entry_of(ledger, "CTR-0002")["status"] == "drafting"
    run(ledger, "close", "CTR-0001", "--reason", "收口中确认完成")
    assert entry_of(ledger, "CTR-0001")["status"] == "closed"
    assert entry_of(ledger, "CTR-0001")["close_reason"] == "收口中确认完成"
    run(ledger, "check")


def test_expire_requires_reason_even_when_overdue(tmp_path):
    """存活变异之一（expire 必填）：超期条目缺 reason 不转态，reason 齐了才转。"""
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "claimed", updated_at=_days_ago(30)),
    ])
    r = run(ledger, "expire", "CTR-0001", "--reason", "  ", expect=2)
    assert "必填留痕" in r.stdout
    assert entry_of(ledger, "CTR-0001")["status"] == "claimed"
    run(ledger, "expire", "CTR-0001", "--reason", "超期人工确认")
    e = entry_of(ledger, "CTR-0001")
    assert e["status"] == "expired" and e["expire_reason"] == "超期人工确认"
    assert e["checksum"] == _checksum(e)


# ---------------------------------------------------------------------------
# 对账守卫（2026-12-20）：registered/drafting 超期回收、check 离线提示、--reconcile

def test_expire_registered_and_drafting_overdue_and_rejects_fresh(tmp_path):
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "registered", updated_at=_days_ago(10)),
        _seed_entry("CTR-0002", "drafting", touchset=("docs/a.md",), updated_at=_days_ago(9)),
        _seed_entry("CTR-0003", "registered", touchset=("docs/b.md",), updated_at=_days_ago(1)),
    ])
    for eid in ("CTR-0001", "CTR-0002"):
        run(ledger, "expire", eid, "--reason", "镜像票已关僵尸回收")
        assert entry_of(ledger, eid)["status"] == "expired"
    r = run(ledger, "expire", "CTR-0003", "--reason", "太早", expect=2)
    assert "拒绝过期" in r.stdout and "未超期" in r.stdout
    assert entry_of(ledger, "CTR-0003")["status"] == "registered"
    run(ledger, "check")


def test_check_offline_hint_for_stale_active_with_ticket(tmp_path):
    """默认 check（离线）：超期 ACTIVE 且有镜像票号只提示天数+状态+票号，不判红。"""
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "registered", updated_at=_days_ago(12)),
    ])
    # _seed_entry 默认 ticket=#169
    r = run(ledger, "check")
    assert "提示" in r.stdout and "CTR-0001" in r.stdout
    assert "12 天未更新" in r.stdout and "registered" in r.stdout and "#169" in r.stdout
    # 未超期不提示
    ledger2 = write_ledger(tmp_path / "ledger2.json", [
        _seed_entry("CTR-0001", "registered", updated_at=_days_ago(1)),
    ])
    r2 = run(ledger2, "check")
    assert "天未更新" not in r2.stdout


def _fake_gh(tmp_path: Path) -> Path:
    """假 gh：issue view <num> --json state → #156 CLOSED、其余 OPEN。"""
    script = tmp_path / "fake_gh.py"
    script.write_text(
        "import json, sys\n"
        "num = sys.argv[sys.argv.index('view') + 1] if 'view' in sys.argv else ''\n"
        "print(json.dumps({'state': 'CLOSED' if num == '156' else 'OPEN'}))\n",
        encoding="utf-8")
    return script


def _gh_env(tmp_path: Path) -> str:
    return f'"{PY}" "{_fake_gh(tmp_path)}"'


def test_check_reconcile_closed_ticket_is_red_open_is_green(tmp_path, monkeypatch):
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "registered", updated_at=_days_ago(12)),
    ])
    entry = entry_of(ledger, "CTR-0001")
    entry["ticket"] = "#156"
    entry["checksum"] = _checksum(entry)
    data = read_ledger(ledger)
    data["entries"][0] = entry
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    monkeypatch.setenv("KAI_COORD_GH", _gh_env(tmp_path))
    r = run(ledger, "check", "--reconcile", expect=1)
    assert "FAIL" in r.stdout and "CTR-0001" in r.stdout
    assert "#156" in r.stdout and "已关闭" in r.stdout
    # 同一条改成 #157（OPEN）→ 不报红
    entry = entry_of(ledger, "CTR-0001")
    entry["ticket"] = "#157"
    entry["checksum"] = _checksum(entry)
    data = read_ledger(ledger)
    data["entries"][0] = entry
    ledger.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    r = run(ledger, "check", "--reconcile")
    assert "对账通过" in r.stdout and "#157" in r.stdout and "账本 OK" in r.stdout


def test_check_reconcile_without_gh_skips_not_red(tmp_path, monkeypatch):
    """无 gh/无网：--reconcile 明确 skip 并说明，默认 check 同样不依赖网络、rc=0。"""
    ledger = write_ledger(tmp_path / "ledger.json", [
        _seed_entry("CTR-0001", "registered", updated_at=_days_ago(12)),
    ])
    monkeypatch.setenv("KAI_COORD_GH", str(tmp_path / "no-such-gh-binary"))
    r = run(ledger, "check", "--reconcile")
    assert "对账 skip" in r.stdout and "不判红" in r.stdout
    assert "账本 OK" in r.stdout
    r = run(ledger, "check")
    assert "账本 OK" in r.stdout and "对账 skip" not in r.stdout
