# -*- coding: utf-8 -*-
"""gen-governance-registry.sha 行尾归一守卫：同一内容 LF/CRLF/CR 三种行尾同摘要。"""

import importlib.util
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SCRIPT = os.path.join(REPO, "scripts", "gen-governance-registry.py")


def _load():
    spec = importlib.util.spec_from_file_location("gen_governance_registry", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_sha_normalizes_line_endings(tmp_path):
    mod = _load()
    lf = tmp_path / "lf.md"
    crlf = tmp_path / "crlf.md"
    cr = tmp_path / "cr.md"
    lf.write_bytes(b"a\nb\nc\n")
    crlf.write_bytes(b"a\r\nb\r\nc\r\n")
    cr.write_bytes(b"a\rb\rc\r")
    assert mod.sha(str(lf)) == mod.sha(str(crlf)) == mod.sha(str(cr))


def test_sha_missing_file_is_none(tmp_path):
    mod = _load()
    assert mod.sha(str(tmp_path / "missing.md")) is None
