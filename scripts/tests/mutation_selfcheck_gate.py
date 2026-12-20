"""第六轮终审自检：把 coordination_gate 的关键分支逐个改坏（变异），确认测试全杀。

重点核对：
- G02 双星分支改裸匹配（废掉结构前缀证明）
- G13 删 schema 校验
- G14 删 entries 列表校验
- G15 不可读账本静默跳过（fail-open）
- G18 _literal_overlap 删单向
- 本轮新根子修法：prefix 含通配段即拒（A5）——变异成「prefix 通配段也允许判覆盖」；
  单文件分支变异成「不要求 reg 不含 **」与「不要求任务末段带扩展名形状」。

探针相关变异已整体删除（探针采样是错误思路，正本已不再有探针）。
跑法：python scripts/tests/mutation_selfcheck_gate.py
（本脚本不进 pytest 常规集：它只做自检报告，不改任何正本文件）。
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "engine") not in sys.path:
    sys.path.insert(0, str(REPO / "engine"))

from coding import coordination_gate as gate  # noqa: E402

TESTS = REPO / "engine" / "tests" / "test_coordination_gate.py"


def run_pytest() -> tuple[int, str]:
    import pytest

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = pytest.main(["-q", "-x", "--no-header", "-p", "no:cacheprovider", str(TESTS)])
    return rc, buf.getvalue()


def snapshot() -> dict:
    return {
        "covered": gate._covered_by,
        "subtree": gate._subtree_covered,
        "single": gate._single_file_proven,
        "literal": gate._literal_overlap,
        "load": gate.load_ledger,
        "ext_tail": gate._extension_tail,
        "task_shape": gate._task_file_shape,
    }


def restore(snap: dict) -> None:
    gate._covered_by = snap["covered"]
    gate._subtree_covered = snap["subtree"]
    gate._single_file_proven = snap["single"]
    gate._literal_overlap = snap["literal"]
    gate.load_ledger = snap["load"]
    gate._extension_tail = snap["ext_tail"]
    gate._task_file_shape = snap["task_shape"]


# --- 各变异：把实现改坏 ---------------------------------------------------


def m_g02_double_star_bare_match():
    """双星分支改裸匹配：直接用 _glob_covers(e, t) 顶掉结构前缀证明。"""
    orig = gate._covered_by

    def bad(task_item, entry_item):
        t = gate._norm_touch(task_item)
        e = gate._norm_touch(entry_item)
        if not t or not e:
            return t == e
        if gate._has_wild(e) and gate._trailing_doublestar(e) and not gate._has_wild(t):
            return gate._glob_covers(e, t)  # 废掉结构证明
        return orig(task_item, entry_item)

    gate._covered_by = bad


def m_g13_drop_schema_check():
    """删 schema 校验（含不可读静默）。"""
    def bad(path):
        if not path.exists():
            return None, None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None, None
        if not isinstance(data, dict):
            return None, None
        if not isinstance(data.get("entries"), list):
            return data, None
        return data, None

    gate.load_ledger = bad


def m_g14_drop_entries_list_check():
    """删 entries 列表校验：entries 不是列表也放行。"""
    orig = gate.load_ledger

    def bad(path):
        data, err = orig(path)
        if err and "entries list" in err:
            return {"schema": gate.SCHEMA, "entries": []}, None
        return data, err

    gate.load_ledger = bad


def m_g15_unreadable_ledger_skips():
    """在位但不可读 → 静默跳过（fail-open，正是 V6 要防的）。"""
    orig = gate.load_ledger

    def bad(path):
        data, err = orig(path)
        if err:
            return None, None
        return data, err

    gate.load_ledger = bad


def m_g18_literal_overlap_one_way():
    """_literal_overlap 删掉一个方向（只留 x 是 y 子路径）。"""
    gate._literal_overlap = lambda x, y: x.startswith(y + "/")


def m_prefix_wildcard_allowed():
    """A5 原始形态：prefix 含通配段也允许判覆盖（只要整串 glob 匹配）。"""
    def bad(reg, t):
        pat = gate._segments(reg)
        if not pat or pat[-1] != "**":
            return False
        return gate._glob_covers(reg, t)

    gate._subtree_covered = bad


def m_single_file_allows_doublestar():
    """单文件分支不要求 reg 不含 `**`（scripts/**/*.py × scripts/a.py 会放行）。"""
    orig = gate._single_file_proven

    def bad(reg, t):
        if "**" in reg and gate._glob_covers(reg, t):
            return True
        return orig(reg, t)

    gate._single_file_proven = bad


def m_single_file_skips_task_extension():
    """单文件分支不要求任务末段带扩展名形状（裸目录会被当单文件放行）。"""
    gate._task_file_shape = lambda seg: ".py"


def m_tail_any_literal():
    """扩展名尾巴退回「任意字面尾巴」（缺陷 A4 原始形态：*v2、*.0 会放行）。"""
    gate._extension_tail = lambda seg: gate._literal_tail(seg) or "x"


MUTANTS = [
    ("G02 双星分支改裸匹配", m_g02_double_star_bare_match),
    ("G13 删 schema 校验（含不可读静默）", m_g13_drop_schema_check),
    ("G14 删 entries 列表校验", m_g14_drop_entries_list_check),
    ("G15 不可读账本静默跳过", m_g15_unreadable_ledger_skips),
    ("G18 字面重叠删单向", m_g18_literal_overlap_one_way),
    ("A5 prefix 含通配段也判覆盖", m_prefix_wildcard_allowed),
    ("单文件分支允许 reg 含 **", m_single_file_allows_doublestar),
    ("单文件分支不要求任务末段扩展名", m_single_file_skips_task_extension),
    ("扩展名尾巴退回任意字面尾巴", m_tail_any_literal),
]


def main() -> int:
    base_snap = snapshot()
    rc, _ = run_pytest()
    if rc != 0:
        print("基线测试本身未全绿，变异自检无意义")
        return 2
    killed, alive = [], []
    for name, mutate in MUTANTS:
        restore(base_snap)
        mutate()
        rc, _ = run_pytest()
        (killed if rc != 0 else alive).append(name)
    restore(base_snap)
    print(f"变异总数 {len(MUTANTS)}｜杀 {len(killed)}｜活 {len(alive)}")
    for name in killed:
        print(f"  [杀] {name}")
    for name in alive:
        print(f"  [活] {name}")
    return 0 if not alive else 1


if __name__ == "__main__":
    raise SystemExit(main())
