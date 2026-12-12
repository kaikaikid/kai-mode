# -*- coding: utf-8 -*-
"""仓根 pytest 引导：把本次运行的临时区钉死在仓**外**的固定槽位（ADR-0045）。

事故背景：2026-12-02 盘根污染——board 测试用 ``tempfile.mkdtemp()`` 无清理地建仓，
一次跑测试往系统 TEMP 甩了 1816 个目录；为绕开 pytest 临时目录 PermissionError 又
手工把 TEMP 指到盘根短路径，于是 D 盘根堆出 18 个测试目录。

规则：
1. 测试进程的 TEMP/TMP/TMPDIR 一律指向 ``<仓同级>/.kai-mode-tmp/pytest-<pid>``；
2. pytest 自己的 ``--basetemp`` 也指到该目录下；
3. 会话结束无论成败都整目录回收。

为什么不放仓内 ``.tmp/``：测试会在临时目录下造"假项目"，而仓库根解析
（``resolve_root``）靠祖先链上的 ``.git`` / 库标记定位；临时目录一旦落在仓内，
假项目的祖先链先撞上真仓库，根解析就会被误判为仓根。槽位放仓同级、与仓共享
父目录、祖祖先链上没有任何仓库 marker，既隔离又同盘（重命名快）。
"""
import atexit
import os
import shutil
import time
import uuid

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
TMP_ROOT = os.path.join(os.path.dirname(REPO_ROOT), ".kai-mode-tmp")
# 槽位名带 UUID：pid 会被系统复用，只用 pid 命名时新一轮会撞上上一轮没清干净的旧槽位
# （曾直接表现为 FileExistsError [WinError 183] 让整批用例在 setup 阶段集体 ERROR）。
RUN_TMP = os.path.join(TMP_ROOT, "pytest-%d-%s" % (os.getpid(), uuid.uuid4().hex[:8]))
# 陈旧槽位的年龄闸门：正常回收只需秒级，活过一天的一定是崩溃残留。
STALE_AGE_SEC = 24 * 3600
_SLOT_PREFIXES = ("pytest-", "board-tests-")

_CLEANED = False


def _rmtree_hard(path: str) -> None:
    """Windows 上句柄释放有延迟，单次 rmtree 常因占用静默失败，留下槽位。"""
    for _ in range(3):
        if not os.path.exists(path):
            return
        shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return
        time.sleep(0.15)


def _sweep_stale_slots() -> None:
    """清掉超过 STALE_AGE_SEC 的旧槽位；本次运行的槽位与新鲜槽位一律不动。"""
    if not os.path.isdir(TMP_ROOT):
        return
    now = time.time()
    try:
        names = os.listdir(TMP_ROOT)
    except OSError:
        return
    for name in names:
        if not name.startswith(_SLOT_PREFIXES):
            continue
        path = os.path.join(TMP_ROOT, name)
        if os.path.normcase(path) == os.path.normcase(RUN_TMP):
            continue
        try:
            if now - os.path.getmtime(path) < STALE_AGE_SEC:
                continue
        except OSError:
            continue
        _rmtree_hard(path)


def _cleanup() -> None:
    global _CLEANED
    if _CLEANED:
        return
    _CLEANED = True
    _rmtree_hard(RUN_TMP)


def _install_run_tmp() -> None:
    os.makedirs(RUN_TMP, exist_ok=True)
    for key in ("TEMP", "TMP", "TMPDIR"):
        os.environ[key] = RUN_TMP
    atexit.register(_cleanup)


def pytest_configure(config) -> None:
    _install_run_tmp()
    _sweep_stale_slots()
    if getattr(config.option, "basetemp", None):
        return
    basetemp = os.path.join(RUN_TMP, "basetemp")
    os.makedirs(basetemp, exist_ok=True)
    config.option.basetemp = basetemp


def pytest_sessionfinish(session, exitstatus) -> None:
    _rmtree_hard(RUN_TMP)


_install_run_tmp()