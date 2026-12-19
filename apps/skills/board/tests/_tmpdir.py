# -*- coding: utf-8 -*-
"""board 测试的临时区入口（ADR-0045）。

why：2026-12-02 事故——本目录测试直接 ``tempfile.mkdtemp()``，落在系统 TEMP
（本机 TEMP 指到 D 盘）且无回收，单次运行泄漏 1816 个 ``fi-hook-test-*``；为绕开
pytest 临时目录 PermissionError 又手工把 TEMP 改到盘根短路径，把 D 盘根也弄脏了。

规则：所有测试临时目录一律落到仓同级 ``.kai-mode-tmp/board-tests-<pid>-<token>/``
（仓外，祖祖先链无仓库 marker，不会干扰 resolve_root），进程退出回收。
槽位名带随机 token：pid 会被系统复用，只用 pid 命名时新一轮会撞上上一轮没清干净的
旧槽位，整批用例在 setup 阶段集体 ERROR。
"""
import atexit
import os
import shutil
import tempfile
import time
import uuid

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.abspath(os.path.join(SKILL_ROOT, "..", "..", ".."))
RUN_TMP = os.path.join(os.path.dirname(REPO_ROOT), ".kai-mode-tmp",
                       "board-tests-%d-%s" % (os.getpid(), uuid.uuid4().hex[:8]))
_CREATED = []


def _rmtree_hard(path: str) -> None:
    """Windows 上句柄释放有延迟，单次 rmtree 常因占用静默失败。"""
    for _ in range(3):
        if not os.path.exists(path):
            return
        shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return
        time.sleep(0.15)


def mktmp(prefix: str = "t-") -> str:
    os.makedirs(RUN_TMP, exist_ok=True)
    d = tempfile.mkdtemp(prefix=prefix, dir=RUN_TMP)
    _CREATED.append(d)
    return d


def cleanup_all() -> None:
    while _CREATED:
        _rmtree_hard(_CREATED.pop())
    _rmtree_hard(RUN_TMP)


atexit.register(cleanup_all)