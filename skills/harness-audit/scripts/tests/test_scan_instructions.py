import importlib.util
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location(
    "scan_instructions",
    os.path.join(os.path.dirname(__file__), "..", "scan_instructions.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def test_flags_legacy_and_broken_path(tmp_path):
    root = str(tmp_path)
    _write(root, "CLAUDE.md",
           "# 入口\n\nIMPORTANT: 永远使用 `scripts/gone.py`。\n先写出你的推理过程。\n")
    _write(root, "AGENTS.md", "# 规矩\n\nIMPORTANT: 永远使用 `scripts/gone.py`。\n")
    targets = mod.iter_targets(root)
    findings = []
    for t in targets:
        f, _ = mod.scan_file(root, t)
        findings.extend(f)
    kinds = {f["kind"] for f in findings}
    assert "旧措辞候选" in kinds
    assert "失效路径候选" in kinds
    assert mod.duplicate_lines(root, targets), "双家复述应被检出"


def test_clean_file_no_candidates(tmp_path):
    root = str(tmp_path)
    _write(root, "scripts/ok.py", "print(1)\n")
    _write(root, "AGENTS.md", "# 规矩\n\n入口见 `scripts/ok.py`，细节住正本。\n")
    targets = mod.iter_targets(root)
    findings, _ = mod.scan_file(root, targets[0])
    assert findings == []
