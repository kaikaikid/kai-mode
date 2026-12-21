"""scripts/ledger-guard.py 仓侧账本守卫（2026-12-21 越权事故守卫）。

- check/enforce：staged 文件无 claimed/closing 条目 touchset 覆盖 → rc=1 拒绝。
- check/shadow：同样命中只告警 rc=0。
- 覆盖口径：相对路径前缀、绝对 touchset 前缀、region 过滤、生成物豁免。
- dirty：只告警恒 rc=0，绝不删改脏文件（(tmp git 仓集成验证）。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
GUARD = SCRIPTS / "ledger-guard.py"
PY = sys.executable


def run_guard(ledger: Path, *args: str, repo: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [PY, str(GUARD), args[0], "--ledger", str(ledger)]
    if repo is not None:
        cmd += ["--repo", str(repo)]
    return subprocess.run([*cmd, *args[1:]], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def write_ledger(path: Path, entries: list[dict]) -> Path:
    path.write_text(json.dumps({"schema": "coordination-ledger/1", "entries": entries},
                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def entry(eid: str, status: str, touchset, region: str = "kai-mode", claimed_by: str = "") -> dict:
    e = {"id": eid, "title": f"seed {eid}", "region_id": region, "touchset": list(touchset),
         "owner": "reinhardt", "ticket": "", "status": status,
         "created_at": "2026-12-21T10:00:00", "updated_at": "2026-12-21T10:00:00"}
    if claimed_by:
        e["claimed_by"] = claimed_by
    return e


def test_enforce_passes_when_claimed_covers_file(tmp_path):
    ledger = write_ledger(tmp_path / "l.json", [
        entry("CTR-9001", "claimed", ["scripts/guard-target.py"], claimed_by="reinhardt")])
    r = run_guard(ledger, "check", "--mode", "enforce", "--paths", "scripts/guard-target.py", repo=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "uncovered=0" in r.stdout


def test_enforce_passes_when_claimed_covers_directory_prefix(tmp_path):
    ledger = write_ledger(tmp_path / "l.json", [
        entry("CTR-9002", "closing", ["scripts/hooks"], claimed_by="reinhardt")])
    r = run_guard(ledger, "check", "--mode", "enforce", "--paths", "scripts/hooks/pre-commit", repo=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr


def test_enforce_rejects_uncovered_and_shadow_only_warns(tmp_path):
    ledger = write_ledger(tmp_path / "l.json", [
        entry("CTR-9003", "claimed", ["scripts/other.py"], claimed_by="reinhardt")])
    r = run_guard(ledger, "check", "--mode", "enforce", "--paths", "scripts/guard-target.py", repo=tmp_path)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "无有效认领覆盖" in r.stdout
    r2 = run_guard(ledger, "check", "--mode", "shadow", "--paths", "scripts/guard-target.py", repo=tmp_path)
    assert r2.returncode == 0, r2.stdout + r2.stderr
    assert "uncovered=1" in r2.stdout


def test_registered_and_frozen_do_not_count_as_claim(tmp_path):
    ledger = write_ledger(tmp_path / "l.json", [
        entry("CTR-9004", "registered", ["scripts/guard-target.py"]),
        entry("CTR-9005", "frozen", ["scripts/guard-target.py"])])
    r = run_guard(ledger, "check", "--mode", "enforce", "--paths", "scripts/guard-target.py", repo=tmp_path)
    assert r.returncode == 1, r.stdout + r.stderr


def test_absolute_touchset_matches_repo_absolute_path(tmp_path):
    repo = tmp_path / "kai-mode"
    repo.mkdir()
    ledger = write_ledger(tmp_path / "l.json", [
        entry("CTR-9006", "claimed", [str(repo / "scripts")], claimed_by="reinhardt")])
    r = run_guard(ledger, "check", "--mode", "enforce", "--paths", "scripts/x.py", repo=repo)
    assert r.returncode == 0, r.stdout + r.stderr
    # 指向别的仓的绝对 touchset 不覆盖本仓文件
    ledger2 = write_ledger(tmp_path / "l2.json", [
        entry("CTR-9007", "claimed", [str(tmp_path / "kai-studio-rust-dev")], claimed_by="kona", region="kai-mode")])
    r2 = run_guard(ledger2, "check", "--mode", "enforce", "--paths", "scripts/x.py", repo=repo)
    assert r2.returncode == 1, r2.stdout + r2.stderr


def test_region_mismatch_does_not_cover(tmp_path):
    ledger = write_ledger(tmp_path / "l.json", [
        entry("CTR-9008", "claimed", ["scripts/guard-target.py"], region="kai-studio", claimed_by="kona")])
    r = run_guard(ledger, "check", "--mode", "enforce", "--region", "kai-mode",
                  "--paths", "scripts/guard-target.py", repo=tmp_path)
    assert r.returncode == 1, r.stdout + r.stderr


def test_generated_prefix_exempt(tmp_path):
    ledger = write_ledger(tmp_path / "l.json", [])
    r = run_guard(ledger, "check", "--mode", "enforce", "--paths", "boards/kai-mode/board.json", repo=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr


def test_backslash_touchset_normalised(tmp_path):
    ledger = write_ledger(tmp_path / "l.json", [
        entry("CTR-9009", "claimed", [r"scripts\hooks"], claimed_by="reinhardt")])
    r = run_guard(ledger, "check", "--mode", "enforce", "--paths", "scripts/hooks/pre-commit", repo=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr


def test_dirty_warns_but_never_deletes(tmp_path):
    git = shutil.which("git")
    if not git:
        return
    repo = tmp_path / "kai-mode"
    repo.mkdir()
    subprocess.run([git, "-C", str(repo), "init", "-q"], check=True)
    victim = repo / "unclaimed.txt"
    victim.write_text("dirty probe\n", encoding="utf-8")
    ledger = write_ledger(tmp_path / "l.json", [])
    r = run_guard(ledger, "dirty", repo=repo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "unclaimed.txt" in r.stdout
    assert victim.exists() and victim.read_text(encoding="utf-8") == "dirty probe\n"
