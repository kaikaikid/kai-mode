"""R4: shared installation-equivalence module — red-green + deletion tests.

All mutations live in tmp_path only. The deletion tests prove the depth
claim: every consumer delegates to scripts/install_equivalence.py instead
of carrying its own normalization/exclude/compare rules.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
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


# ── principles normalization parity (was output-contract.norm_hash) ──────
def _old_norm_hash(text: str) -> str:
    import hashlib

    def _sha(t: str) -> str:
        return hashlib.sha256(t.encode("utf-8")).hexdigest()

    gen = re.compile(r"<!--\s*kai-[^>]*-->")
    text = gen.sub("", text).strip()
    lines = []
    in_frontmatter = False
    for i, line in enumerate(text.splitlines()):
        if i == 0 and line.strip() == "---":
            in_frontmatter = True
            continue
        if in_frontmatter and line.strip() == "---":
            in_frontmatter = False
            continue
        if in_frontmatter and re.match(r"^name\s*:", line):
            continue
        lines.append(line.rstrip())
    return _sha("\n".join(lines).strip())


def test_principles_norm_matches_historical_logic():
    samples = [
        "---\nname: copy\nversion: 1.0.0\n---\n\n正文 A。\n",
        "<!-- kai-principles -->\n---\nname: 本地名\n---\n\n正文 B。  \n",
        "plain body",
        "---\nname: x\n---\n<!-- kai-a --><!-- kai-b -->\nT\n",
    ]
    for s in samples:
        assert ie.principles_norm_hash(s) == _old_norm_hash(s), s
    # Copies differing only by generation mark / local name are equal…
    a = "<!-- kai-principles -->\n---\nname: 甲\n---\n\n正文\n"
    b = "---\nname: 乙\n---\n\n正文\n"
    assert ie.principles_norm_hash(a) == ie.principles_norm_hash(b)
    # …but a body change still counts.
    assert ie.principles_norm_hash(a) != ie.principles_norm_hash("正文改了\n")


def test_principles_norm_ignores_crlf_and_trailing_ws(tmp_path):
    p = tmp_path / "p.md"
    p.write_bytes("---\nname: n\n---\n\nT\n".encode())
    lf = ie.principles_norm_hash(p.read_text(encoding="utf-8"))
    crlf = ie.principles_norm_hash("---\r\nname: n\r\n---\r\n\r\nT\r\n")
    assert lf == crlf


# ── magpie strip parity ───────────────────────────────────────────────────
def test_strip_generated_matches_historical_logic():
    body = ("---\nname: 中文名\n---\n<!-- 本文件由 build-skills-zh.py 生成，改它没用 -->\n正文\n")
    assert ie.strip_generated_copy(body) == "\n".join(
        l for l in body.splitlines()
        if "build-skills-zh.py" not in l and not l.startswith("name: "))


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
