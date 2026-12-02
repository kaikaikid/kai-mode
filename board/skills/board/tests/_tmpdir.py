# -*- coding: utf-8 -*-
"""board 测试的临时区入口（ADR-0045）。

why：2026-12-02 事故——本目录测试直接 ``tempfile.mkdtemp()``，落在系统 TEMP
（本机 TEMP 指到 D 盘）且无回收，单次运行泄漏 1816 个 ``fi-hook-test-*``；为绕开
pytest 临时目录 PermissionError 又手工把 TEMP 改到盘根短路径，把 D 盘根也弄脏了。

规则：所有测试临时目录一律落到仓同级 ``.kai-mode-tmp/board-tests-<pid>/``
（仓外，祖祖先链无仓库 marker，不会干扰 resolve_root），进程退出回收。
"""
import atexit
import os
import shutil
import tempfile

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.abspath(os.path.join(SKILL_ROOT, "..", "..", ".."))
RUN_TMP = os.path.join(os.path.dirname(REPO_ROOT), ".kai-mode-tmp",
                       "board-tests-%d" % os.getpid())
_CREATED = []


def mktmp(prefix: str = "t-") -> str:
    os.makedirs(RUN_TMP, exist_ok=True)
    d = tempfile.mkdtemp(prefix=prefix, dir=RUN_TMP)
    _CREATED.append(d)
    return d


def cleanup_all() -> None:
    while _CREATED:
        shutil.rmtree(_CREATED.pop(), ignore_errors=True)
    shutil.rmtree(RUN_TMP, ignore_errors=True)


atexit.register(cleanup_all)