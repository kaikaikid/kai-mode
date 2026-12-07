"""G2 output-contract CLI tests T01-T15. All mutations live in tmp_path only."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "output-contract.py"
CONTRACT = "## 输出契约（人读唯一家）\n\n正文 A。\n"
ENVELOPE = "## 信封规格（机读唯一家）\n\n正文 B。\n"
SUMMARY = "## 总结体例（总结唯一家）\n\n正文 C。\n"


def write(root: Path, rel: str, text: str):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    write(root, "roles/output-contract.md", CONTRACT)
    write(root, "roles/envelope-header.md", ENVELOPE)
    write(root, "roles/summary-convention.md", SUMMARY)
    write(root, "roles/summary-slots.json", "{}")
    write(root, "roles/output-routing.md", "正文已迁至 roles/output-contract.md\n")
    write(root, "core/skills/gold/references/output-contract.md", "正文已迁至 roles/output-contract.md\n")
    write(root, "core/skills/principles/SKILL.md", "---\nname: principles\n---\n\nP\n")
    write(root, "core/skills/gold/SKILL.md", "G\n")
    write(root, "roles/role-instructions/coordinator.md", "C\n")
    write(root, "roles/role-instructions/writer.md", "W\n")
    write(root, "scripts/rolelib.py", "R\n")
    write(root, "scripts/output-contract.py", "OLD_POINTER_RELS=('roles/output-routing.md',)\n")
    write(root, "AGENTS.md", "<!-- kai-role role_id=x -->\n" + ENVELOPE + CONTRACT + SUMMARY)
    write(root, "README.md", "readme\n")
    installed = tmp_path / "installed"
    shutil.copytree(root, installed)
    library = tmp_path / "library"
    agent = tmp_path / "agent"
    shared = tmp_path / "shared"
    write(shared, "README.md", "shared\n")
    write(library, "principles/SKILL.md", "<!-- kai-principles -->\n---\nname: library-copy\n---\n\nP\n")
    write(agent, "principles/SKILL.md", "---\nname: agent-copy\n---\n\nP\n")
    write(agent, "AGENTS.md", "<!-- kai-role role_id=agent-fixture -->\n" + ENVELOPE + CONTRACT + SUMMARY)
    return root, installed, library, agent, shared


def check(repo, *extra):
    root, installed, library, agent, shared = repo
    p = subprocess.run([
        sys.executable, str(SCRIPT), "check", "--repo", str(root),
        "--installed-copy", str(installed), "--library-root", str(library),
        "--agent-root", str(agent), "--shared-root", str(shared), "--json", *extra,
    ], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


def route(*args):
    p = subprocess.run([sys.executable, str(SCRIPT), "route", "--json", *args],
                       capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


def test_t01_unique_family_declaration(repo):
    assert check(repo)[0] == 0
    root = repo[0]
    write(root, "docs/extra.md", "本规范是机读唯一家\n")
    rc, report = check(repo)
    assert rc == 1 and any("second unique-family" in x for x in report["violations"])


def test_t02_retired_terms_and_allow_marker(repo):
    write(repo[0], "roles/retired.md", "L1 与 A0；V1.2 输出路由；载体八类；结论放末尾；>100行⇒HTML\n")
    assert check(repo)[0] == 1
    write(repo[0], "roles/retired.md", "L1 旧词 <!-- canon:allow-retired -->\n")
    assert check(repo)[0] == 0
    # Negative examples in the test directory must not self-trigger the gate.
    write(repo[0], "scripts/tests/test_output_contract.py", "L1 A0 V1.2 输出路由\n")
    assert check(repo)[0] == 0


def test_t02b_shared_live_text_is_scanned(repo):
    assert check(repo)[0] == 0
    write(repo[4], "output-ladder.md", "见 roles/output-routing.md；L1\n")
    rc, report = check(repo)
    assert rc == 1
    assert any("shared/output-ladder.md" in x for x in report["violations"])


def test_t01b_prompt_spec_pointer_is_not_a_second_declaration(repo):
    write(repo[0], "docs/prompt-spec.md", "三个已有唯一家：roles/output-contract.md、roles/envelope-header.md、roles/summary-convention.md\n")
    assert check(repo)[0] == 0


def test_t02c_glossary_org_levels_are_not_output_ladder(repo):
    write(repo[0], "GLOSSARY.md", "L1 组织层级，L2 部门层级。\n")
    assert check(repo)[0] == 0


def test_t01c_output_ladder_self_declaration_is_red(repo):
    write(repo[4], "output-ladder.md", "本规范是输出契约唯一家。\n")
    rc, report = check(repo)
    assert rc == 1
    assert any("shared/output-ladder.md" in x and "unique-family" in x for x in report["violations"])


def test_t02d_shared_history_and_touchset_are_not_live_scope(repo):
    for rel in (
        "output-contract-touchset-docs.txt",
        "pk-persona-stack-v32-vs-current-2026-11-13.md",
        "memory/input-restructure-2026-11-13.md",
    ):
        write(repo[4], rel, "历史任务提到 roles/output-routing.md\n")
    assert check(repo)[0] == 0
    # The same old path in TEAM.md is live output governance and must be red.
    write(repo[4], "TEAM.md", "见 roles/output-routing.md\n")
    rc, report = check(repo)
    assert rc == 1
    assert any("shared/TEAM.md" in x for x in report["violations"])


def test_t03_old_pointers(repo):
    assert check(repo)[0] == 0
    write(repo[0], "README.md", "见 roles/output-routing.md\n")
    assert check(repo)[0] == 0  # README is outside the output-pointer scope
    write(repo[0], "roles/live.md", "见 roles/output-routing.md\n")
    assert check(repo)[0] == 1
    write(repo[0], "roles/live.md", "现行规范\n")
    # Historical ADR lines explicitly marked retired are not live references.
    write(repo[0], "docs/adr/0041-output-contract.md", "旧指针 roles/output-routing.md <!-- canon:allow-retired -->\n")
    assert check(repo)[0] == 0
    (repo[0] / "roles/output-contract.md").unlink()
    assert check(repo)[0] == 1


def test_t04_block_fingerprints_and_duplicates(repo):
    rc, report = check(repo)
    assert rc == 0 and len(report["fingerprints"]) == 3
    agents = repo[0] / "AGENTS.md"
    agents.write_text(agents.read_text(encoding="utf-8") + ENVELOPE, encoding="utf-8")
    assert check(repo)[0] == 1
    agents.write_text("<!-- kai-role role_id=x -->\n" + ENVELOPE + CONTRACT + SUMMARY, encoding="utf-8")
    write(repo[0], "README.md", ENVELOPE)
    assert check(repo)[0] == 1


def test_t05_principles_copy_drift(repo):
    assert check(repo)[0] == 0
    write(repo[2], "principles/SKILL.md", "changed\n")
    rc, report = check(repo)
    assert rc == 1 and any("principles copy drift" in x for x in report["diffs"])


def test_t05b_explicit_library_requires_principles(repo):
    (repo[2] / "principles" / "SKILL.md").unlink()
    rc, report = check(repo)
    assert rc == 1
    assert "library:principles/SKILL.md" in report["missing"]


def test_t05c_principles_norm_preserves_non_generated_text(repo):
    source = repo[0] / "core/skills/principles/SKILL.md"
    original = source.read_text(encoding="utf-8")
    source.write_text(original + "name: body\nT \n", encoding="utf-8")
    assert check(repo)[0] == 1
    source.write_text(original, encoding="utf-8")
    write(repo[2], "principles/SKILL.md",
          "<!-- kai-principles -->\n---\nname: copy\n---\n\nP\nname: body\nT \n")
    rc, report = check(repo)
    assert rc == 1 and any("principles copy drift" in x for x in report["diffs"])


def test_t06_install_copy_drift(repo):
    assert check(repo)[0] == 0
    write(repo[1], "roles/envelope-header.md", "changed\n")
    rc, report = check(repo)
    assert rc == 1 and any("install drift" in x for x in report["diffs"])


def test_t07_new_contract_utf8_and_4096_bytes(repo):
    assert check(repo)[0] == 0
    write(repo[0], "roles/output-contract.md", CONTRACT + "x" * 5000)
    assert check(repo)[0] == 1


def test_t08_generated_agents_order_and_next_step(repo):
    assert check(repo)[0] == 0
    write(repo[0], "AGENTS.md", "<!-- kai-role role_id=x -->\n" + SUMMARY + ENVELOPE + CONTRACT)
    assert check(repo)[0] == 1
    write(repo[0], "AGENTS.md", "<!-- kai-role role_id=x -->\n" + ENVELOPE + CONTRACT + SUMMARY + "\n下一步规则\n")
    assert check(repo)[0] == 1


def test_t09_route_priority():
    rc, r = route("--interactive", "--static-page", "--dataset", "--quantitative")
    assert rc == 0 and r["carrier"] == "interactive-html" and r["delivery"] == "file"


def test_t10_101_lines_is_file_text_not_html():
    rc, r = route("--lines", "101")
    assert rc == 0 and r["carrier"] == "text" and r["delivery"] == "file"


def test_t11_static_page_and_governance_guards():
    rc, r = route("--static-page")
    assert rc == 0 and r["carrier"] == "static-html" and r["delivery"] == "file"
    assert any("no-script" in x and "no-network" in x for x in r["reasons"])
    rc, r = route("--governance", "--interactive")
    assert rc == 1 and r["blocked"] is True
    rc, r = route("--governance", "--dataset")
    assert rc == 1 and r["blocked"] is True


def test_t12_motion_requires_explicit_video():
    rc, r = route("--motion")
    assert rc == 2 and r["carrier"] is None
    rc, r = route("--motion", "--explicit-video")
    assert rc == 0 and r["carrier"] == "video" and r["delivery"] == "file"
    assert r["text_summary_required"] is True


def test_t13_table_threshold():
    rc, r = route("--items", "3", "--dimensions", "2")
    assert rc == 0 and r["carrier"] == "table"
    rc, r = route("--items", "2", "--dimensions", "2")
    assert rc == 0 and r["carrier"] == "text"


def test_t14_chart_diagram_and_default_text():
    rc, r = route("--quantitative")
    assert rc == 0 and r["carrier"] == "chart" and r["text_summary_required"]
    rc, r = route("--relations")
    assert rc == 0 and r["carrier"] == "diagram" and r["text_summary_required"]
    rc, r = route()
    assert rc == 0 and r["carrier"] == "text" and not r["text_summary_required"]


def test_t15_json_shape_and_bad_depth():
    rc, r = route()
    assert rc == 0 and {"depth", "carrier", "delivery", "reasons", "text_summary_required"} <= set(r)
    p = subprocess.run([sys.executable, str(SCRIPT), "route", "--depth", "D9", "--json"],
                       capture_output=True, text=True)
    assert p.returncode == 2


def test_t16_html_file_normal(tmp_path):
    html = tmp_path / "ok.html"
    html.write_text("<html><style>.a{background:url(data:image/png;base64,AAAA)}</style><body>ok</body></html>", encoding="utf-8")
    rc, r = route("--static-page", "--html-file", str(html))
    assert rc == 0 and r["html_violations"] == []


def test_t17_html_script_is_rejected(tmp_path):
    html = tmp_path / "bad.html"
    html.write_text("<html><script>alert(1)</script><body>x</body></html>", encoding="utf-8")
    rc, r = route("--static-page", "--html-file", str(html))
    assert rc == 1 and any("<script>" in x for x in r["html_violations"])


def test_t18_html_https_external_link_is_rejected(tmp_path):
    html = tmp_path / "bad.html"
    html.write_text('<html><a href="https://example.com">x</a></html>', encoding="utf-8")
    rc, r = route("--static-page", "--html-file", str(html))
    assert rc == 1 and any("non-data/local href" in x for x in r["html_violations"])


def test_t19_html_file_requires_static_page_and_valid_utf8(tmp_path):
    html = tmp_path / "ok.html"
    html.write_text("<html></html>", encoding="utf-8")
    rc, r = route("--html-file", str(html))
    assert rc == 2
    html.write_bytes(b"\xff\xfe\x00")
    rc, r = route("--static-page", "--html-file", str(html))
    assert rc == 2


@pytest.mark.parametrize("snippet,needle", [
    ('<a href="relative.html">x</a>', "href"),
    ('<img src="relative.png">', "src"),
    ('<button onclick="go()">x</button>', "onclick"),
    ('<iframe srcdoc="<b>x</b>"></iframe>', "srcdoc"),
    ('<object data="relative.bin"></object>', "data"),
    ('<meta http-equiv="refresh" content="0;url=x">', "refresh"),
])
def test_t20_html_resource_event_and_refresh_guards(tmp_path, snippet, needle):
    html = tmp_path / "bad.html"
    html.write_text("<html>" + snippet + "</html>", encoding="utf-8")
    rc, r = route("--static-page", "--html-file", str(html))
    assert rc == 1 and any(needle in x for x in r["html_violations"])


def test_t21_generated_file_does_not_mask_later_retired_file(repo):
    # The generated file is visited first; a later ordinary output file must
    # still be scanned (regression for stale `text` / early break).
    write(repo[0], "roles/later.md", "L1 旧口径\n")
    rc, report = check(repo)
    assert rc == 1
    assert any("roles/later.md" in x and "retired term" in x for x in report["violations"])


def test_t22_agent_root_block_order_and_duplicate(repo):
    assert check(repo)[0] == 0
    agent = repo[3]
    write(agent, "AGENTS.md", "<!-- kai-role role_id=agent-fixture -->\n" + SUMMARY + ENVELOPE + CONTRACT)
    rc, report = check(repo)
    assert rc == 1 and any("agent/AGENTS.md" in x and "order" in x for x in report["violations"])
    write(agent, "AGENTS.md", "<!-- kai-role role_id=agent-fixture -->\n" + ENVELOPE + CONTRACT + SUMMARY + ENVELOPE)
    rc, report = check(repo)
    assert rc == 1 and any("agent/AGENTS.md" in x and "times" in x for x in report["violations"])


def test_t23_tail_conflict_phrase_is_banned(repo):
    agent = repo[3]
    base = "<!-- kai-role role_id=agent-fixture -->\n" + ENVELOPE + CONTRACT + SUMMARY
    write(agent, "AGENTS.md", base + "\n总结后不得追加任何内容。\n俏皮话最后\n")
    rc, report = check(repo)
    assert rc == 1 and any("agent/AGENTS.md" in x and "俏皮话最后" in x for x in report["violations"])
    write(agent, "AGENTS.md", base + "\n俏皮语气放正文，总结后不追加\n")
    assert check(repo)[0] == 0
