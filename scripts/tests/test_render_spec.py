"""R5: RenderSpec resolver — red-green + deletion tests.

All mutations live in tmp_path only. Deletion test: rendering must go
through resolve_render_spec — stub the resolver out and render_all must
break instead of silently re-deriving flags.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[2]
REPO = Path(os.environ.get("KAI_MODE_REPO", WORKTREE)).resolve()
SCRIPTS = WORKTREE / "scripts"
RENDER = SCRIPTS / "render-roles.py"


def _load_rolelib():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import rolelib
    return rolelib


rl = _load_rolelib()


@pytest.fixture()
def repo_copy(tmp_path):
    (tmp_path / "roles").mkdir()
    shutil.copytree(REPO / "roles" / "canon", tmp_path / "roles" / "canon")
    shutil.copytree(REPO / "roles" / "skins", tmp_path / "roles" / "skins")
    shutil.copytree(REPO / "roles" / "presets", tmp_path / "roles" / "presets")
    for name in ("input-contract.md", "output-contract.md", "envelope-header.md",
                 "summary-convention.md", "summary-slots.json"):
        shutil.copy2(REPO / "roles" / name, tmp_path / "roles" / name)
    (tmp_path / "adapters").mkdir()
    shutil.copy2(REPO / "adapters" / "role-hosts.json",
                 tmp_path / "adapters" / "role-hosts.json")
    return tmp_path


def _render_cli(root: Path, *args: str):
    return subprocess.run(
        [sys.executable, str(RENDER), "--root", str(root), *args],
        capture_output=True, text=True)


# ── red: illegal combinations fail loudly ─────────────────────────────────
def test_target_and_kind_are_mutually_exclusive():
    with pytest.raises(rl.RoleError, match="互斥"):
        rl.resolve_render_spec("claude", kind="specialist", target="nonbot")


def test_retired_kind_core_fails_loudly_not_empty():
    with pytest.raises(rl.RoleError, match="退役"):
        rl.resolve_render_spec("claude", kind="core")
    with pytest.raises(rl.RoleError, match="退役"):
        rl.render_all(REPO, "claude", "guild", kind="core")


def test_cli_rejects_target_plus_kind(repo_copy):
    p = _render_cli(repo_copy, "render", "--host", "claude",
                    "--target", "nonbot", "--kind", "specialist")
    assert p.returncode == 2
    assert "互斥" in (p.stderr or p.stdout)


def test_cli_rejects_kind_core(repo_copy):
    p = _render_cli(repo_copy, "render", "--host", "claude", "--kind", "core",
                    "--dry-run")
    assert p.returncode == 2
    assert "退役" in (p.stderr or p.stdout)


# ── green: bot / nonbot produce the correct role sets ─────────────────────
def test_bot_has_seven_personas_nonbot_has_four_contracts():
    bot = rl.resolve_render_spec("claude", target="bot")
    nonbot = rl.resolve_render_spec("claude", target="nonbot")
    assert bot.skin == "guild" and bot.contract_only is False
    assert nonbot.skin == "generic" and nonbot.contract_only is True
    assert set(bot.role_ids) == set(rl.DISPATCHABLE_IDS)
    assert set(nonbot.role_ids) == set(rl.dispatchable_for_target("nonbot")) == {
        "researcher", "architect", "engineer", "reviewer"}
    files = rl.render_with_spec(REPO, nonbot)
    assert set(files) == {f"{r}.md" for r in nonbot.role_ids}
    for text in files.values():
        assert "只做契约内的事" in text


def test_with_primary_adds_session_file_only_for_target():
    spec = rl.resolve_render_spec("claude", target="bot", with_primary=True)
    files = rl.render_with_spec(REPO, spec)
    assert "_primary.md" in files


def test_specialist_kind_renders_profiles():
    spec = rl.resolve_render_spec("claude", "guild", kind="specialist")
    files = rl.render_with_spec(REPO, spec)
    assert set(files) == {f"{r}.md" for r in rl.SPECIALIST_IDS}
    assert all("generated: kai-role-profile" in t for t in files.values())


# ── rendering consumes the spec only ──────────────────────────────────────
def test_render_uses_spec_role_ids_not_rederivation(monkeypatch):
    spec = rl.resolve_render_spec("claude", target="nonbot")
    # Even if the target mapping changes afterwards, an already-resolved
    # spec renders exactly what it resolved.
    monkeypatch.setattr(rl, "dispatchable_for_target", lambda t: ("writer",))
    files = rl.render_with_spec(REPO, spec)
    assert set(files) == {f"{r}.md" for r in
                          ("researcher", "architect", "engineer", "reviewer")}


def test_prompt_target_nonbot_uses_contract_projection(repo_copy):
    p = _render_cli(repo_copy, "prompt", "--target", "nonbot", "--role", "reviewer")
    assert p.returncode == 0, p.stderr
    assert p.stdout == rl.render_contract_prompt(repo_copy, "reviewer", "generic")


def test_prompt_target_pack_uses_target_role_set(repo_copy):
    p = _render_cli(repo_copy, "prompt", "--target", "nonbot", "--pack")
    assert p.returncode == 0, p.stderr
    assert p.stdout.count("<!-- role=") == 4
    assert "role=writer" not in p.stdout
    assert "## personality" not in p.stdout


def test_contracts_target_pack_uses_target_role_set(repo_copy):
    p = _render_cli(repo_copy, "contracts", "--target", "nonbot", "--pack")
    assert p.returncode == 0, p.stderr
    assert p.stdout.count("<!-- role=") == 4
    assert "role=writer" not in p.stdout
    assert "只做契约内的事" in p.stdout


def test_prompt_target_rejects_role_outside_target(repo_copy):
    p = _render_cli(repo_copy, "prompt", "--target", "nonbot", "--role", "writer")
    assert p.returncode == 2
    assert "writer" in (p.stderr or p.stdout)


def test_custom_spec_subset_renders_subset():
    spec = rl.RenderSpec(host="claude", skin="generic", contract_only=True,
                         role_ids=("reviewer",))
    files = rl.render_with_spec(REPO, spec)
    assert set(files) == {"reviewer.md"}


def test_deletion_render_all_goes_through_resolver(monkeypatch):
    def _boom(*a, **k):
        raise AssertionError("resolver bypassed")
    monkeypatch.setattr(rl, "resolve_render_spec", _boom)
    with pytest.raises(AssertionError, match="resolver bypassed"):
        rl.render_all(REPO, "claude", "guild")
    with pytest.raises(AssertionError, match="resolver bypassed"):
        rl.render_all(REPO, "claude", "guild", target="bot")
