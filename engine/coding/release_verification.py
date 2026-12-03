"""Release verification seam (R11).

Thin, injectable adapter around ``scripts/local-release-gate.py``. G2 asks this
module for a receipt bound to the repo HEAD; the CLI script keeps its own
output contract. Missing deployment config is a non-blocking 'not_applicable'
so existing projects and the speed-run G2 lane do not change behavior.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

GATE_REL = ("scripts", "local-release-gate.py")
CONFIG_REL = (".coding", "local-deploy.json")

Runner = Callable[[list[str], Path], dict[str, Any]]


def _default_runner(argv: list[str], cwd: Path) -> dict[str, Any]:
    p = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return {"rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr}


def verify(repo: Path | str, *, runner: Runner | None = None,
           kai_mode_root: Path | str | None = None) -> dict[str, Any]:
    """Return a receipt: pass / block / not_applicable. Never raises for gate failures."""
    repo = Path(repo)
    gate_root = Path(kai_mode_root) if kai_mode_root else Path(__file__).resolve().parents[2]
    script = gate_root.joinpath(*GATE_REL)
    cfg = repo.joinpath(*CONFIG_REL)
    if not cfg.is_file():
        return {"decision": "not_applicable", "reason": "no local-deploy config",
                "repo": str(repo), "config": str(cfg)}
    if not script.is_file():
        return {"decision": "block", "reason": "release gate script missing",
                "repo": str(repo), "config": str(cfg), "gate": str(script)}
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    head_sha = head.stdout.strip() if head.returncode == 0 else ""
    run = runner or _default_runner
    raw = run([sys.executable, str(script), "--repo", str(repo), "--target", "local"], repo)
    return {
        "decision": "pass" if raw.get("rc") == 0 else "block",
        "repo": str(repo),
        "head": head_sha,
        "config": str(cfg),
        "gate": str(script),
        "rc": raw.get("rc"),
        "stdout": raw.get("stdout", ""),
        "stderr": raw.get("stderr", ""),
    }
