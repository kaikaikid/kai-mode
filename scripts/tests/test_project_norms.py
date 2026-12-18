"""项目侧 agent 规范三件：票源／分诊标签／领域文档。

路径沿用上游方法的读取契约（`docs/agents/*.md`），内容由配置实例派生。
测例断四件事：① 占位被填干净；② 没答的仓名肉眼可见「待定」，不悄悄变默认；
③ 平台 none 时如实写「未接」，不冒充 GitHub；④ 已有文件不被重跑覆盖。
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
TBD = "待定"

LAYOUT = json.loads((REPO / "manifests" / "package-layout.json").read_text(encoding="utf-8"))
NORM_FILES = LAYOUT["project_scaffold"]["norms"]["files"]


def _load_init():
    p = REPO / "scripts" / "init-project.py"
    spec = importlib.util.spec_from_file_location("_kai_init_project_norms", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ip = _load_init()


@pytest.fixture()
def proj(tmp_path):
    for src_rel in NORM_FILES:
        dst = tmp_path / src_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((REPO / src_rel).read_text(encoding="utf-8"), encoding="utf-8")
    return tmp_path


def _render(proj, ans):
    mp = pytest.MonkeyPatch()
    mp.setattr(ip, "ROOT", str(proj))
    try:
        out = ip.gen_norms(str(proj), ans, LAYOUT)
        texts = {}
        for dst_rel in NORM_FILES.values():
            p = proj / dst_rel
            texts[dst_rel] = p.read_text(encoding="utf-8") if p.is_file() else ""
        return out, texts
    finally:
        mp.undo()


def test_render_fills_every_placeholder(proj):
    ans = {
        "project": "塔项目", "ticket_source": "github", "repo_slug": "owner/dev",
        "adr_dir": "docs/adr", "rules_dir": ".ai/rules", "handoff_dir": "handoff",
    }
    out, texts = _render(proj, ans)
    assert set(out) == set(NORM_FILES.values())
    for dst_rel, text in texts.items():
        assert "{{" not in text and "}}" not in text, f"{dst_rel} 有没填的占位"
    assert "owner/dev" in texts["docs/agents/issue-tracker.md"]
    assert "docs/adr" in texts["docs/agents/domain.md"]
    assert ".ai/rules" in texts["docs/agents/domain.md"]


def test_pending_repo_is_visible(proj):
    """没答的仓名必须肉眼可见「待定」，不能悄悄变成默认值。"""
    _, texts = _render(proj, {"project": "p", "ticket_source": "github"})
    assert TBD in texts["docs/agents/issue-tracker.md"]


def test_none_platform_says_local_not_github(proj):
    """票源 none：规范件写本地交接面，不冒充已接 GitHub。"""
    _, texts = _render(proj, {"project": "p", "ticket_source": "none",
                              "handoff_dir": "交接"})
    issue = texts["docs/agents/issue-tracker.md"]
    assert "未接（platform=none）" in issue
    assert "交接/60-board/" in issue


def test_existing_file_is_not_overwritten(proj):
    d = proj / "docs" / "agents"
    d.mkdir(parents=True)
    (d / "domain.md").write_text("我自己改过的领域约定\n", encoding="utf-8")
    out, texts = _render(proj, {"project": "p", "ticket_source": "github", "repo_slug": "o/r"})
    assert "docs/agents/domain.md" not in out
    assert texts["docs/agents/domain.md"] == "我自己改过的领域约定\n"


def test_layout_points_at_existing_templates():
    assert NORM_FILES, "清单里 norms.files 不能为空"
    for src_rel, dst_rel in NORM_FILES.items():
        assert (REPO / src_rel).is_file(), src_rel
        assert dst_rel.startswith("docs/agents/"), dst_rel
