"""cast-route 自测：映射与场景卡的完整性 + 薄封装不吃参数。

不出网、不调真实成员：只用 `--list`／`--dry-run` 两条不出门的路径。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SKILL_DIR.parents[2]  # R5：技能在 apps/skills/<名>，仓根在其上两级
ROUTE = SKILL_DIR / "scripts" / "route.py"
CONF = SKILL_DIR / "references" / "members.json"
SCENES_DIR = REPO_ROOT / "roles" / "scenes"
TASK_SUFFIX = ".task.md"
DOMAINS = ("warrior", "druid", "hunter", "paladin")
SCENES = ("plan", "check", "work", "review", "ask")


def _conf() -> dict:
    return json.loads(CONF.read_text(encoding="utf-8"))


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROUTE), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_frontmatter_name_matches_dir():
    head = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    assert "name: cast-route" in head


def test_installed_members_are_real_ids():
    conf = _conf()
    assert conf["installed"], "installed 不能为空"
    assert len(set(conf["installed"])) == len(conf["installed"])


def test_every_domain_routes_only_to_installed():
    conf = _conf()
    installed = set(conf["installed"])
    for domain in DOMAINS:
        spec = conf["domains"][domain]
        assert spec["members"], f"{domain} 没有成员"
        assert set(spec["members"]) <= installed, f"{domain} 路由到没装的成员"
        assert set(spec["scenes"]) <= set(SCENES)


def test_models_only_for_installed_members():
    conf = _conf()
    assert set(conf["models"]) <= set(conf["installed"])


def test_all_scene_cards_exist_and_are_not_empty():
    for scene in SCENES:
        card = SCENES_DIR / f"{scene}{TASK_SUFFIX}"
        assert card.is_file(), f"缺场景正文卡 {scene}"
        assert card.read_text(encoding="utf-8").strip(), f"场景正文卡 {scene} 是空的"


def test_metadata_cards_are_readable():
    """元数据卡是七张场景卡的正本；route 要能读到 call，check 走默认无卡。"""
    assert SCENES_DIR.is_dir(), f"缺目录 {SCENES_DIR}"
    meta_cards = sorted(p.stem for p in SCENES_DIR.glob("*.md") if not p.name.endswith(TASK_SUFFIX))
    assert meta_cards == ["ask", "design", "govern", "ops", "plan", "review", "work"], meta_cards
    head = (SCENES_DIR / "ask.md").read_text(encoding="utf-8").split("---")[1].strip().splitlines()[0]
    assert head.startswith("seq:"), f"元数据卡首键不是 seq：{head}"


def test_dry_run_points_at_task_card():
    r = _run("warrior", "work", ".", "补上边界", "--dry-run")
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data["card"].endswith(f"work{TASK_SUFFIX}"), data["card"]
    assert data["card_meta"].endswith("work.md"), data["card_meta"]


def test_list_prints_domains():
    r = _run("--list")
    assert r.returncode == 0, r.stderr
    for domain in DOMAINS:
        assert domain in r.stdout


def test_dry_run_picks_installed_member_and_card():
    conf = _conf()
    r = _run("warrior", "plan", ".", "把 add() 的边界补上", "--dry-run")
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data["member"] in conf["installed"]
    assert data["scene"] == "plan"
    assert Path(data["card"]).is_file()
    assert data["argv"][1].endswith("cast.py") or data["cast"].endswith("cast.py")


def test_unknown_domain_reports_three_cells():
    r = _run("wizard", "plan", ".", "x", "--dry-run")
    assert r.returncode == 1
    for cell in ("缺什么", "卡在哪一步", "要谁拍"):
        assert cell in r.stderr


def test_member_outside_installed_is_refused():
    r = _run("warrior", "plan", ".", "x", "--to", "gemini", "--dry-run")
    assert r.returncode == 1
    assert "不在已装名单" in r.stderr
