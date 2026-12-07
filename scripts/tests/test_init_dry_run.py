"""init-project.py 的预演契约：``--dry-run`` 只打印，目标仓一个字节都不许动。

v8 之后「装角色件」这一步已经消失（提示词现读现拼），实例初始化里唯一还会碰盘的
只剩 config 与骨架件生成，所以预演必须被锁死：一旦 dry-run 偷偷写盘，
就是拿别人的仓库当试验田。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

_ANSWERS = {
    "project": "dryrun-proj",
    "ticket_source": "local",
    "repo_slug": "",
    "push_policy": "workspace-local",
}


def _run(target: Path, answers: Path, *extra: str):
    return subprocess.run(
        [sys.executable, str(REPO / "scripts" / "init-project.py"),
         "--repo", str(target), "--answers", str(answers), *extra],
        capture_output=True, text=True, encoding="utf-8", errors="replace")


def test_init_project_dry_run_writes_nothing(tmp_path: Path):
    target = tmp_path / "target"
    target.mkdir()
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps(_ANSWERS, ensure_ascii=False), encoding="utf-8")

    p = _run(target, answers, "--dry-run")

    assert p.returncode == 0, (p.stdout, p.stderr)
    assert "（dry-run，未写盘）" in p.stdout, p.stdout[-400:]
    assert list(target.iterdir()) == [], "dry-run 往目标仓写了东西"


def test_init_project_dry_run_reports_before_it_would_write(tmp_path: Path):
    """预演不是空跑：关键取值必须打印出来，否则预演没有验收价值。"""
    target = tmp_path / "target"
    target.mkdir()
    answers = tmp_path / "answers.json"
    answers.write_text(json.dumps(_ANSWERS, ensure_ascii=False), encoding="utf-8")

    p = _run(target, answers, "--dry-run")

    assert p.returncode == 0, (p.stdout, p.stderr)
    for key in ("== 关键取值 ==", "project = dryrun-proj", "push_policy ="):
        assert key in p.stdout, f"预演缺「{key}」"
