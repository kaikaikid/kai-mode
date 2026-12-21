# -*- coding: utf-8 -*-
"""doctor 分域结构的守卫：注册表完整、判据不回流薄壳、域模块无孤儿无重名。

doctor 已由单文件拆成 `scripts/doctorlib/`（7 个域 + common + __init__ 注册表），
`scripts/doctor.py` 只做编排。行为正确性由 test_doctor.py 用子进程守着；
这里守结构：加项漏登记、判据写回薄壳、两域重名互相覆盖，都会在这里先红。
"""

from __future__ import annotations

import ast
import importlib
import inspect
import re
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent
DOCTOR = SCRIPTS / "doctor.py"
PKG = SCRIPTS / "doctorlib"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import doctorlib  # noqa: E402

# 顺序即 doctor 的输出顺序：这串是契约，改动必须在 CHANGELOG 里说明
EXPECTED_IDS = [
    "registry-file",
    "registry-fields",
    "plugin-manifest",
    "skill-frontmatter",
    "frontmatter-yaml",
    "skill-bindings",
    "unregistered-skill",
    "missing-skill-path",
    "machine-path",
    "broken-link",
    "pointer-targets",
    "tracked-cache",
    "gitattributes-bat",
    "install-set-match",
    "version-in-readme",
    "skill-tests",
    "install-sync",
    "install-profiles",
    "install-receipt",
    "package-layout",
    "config-instance",
    "payload-refs",
    "decoupling-gate",
    "project-aliases",
    "role-person-candidates",
    "profiles",
    "core-protocol",
    "role-instructions",
    "workflows",
    "route-integrity",
    "host-neutral",
    "dispatch-preset",
    "role-boundary",
    "role-registry",
    "landing-compare",
    "openbot-projection",
    "spec-shared",
    "output-contract",
    "summary-derived",
    "slot-binding",
    "emoji-derived",
    "memory-quality",
    "handoff-slots",
    "board-reconcile",
    "trails-integrity",
    "coordination-ledger",
    "git-hooks",
    "sync-alignment",
    "governance-registry",
    "capability-registry",
    "goals",
    "goals-ledger",
    "governance-assets",
    "rule-conflict",
    "agents-load-audit",
    "skill-spec",
    "command-surface",
    "canon-dup",
    "naming-vocabulary",
    "kai-team-align",
    "openbot-zero-copy",
    "payload-budget",
    "fork-drift",
    "adr-index",
    "keep-fit-ratchet",
    "structure-page",
    "host-root-links",
    "ui-single-source",
    "ui-legacy-palette",
    "ui-dangling-tokens",
    "ui-scale",
    "ui-registry",
    "board-tokens-sync",
    "diagram-contrast",
    "fact-sync",
]

DOMAIN_FILES = sorted(p.name for p in PKG.glob("checks_*.py"))


def _module_names(path: Path) -> list:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]


def test_registry_ids_and_order_are_locked():
    """期望项一个不少、顺序不变：漏登记或挪位置都在这里红。"""
    ids = [cid for cid, _t, _f in doctorlib.CHECKS]
    assert ids == EXPECTED_IDS
    assert len(ids) == len(set(ids)), "检查 id 有重复"


def test_every_check_has_title_and_is_callable():
    """每项都有标题，且能吃 (root, ms) 两个位置参数——run_checks 的调用口径。"""
    for cid, title, fn in doctorlib.CHECKS:
        assert title and title.strip(), f"{cid} 缺标题"
        assert callable(fn), f"{cid} 不是函数"
        params = [
            p for p in inspect.signature(fn).parameters.values()
            if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
        ]
        assert len(params) >= 2, f"{cid} 签名不是 (root, ms)"


def test_check_ids_are_kebab_case():
    for cid, _t, _f in doctorlib.CHECKS:
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", cid), f"{cid} 不是 kebab-case"


def test_no_orphan_check_functions():
    """域文件里定义的 chk_* 必须都在注册表里（写了却忘了登记＝白写）。"""
    defined = set()
    for name in DOMAIN_FILES:
        defined |= {f for f in _module_names(PKG / name) if f.startswith("chk_")}
    registered = {fn.__name__ for _c, _t, fn in doctorlib.CHECKS}
    assert defined == registered, f"未登记：{sorted(defined - registered)}；登记但无定义：{sorted(registered - defined)}"


def test_no_cross_domain_duplicate_check_names():
    """两个域文件不许定义同名 chk_*：后注册的会悄悄盖掉前一个。"""
    seen = {}
    for name in DOMAIN_FILES:
        for f in _module_names(PKG / name):
            if not f.startswith("chk_"):
                continue
            assert f not in seen, f"{f} 同时在 {seen[f]} 与 {name}"
            seen[f] = name


def test_doctor_shell_defines_no_checks():
    """判据不许回流薄壳：doctor.py 顶层只该有 main。"""
    funcs = _module_names(DOCTOR)
    assert funcs == ["main"], f"薄壳里出现了别的顶层函数：{funcs}"


def test_shell_imports_registry_from_package():
    """薄壳的注册表只从包里来，不自己抄一份。"""
    src = DOCTOR.read_text(encoding="utf-8")
    assert "from doctorlib import CHECKS" in src
    assert "CHECKS = (" not in src, "薄壳里又抄了一份注册表"


@pytest.mark.parametrize("name", [n[:-3] for n in DOMAIN_FILES] + ["common"])
def test_domain_modules_import_independently(name):
    """每个域模块都能单独导入（彼此不循环依赖）。"""
    mod = importlib.import_module(f"doctorlib.{name}")
    assert mod is not None


def test_common_owns_no_checks():
    """common 是公共件，不许藏判据。"""
    assert not [f for f in _module_names(PKG / "common.py") if f.startswith("chk_")]
