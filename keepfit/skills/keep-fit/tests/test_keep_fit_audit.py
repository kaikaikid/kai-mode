"""keep_fit_audit 的行为契约：增量幂等、台账失效、删除与重命名、只读边界。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "keep_fit_audit.py"
PY = sys.executable
ONE = "alpha/skills/one/SKILL.md"
TWO = "alpha/skills/two/SKILL.md"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def _env():
    env = dict(os.environ)
    env.pop("KAI_AGENT_DATA_ROOT", None)
    return env


def run(repo: Path, *args: str, command: str = "inventory", state=None):
    """跑一次 CLI；返回 (退出码, 解析后的 JSON 或 None, stderr)。"""
    argv = [PY, str(SCRIPT), "--root", str(repo), command]
    if state is not None:
        argv += ["--state", str(state)]
    argv += [item for item in args if item]
    argv.append("--json")
    proc = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", env=_env())
    payload = None
    if proc.stdout.strip():
        try:
            payload = json.loads(proc.stdout)
        except ValueError:
            payload = None
    return proc.returncode, payload, proc.stderr


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path / "repo"
    for name in ("one", "two"):
        (root / "alpha" / "skills" / name).mkdir(parents=True)
    (root / "registry.json").write_text('{"plugins": [], "skills": []}', encoding="utf-8")
    (root / ONE).write_text("# one\n\n必须写清验收口径。\n", encoding="utf-8")
    (root / TWO).write_text("# two\n\n禁止跳过审查。\n", encoding="utf-8")
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    return root


def test_inventory_full_lists_every_skill(repo, tmp_path):
    code, data, _ = run(repo, "--full", state=tmp_path / "s.json")
    assert code == 0
    assert sorted(data["scope_files"]) == [ONE, TWO]
    assert data["totals"]["files"] == 2
    assert data["skipped"] == []
    assert {item["path"] for item in data["files"]} == {ONE, TWO}
    assert all(len(item["sha256"]) == 64 for item in data["files"])


def test_i1_second_incremental_is_empty(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    first = run(repo, state=state)[1]
    second = run(repo, state=state)[1]
    assert first["scope_files"] == []
    assert second["scope_files"] == []


def test_i2_cross_process_verdict_stable(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    (repo / ONE).write_bytes("# one\r\n\r\n必须写清验收口径。\r\n".encode("utf-8"))
    first = run(repo, state=state)[1]
    second = run(repo, state=state)[1]
    assert first["scope_files"] == second["scope_files"] == []
    assert [item["reason"] for item in first["skipped"]] == [
        item["reason"] for item in second["skipped"]
    ]


def test_i3_full_equals_state_rebuilt(repo, tmp_path):
    state = tmp_path / "s.json"
    full = run(repo, "--full", state=state)[1]
    state.unlink()
    rebuilt = run(repo, state=state)[1]
    assert rebuilt["invalidated"] == ["F4"]
    assert rebuilt["state_rebuilt"] is True
    assert sorted(rebuilt["scope_files"]) == sorted(full["scope_files"])


def test_crlf_only_change_is_normalize_only(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    (repo / ONE).write_bytes("# one\r\n\r\n必须写清验收口径。\r\n".encode("utf-8"))
    data = run(repo, state=state)[1]
    reasons = {item["path"]: item["reason"] for item in data["skipped"]}
    assert reasons.get(ONE) in ("normalize-only", None)
    assert ONE not in data["scope_files"] or reasons.get(ONE) is None


def test_bom_only_change_is_normalize_only(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    body = (repo / TWO).read_bytes()
    (repo / TWO).write_bytes(b"\xef\xbb\xbf" + body)
    data = run(repo, state=state)[1]
    reasons = {item["path"]: item["reason"] for item in data["skipped"]}
    assert TWO not in data["scope_files"]
    assert reasons.get(TWO) == "normalize-only"


def test_deleted_file_leaves_ledger(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    (repo / TWO).unlink()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "drop two")
    data = run(repo, state=state)[1]
    assert TWO in data["removed"]
    entries = json.loads(state.read_text(encoding="utf-8"))["entries"]
    assert all(entry["path"] != TWO for entry in entries)


def test_renamed_skill_is_reaudited(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    _git(repo, "mv", "alpha/skills/one", "alpha/skills/one-b")
    data = run(repo, state=state)[1]
    assert "alpha/skills/one-b/SKILL.md" in data["scope_files"]
    assert ONE in data["removed"]


def test_out_of_scope_change_is_skipped(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    (repo / "docs").mkdir()
    (repo / "docs" / "note.md").write_text("随手写的\n", encoding="utf-8")
    data = run(repo, state=state)[1]
    skipped = {(item["path"], item["reason"]) for item in data["skipped"]}
    assert ("docs/note.md", "out-of-scope") in skipped


def test_f1_tool_fingerprint_drift(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    payload = json.loads(state.read_text(encoding="utf-8"))
    payload["tool_fingerprint"] = "0" * 32
    state.write_text(json.dumps(payload), encoding="utf-8")
    data = run(repo, state=state)[1]
    assert "F1" in data["invalidated"]
    assert len(data["scope_files"]) == 2


def test_f2_rulebook_version_drift(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    payload = json.loads(state.read_text(encoding="utf-8"))
    payload["rulebook_version"] = "0.0.9-probe"
    state.write_text(json.dumps(payload), encoding="utf-8")
    data = run(repo, state=state)[1]
    assert "F2" in data["invalidated"]
    assert len(data["scope_files"]) == 2


def test_f3_scope_switch(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    data = run(repo, "--scope", "all", state=state)[1]
    assert "F3" in data["invalidated"]


def test_f4_corrupt_state(repo, tmp_path):
    state = tmp_path / "s.json"
    state.write_text("{ 这不是 JSON", encoding="utf-8")
    data = run(repo, state=state)[1]
    assert data["invalidated"] == ["F4"]
    assert data["state_rebuilt"] is True
    assert len(data["scope_files"]) == 2


def test_f4_schema_mismatch(repo, tmp_path):
    state = tmp_path / "s.json"
    state.write_text(json.dumps({"schema": "other/1", "entries": []}), encoding="utf-8")
    data = run(repo, state=state)[1]
    assert data["invalidated"] == ["F4"]


def test_state_env_missing_is_usage_error(repo):
    code, data, err = run(repo)
    assert code == 2
    assert data is None
    assert "KAI_AGENT_DATA_ROOT" in err


def test_full_and_since_conflict(repo, tmp_path):
    code, data, err = run(repo, "--full", "--since", "7d", state=tmp_path / "s.json")
    assert code == 2
    assert data is None
    assert "--full" in err


def test_since_forces_refresh(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    payload = json.loads(state.read_text(encoding="utf-8"))
    for entry in payload["entries"]:
        entry["checked_at"] = "2020-01-01T00:00:00"
    state.write_text(json.dumps(payload), encoding="utf-8")
    data = run(repo, "--since", "7d", state=state)[1]
    assert sorted(data["scope_files"]) == [ONE, TWO]


def test_state_is_written_atomically(repo, tmp_path):
    state = tmp_path / "s.json"
    run(repo, "--full", state=state)
    assert state.is_file()
    assert list(tmp_path.glob("*.tmp")) == []
    payload = json.loads(state.read_text(encoding="utf-8"))
    assert payload["schema"] == "kai-mode-keep-fit-state/1"
    assert payload["entries"] and payload["last_checked_commit"]


def test_classify_never_writes_scope(repo, tmp_path):
    before = {path: path.read_bytes() for path in repo.glob("*/skills/*/SKILL.md")}
    code, data, _ = run(repo, "--full", state=tmp_path / "s.json", command="classify")
    assert code == 0
    assert set(data["boxes"]) == {"A", "B", "C"}
    assert {path: path.read_bytes() for path in repo.glob("*/skills/*/SKILL.md")} == before
    for box in data["boxes"].values():
        assert "items" in box and "count" in box


def test_classify_marks_incremental_and_empty_reason(repo, tmp_path):
    """增量无变动时三箱全 0，须自带 incremental/empty_reason 标明是正常空集。"""
    state = tmp_path / "s.json"
    full = run(repo, "--full", state=state, command="classify")[1]
    assert full["incremental"] is False
    assert full["since"] is None
    assert "F4" in full["invalidated"]
    second = run(repo, state=state, command="classify")[1]
    assert second["incremental"] is True
    assert second["invalidated"] == []
    assert second["scope_files"] == []
    assert {key: box["count"] for key, box in second["boxes"].items()} == {
        "A": 0, "B": 0, "C": 0
    }
    assert second["undecided"] == []
    assert "增量" in second["empty_reason"]


def test_classify_echoes_since_and_ledger_codes(repo, tmp_path):
    """--since 回填到 payload；台账失效时 incremental 必须为 False。"""
    state = tmp_path / "s.json"
    run(repo, "--full", state=state, command="classify")
    since = run(repo, "--since", "7d", state=state, command="classify")[1]
    assert since["since"] == "7d"
    assert since["incremental"] is True
    state.write_text("{ not json", encoding="utf-8")
    rebuilt = run(repo, state=state, command="classify")[1]
    assert rebuilt["invalidated"]
    assert rebuilt["incremental"] is False
