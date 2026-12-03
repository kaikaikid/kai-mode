"""R4: shared installation-equivalence module — red-green + deletion tests.

All mutations live in tmp_path only. The deletion tests prove the depth
claim: every consumer delegates to scripts/install_equivalence.py instead
of carrying its own normalization/exclude/compare rules.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[2]
SCRIPTS = WORKTREE / "scripts"
REPO = Path(os.environ.get("KAI_MODE_REPO", WORKTREE)).resolve()

sys.path.insert(0, str(SCRIPTS))
import install_equivalence as ie  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# ── principles normalization ──────────────────────────────────────────────
def test_principles_norm_ignores_only_generated_line_and_frontmatter_name():
    # Copies differing only by a whole generator-comment line / local name are equal…
    a = "<!-- kai-principles -->\n---\nname: 甲\n---\n\n正文\n"
    b = "---\nname: 乙\n---\n\n正文\n"
    assert ie.principles_norm_hash(a) == ie.principles_norm_hash(b)
    # …but a body change still counts.
    assert ie.principles_norm_hash(a) != ie.principles_norm_hash("正文改了\n")


def test_principles_norm_preserves_structure_body_name_and_whitespace():
    base = "---\nname: source\n---\n\nname: body\nT\n"
    assert ie.principles_norm_hash(base) != ie.principles_norm_hash("name: source\n\nname: body\nT\n")
    assert ie.principles_norm_hash(base) != ie.principles_norm_hash(base.replace("name: body", "name: changed"))
    assert ie.principles_norm_hash(base) != ie.principles_norm_hash(base.replace("T\n", "T \n"))
    assert ie.principles_norm_hash(base) != ie.principles_norm_hash(base.replace("\n\n", "\n"))


def test_principles_norm_ignores_only_exact_generator_comment_lines():
    base = "---\nname: n\n---\nT\n"
    assert ie.principles_norm_hash(base) == ie.principles_norm_hash("<!-- kai-principles -->\n" + base)
    assert ie.principles_norm_hash(base) != ie.principles_norm_hash("prefix <!-- kai-principles -->\n" + base)
    assert ie.principles_norm_hash(base) != ie.principles_norm_hash("<!-- kai-principles --> suffix\n" + base)


def test_principles_norm_ignores_crlf_not_trailing_ws(tmp_path):
    p = tmp_path / "p.md"
    p.write_bytes("---\nname: n\n---\n\nT\n".encode())
    lf = ie.principles_norm_hash(p.read_text(encoding="utf-8"))
    crlf = ie.principles_norm_hash("---\r\nname: n\r\n---\r\n\r\nT\r\n")
    assert lf == crlf
    assert lf != ie.principles_norm_hash("---\r\nname: n\r\n---\r\n\r\nT \r\n")


def test_principles_norm_preserves_trailing_newline():
    assert ie.principles_norm_hash("T\n") != ie.principles_norm_hash("T")
    assert ie.principles_norm_hash("T\r\n") == ie.principles_norm_hash("T\n")


# ── magpie strip parity ───────────────────────────────────────────────────
def test_strip_generated_preserves_structure_body_name_and_whitespace():
    body = ("---\nname: 中文名\n---\n<!-- 本文件由 build-skills-zh.py 生成，改它没用 -->\n"
            "name: 正文名\n正文  \n")
    normalized = ie.strip_generated_copy(body)
    assert normalized == "---\n---\nname: 正文名\n正文  \n"
    assert ie.strip_generated_copy(body.replace("正文  ", "正文 ")) != normalized
    assert ie.strip_generated_copy(body.replace("\n---\n", "\n\n")) != normalized
    assert ie.strip_generated_copy("T\r\n") == "T\n"
    assert ie.strip_generated_copy("T") == "T"
    prose = body.replace("<!-- 本文件由 build-skills-zh.py 生成，改它没用 -->",
                         "本文件由 build-skills-zh.py 生成，改它没用")
    assert ie.strip_generated_copy(prose).startswith("---\n---\n本文件由")


# ── payload surface ───────────────────────────────────────────────────────
@pytest.fixture()
def tree(tmp_path):
    root = tmp_path / "skill"
    root.mkdir()
    (root / "SKILL.md").write_text("s", encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "t.py").write_text("t", encoding="utf-8")
    (root / "__pycache__").mkdir()
    (root / "__pycache__" / "c.pyc").write_bytes(b"\x00")
    (root / "x.pyo").write_bytes(b"\x00")
    (root / "keep.py").write_text("k", encoding="utf-8")
    return root


def test_payload_files_excludes_dev_surface(tree):
    files = ie.payload_files(str(tree), ie.payload_rules_for_root(str(tree)))
    assert sorted(files) == ["SKILL.md", "keep.py"]


def test_payload_rules_read_manifest_host_payload(tmp_path):
    man = tmp_path / "manifests"
    man.mkdir()
    (man / "package-layout.json").write_text(json.dumps(
        {"host_payload": {"exclude_dirs": ["tests"], "exclude_suffixes": [".tmp"]}}),
        encoding="utf-8")
    rules = ie.payload_rules_for_root(str(tmp_path))
    assert rules == {"exclude_dirs": ("tests",), "exclude_suffixes": (".tmp",)}


def test_compare_file_maps_names_all_three_diffs(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    (a / "same.md").write_text("x", encoding="utf-8")
    (b / "same.md").write_text("x", encoding="utf-8")
    (a / "chg.md").write_text("1", encoding="utf-8")
    (b / "chg.md").write_text("2", encoding="utf-8")
    (a / "gone.md").write_text("g", encoding="utf-8")
    (b / "new.md").write_text("n", encoding="utf-8")
    ma = ie.payload_files(str(a), {"exclude_dirs": (), "exclude_suffixes": ()})
    mb = ie.payload_files(str(b), {"exclude_dirs": (), "exclude_suffixes": ()})
    assert ie.compare_file_maps(ma, mb) == (["chg.md"], ["gone.md"], ["new.md"])


def test_plugin_digest_stable_across_line_endings(tmp_path):
    plug = tmp_path / "plug"
    plug.mkdir()
    (plug / "SKILL.md").write_bytes(b"a\nb\n")
    lf = ie.plugin_digest_for_dir(str(plug))
    (plug / "SKILL.md").write_bytes(b"a\r\nb\r\n")
    assert ie.plugin_digest_for_dir(str(plug)) == lf
    (plug / "SKILL.md").write_bytes(b"a\nCHANGED\n")
    assert ie.plugin_digest_for_dir(str(plug)) != lf


# ── deletion / wiring: consumers delegate, no second home ─────────────────
CONSUMERS = [
    SCRIPTS / "output-contract.py",
    WORKTREE / "core" / "skills" / "set-kai-mode" / "scripts" / "magpie-sync.py",
    SCRIPTS / "plugin-check.py",
    SCRIPTS / "doctorlib" / "checks_skills.py",
]


@pytest.mark.parametrize("path", [str(p) for p in CONSUMERS])
def test_consumer_imports_shared_module(path):
    text = Path(path).read_text(encoding="utf-8")
    assert "install_equivalence" in text, f"{path} 不再引用共享 module（第二家回来了？）"


def test_output_contract_has_no_private_norm_regex():
    text = (SCRIPTS / "output-contract.py").read_text(encoding="utf-8")
    assert "GEN_MARK_RE" not in text
    oc = _load("_oc_deletion", SCRIPTS / "output-contract.py")
    sample = "<!-- kai-principles -->\n---\nname: n\n---\n\nT\n"
    assert oc.norm_hash(sample) == ie.principles_norm_hash(sample)


def test_magpie_sync_delegates(tmp_path):
    ms = _load("_ms_deletion",
               WORKTREE / "core" / "skills" / "set-kai-mode" / "scripts" / "magpie-sync.py")
    assert ms.ZH_MARKER == ie.ZH_MARKER
    assert ms.payload_rules(str(tmp_path)) == ie.payload_rules_for_root(str(tmp_path))
    body = "---\nname: x\n---\n<!-- build-skills-zh.py -->\nT\n"
    assert ms.strip_generated(body) == ie.strip_generated_copy(body)


def test_plugin_check_delegates(tmp_path):
    pc = _load("_pc_deletion", SCRIPTS / "plugin-check.py")
    plug = tmp_path / "plug"
    plug.mkdir()
    (plug / "SKILL.md").write_text("正文\n", encoding="utf-8")
    assert pc.plugin_digest(str(plug)) == ie.plugin_digest_for_dir(
        str(plug), pc.EXCLUDE_DIRS, pc.EXCLUDE_SUFFIXES)
    assert set(pc.EXCLUDE_DIRS) == set(ie.PAYLOAD_DEFAULT["exclude_dirs"])
