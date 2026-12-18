# -*- coding: utf-8 -*-
"""工作台样式静态扫描门禁（E2/#151）。

scan-style.mjs 规则：--wb-mint 不许复活、.wb-* 死类清零（wb-note-- 动态拼接白名单）、
:root 之外不许 rgba( 与 font-size 字面量。本测试两条：
  1. 真树扫描必须通过（exit 0）；
  2. 造违规的临时树必须判红（exit 非零且点名三类违规）——防扫描器恒真。
"""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCAN = ROOT / "src" / "workbench-astryx" / "scripts" / "scan-style.mjs"
WB_ROOT = ROOT / "src" / "workbench-astryx"

NODE = shutil.which("node")


def _run_scan(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [NODE, str(SCAN), str(root)],
        capture_output=True,
        text=True,
        timeout=60,
    )


@pytest.mark.skipif(NODE is None, reason="node 不可用")
def test_real_tree_passes():
    result = _run_scan(WB_ROOT)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "STYLE_SCAN_OK" in result.stdout
    assert "dead=0" in result.stdout


@pytest.mark.skipif(NODE is None, reason="node 不可用")
def test_violation_tree_is_red(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "global.css").write_text(
        ":root {\n"
        "  --wb-paper: #fff;\n"
        "  --wb-mint: var(--wb-paper);\n"
        "}\n"
        ".wb-dead-thing {\n"
        "  background: rgba(1, 2, 3, 0.5);\n"
        "  font-size: 19px;\n"
        "}\n",
        encoding="utf-8",
    )
    (src / "app.tsx").write_text("export const App = () => null;\n", encoding="utf-8")
    result = _run_scan(tmp_path)
    assert result.returncode != 0
    out = result.stdout + result.stderr
    assert "STYLE_SCAN_FAIL" in out
    assert "--wb-mint" in out
    assert "wb-dead-thing" in out
    assert "rgba(" in out
