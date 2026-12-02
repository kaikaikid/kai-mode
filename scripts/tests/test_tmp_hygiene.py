#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""临时产物卫生护栏（ADR-0045）。

背景：2026-12-02 盘根污染事故。board 测试用 ``tempfile.mkdtemp()`` 无清理建仓，
单次运行往系统 TEMP 泄漏 1816 个 ``fi-hook-test-*``；为绕开 pytest 临时目录
PermissionError 又手工把 TEMP 指到 ``D:\\kkpt*`` 短路径，D 盘根因此堆了 18 个
测试目录。

三条护栏：
1. 仓根 conftest.py 必须存在，且把 TEMP/TMP/TMPDIR 钉到仓**同级**的固定槽位
   ``.kai-mode-tmp/``（放仓内会污染根解析的祖先链）；
2. 任何测试里的 ``tempfile.mkdtemp`` 必须带 ``dir=``（不许落到系统 TEMP 或盘根）；
3. 任何测试里的 ``tempfile.mkdtemp`` 所在函数必须显式回收（rmtree / addCleanup /
   atexit），或改用带回收的封装。
"""
import ast
import os
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SKIP_DIRS = {".git", ".tmp", ".coding", "__pycache__", "node_modules",
             ".claude", ".worktrees", "worktrees"}
CLEANUP_MARKERS = ("rmtree", "addCleanup", "atexit", "TemporaryDirectory")


def _iter_test_files():
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name.startswith("test_") and name.endswith(".py"):
                yield os.path.join(dirpath, name)


def _is_mkdtemp(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Attribute) and func.attr == "mkdtemp")


def _call_src(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except AttributeError:  # py3.8 兜底
        return "mkdtemp(...)"


class TestTmpHygiene(unittest.TestCase):
    def test_conftest_pins_temp_outside_repo_chain(self):
        path = os.path.join(REPO_ROOT, "conftest.py")
        self.assertTrue(os.path.isfile(path), "仓根缺 conftest.py，临时区无约束")
        with open(path, encoding="utf-8") as f:
            src = f.read()
        self.assertIn("kai-mode-tmp", src, "conftest.py 未把临时区钉到固定槽位")
        self.assertIn("os.path.dirname(REPO_ROOT)", src,
                      "临时区必须落在仓同级（仓内会污染 resolve_root 的祖先链判断）")
        for key in ("TEMP", "TMP", "TMPDIR"):
            self.assertIn(key, src, "conftest.py 未设置 %s" % key)

    def test_mkdtemp_always_gets_explicit_dir(self):
        bad = []
        for path in _iter_test_files():
            with open(path, encoding="utf-8-sig") as f:
                tree = ast.parse(f.read(), filename=path)
            for node in ast.walk(tree):
                if not _is_mkdtemp(node):
                    continue
                if any(kw.arg == "dir" for kw in node.keywords):
                    continue
                bad.append("%s:%d %s"
                           % (os.path.relpath(path, REPO_ROOT).replace("\\", "/"),
                              node.lineno, _call_src(node)))
        self.assertEqual(bad, [], "mkdtemp 未指定 dir=（会落到系统 TEMP/盘根）：\n" + "\n".join(bad))

    def test_mkdtemp_is_paired_with_cleanup(self):
        bad = []
        for path in _iter_test_files():
            with open(path, encoding="utf-8-sig") as f:
                tree = ast.parse(f.read(), filename=path)
            for func in ast.walk(tree):
                if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                hits = [n for n in ast.walk(func) if _is_mkdtemp(n)]
                if not hits:
                    continue
                body = ast.unparse(func)
                if any(marker in body for marker in CLEANUP_MARKERS):
                    continue
                bad.append("%s:%d %s() 内 mkdtemp 无回收"
                           % (os.path.relpath(path, REPO_ROOT).replace("\\", "/"),
                              func.lineno, func.name))
        self.assertEqual(bad, [], "mkdtemp 未配对回收（rmtree/addCleanup/atexit）：\n" + "\n".join(bad))


if __name__ == "__main__":
    unittest.main(verbosity=2)
