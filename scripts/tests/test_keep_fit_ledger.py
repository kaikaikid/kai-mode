"""keep-fit 账本与收口：apply/baseline/report 的行为与账本幂等。

跑法：pytest scripts/tests/test_keep_fit_ledger.py
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
# keep-fit 插件 2026-12-11 退役，脚本与判据归档进 .retired；测例继续跑归档里的真实实现。
_PLUGIN_ROOT = REPO / "keepfit"
if not _PLUGIN_ROOT.is_dir():
    _PLUGIN_ROOT = (REPO / "core" / "skills" / ".retired"
                    / "keepfit-20261211-插件退役")
SKILL_DIR = _PLUGIN_ROOT / "skills/keep-fit"
SCRIPT_DIR = SKILL_DIR / "scripts"
AUDIT = SCRIPT_DIR / "keep_fit_audit.py"
LEDGER = SCRIPT_DIR / "keep_fit_ledger.py"
PY = sys.executable

A_LINE = "提交时先跑 scripts/doctor.py 再合入，版本记 0.57.0"
B_LINE = "规则说明必须统一从正本读，不许各写。"


def _load():
    spec = importlib.util.spec_from_file_location("keep_fit_ledger_t", LEDGER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    refs = repo / "keepfit/skills/keep-fit/references"
    refs.mkdir(parents=True)
    for name in ("whitelist.md", "rulebook.md"):
        shutil.copy(str(SKILL_DIR / "references" / name), str(refs / name))
    (repo / "docs").mkdir()
    (repo / "docs/method-pointers.md").write_text("# 指针正本\n", encoding="utf-8")
    body = (
        "---\nname: %s\nversion: 1.0.0\ndescription: test\n---\n\n## 步骤\n\n%s\n\n## 规则\n\n%s\n"
        % ("%s", A_LINE, B_LINE)
    )
    for name in ("alpha/skills/one", "beta/skills/two"):
        target = repo / name / "SKILL.md"
        target.parent.mkdir(parents=True)
        target.write_text(body % name.split("/")[0], encoding="utf-8")
    return repo


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = _make_repo(tmp_path)
    monkeypatch.setenv("KAI_AGENT_DATA_ROOT", str(tmp_path / "data"))
    return root


def _run(repo: Path, *args, env=None):
    proc = subprocess.run(
        [PY, str(AUDIT), *args, "--root", str(repo)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )
    payload = None
    body = proc.stdout.strip()
    if body:
        try:
            payload = json.loads(body.splitlines()[-1])
        except ValueError:
            payload = None
    return proc.returncode, payload, proc.stdout + proc.stderr


def _ledger_rows(repo: Path):
    path = Path(os.environ["KAI_AGENT_DATA_ROOT"]) / "kai-mode/keep-fit.log"
    if not path.exists():
        return []
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _target(repo: Path, text_head: str) -> str:
    mod = _load()
    _, _files, rules = mod._audit_rules(repo)
    for rule in rules:
        if rule["text"].startswith(text_head):
            return "%s:%d" % (rule["path"], rule["line"])
    raise AssertionError("临时仓里没找到候选：%s" % text_head)


def test_ledger_path_requires_data_root(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.delenv("KAI_AGENT_DATA_ROOT", raising=False)
    with pytest.raises(mod.KeepFitLedgerError):
        mod.ledger_path()


def test_append_rows_dedup_same_key(repo):
    mod = _load()
    path = mod.ledger_path()
    row = {"date": "2026-12-10", "sym": "~", "target": "a/skills/x/SKILL.md:3", "note": "box:A1"}
    mod.append_rows(path, [row])
    mod.append_rows(path, [dict(row)])
    rows = _ledger_rows(repo)
    assert len(rows) == 1
    assert rows[0].startswith("2026-12-10 | ~ |")


def test_append_rows_rotates_when_full(repo, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "LEDGER_MAX_LINES", 2)
    path = mod.ledger_path()
    mod.append_rows(path, [{"date": "2026-12-09", "sym": "~", "target": "a:1", "note": "box:A1"}])
    mod.append_rows(path, [{"date": "2026-12-09", "sym": "~", "target": "a:2", "note": "box:A1"}])
    mod.append_rows(path, [{"date": "2026-12-10", "sym": "~", "target": "a:3", "note": "box:A1"}])
    rotated = sorted(path.parent.glob("keep-fit-*.log"))
    assert rotated, "满行数时应轮转出归档文件"
    assert len(_ledger_rows(repo)) <= 2


def test_cap_note_truncates_and_validate_rejects_bad_symbol():
    mod = _load()
    assert len(mod.cap_note("x" * 400)) <= mod.NOTE_MAX_CHARS
    bad = {"date": "2026-12-10", "sym": "x", "target": "a:1", "note": "box:A1"}
    msg = mod.validate_row(bad)                   # 返回的是错误消息，不是布尔
    assert isinstance(msg, str) and "符号不在封闭表里" in msg, msg
    assert "x" in msg and "~" in msg              # 点名坏符号，并列出封闭表
    empty_target = {"date": "2026-12-10", "sym": "~", "target": "", "note": "box:A1"}
    assert "target 为空" in (mod.validate_row(empty_target) or "")


def test_check_lists_uncovered_b_and_strict_reds(repo):
    code, payload, out = _run(repo, "check", "--json")
    assert code == 0, out
    assert payload["schema"] == "kai-mode-keep-fit-check/1"
    assert payload["b_total"] >= 1
    # rulebook 已登记 oath-line：只含强制词的 B 行按「人工评审」兜住，但必须进 oath 单列，
    # 不许静默沉进 covered 里算完事
    assert any(B_LINE[:8] in item["text"] for item in payload["oath"]), payload["oath"]
    assert payload["uncovered"] == [], payload["uncovered"]
    # 抹掉 oath-line 登记，同一行必须掉回未兜住、strict 判红：
    # 兜住是 rulebook 给的，不是代码惯着的
    rb = repo / "keepfit/skills/keep-fit/references/rulebook.md"
    kept = [line for line in rb.read_text(encoding="utf-8").splitlines() if "oath-line" not in line]
    rb.write_text("\n".join(kept) + "\n", encoding="utf-8")
    code, payload, out = _run(repo, "check", "--strict", "--json")
    assert code == 1, out
    assert any(B_LINE[:8] in item["text"] for item in payload["uncovered"]), payload["uncovered"]


def test_apply_dry_run_touches_nothing(repo):
    target = _target(repo, A_LINE[:8])
    code, payload, out = _run(repo, "apply", "--target", target, "--signoff", "human:tester",
                              "--ptr", "docs/method-pointers.md:1", "--json")
    assert code == 0, out
    assert payload["written"] is False
    assert payload["ledger_ready"]["sym"] == ">"
    assert _ledger_rows(repo) == []
    assert A_LINE in (repo / target.split(":")[0]).read_text(encoding="utf-8")


def test_apply_write_replaces_line_and_logs(repo):
    target = _target(repo, A_LINE[:8])
    code, payload, out = _run(repo, "apply", "--target", target, "--signoff", "human:tester",
                              "--ptr", "docs/method-pointers.md:1", "--json", "--write")
    assert code == 0, out
    assert payload["written"] is True
    body = (repo / target.split(":")[0]).read_text(encoding="utf-8")
    assert "> 规则正本：docs/method-pointers.md:1" in body
    assert A_LINE not in body
    rows = _ledger_rows(repo)
    assert len(rows) == 1
    assert "| > |" in rows[0] and "signoff:human:tester" in rows[0]


def test_apply_rejects_b_box(repo):
    target = _target(repo, B_LINE[:8])
    code, payload, out = _run(repo, "apply", "--target", target, "--signoff", "human:tester",
                              "--ptr", "docs/method-pointers.md:1", "--json", "--write")
    assert code == 2, out
    assert "B 箱" in payload["error"]
    assert _ledger_rows(repo) == []
    assert B_LINE in (repo / target.split(":")[0]).read_text(encoding="utf-8")


def test_apply_requires_ptr_for_a_box(repo):
    target = _target(repo, A_LINE[:8])
    code, payload, out = _run(repo, "apply", "--target", target, "--signoff", "human:tester",
                              "--json", "--write")
    assert code == 2, out
    assert "--ptr" in payload["error"]


def test_apply_whitelist_blocks_and_writes_intercept(repo):
    target = _target(repo, "version: 1.0.0")
    code, payload, out = _run(repo, "apply", "--target", target, "--signoff", "human:tester",
                              "--ptr", "docs/method-pointers.md:1", "--json", "--write")
    assert code == 4, out
    assert payload["blocked_by"]
    rows = _ledger_rows(repo)
    assert len(rows) == 1 and "| ! |" in rows[0]
    assert "version: 1.0.0" in (repo / target.split(":")[0]).read_text(encoding="utf-8")


def test_report_carries_boxes_ledger_and_sections(repo):
    target = _target(repo, A_LINE[:8])
    _run(repo, "apply", "--target", target, "--signoff", "human:tester",
         "--ptr", "docs/method-pointers.md:1", "--json", "--write")
    code, payload, out = _run(repo, "report", "--json")
    assert code == 0, out
    assert payload["schema"] == "kai-mode-keep-fit-report/1"
    assert set(payload["boxes"]) <= {"A", "B", "C", "undecided"}
    assert payload["ledger"]["counts"].get(">") == 1
    assert "## 五、收口行数" in payload["markdown"]


def test_baseline_payload_freezes_duplicates(repo):
    code, payload, out = _run(repo, "baseline", "--json", "--write")
    assert code == 0, out
    frozen = json.loads((repo / "manifests/keep-fit-baseline.json").read_text(encoding="utf-8"))
    assert frozen["schema"] == "kai-mode-keep-fit-baseline/1"
    assert frozen["scope"] == "install"
    assert frozen["allow"]
    assert any(len(item) and item.startswith("84ff") is False for item in frozen["allow"])
    again = _run(repo, "baseline", "--json", "--write")
    assert again[0] == 0
