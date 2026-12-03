"""fleet 命令层：needs 声明、执行上下文与统一出口。

职责边界（ADR-0047）：
- 本层只回答两件事：一条命令需要哪些能力（needs）、进出时该做什么；
- 不承载任何业务逻辑，build_parser 与 cmd_* 薄壳仍留在 cli.py；
- state.lock 是 O_EXCL 文件锁、不可重入；第二段起"lock"由出口统一持锁
  （dispatch 按 needs 持锁一次），命令体里的 ctx.lock() 在已持锁时退化成
  空上下文——既保住原有分段落锁的书写位置，也避免嵌套加锁死锁。

needs 词表：
    sweep    进入前清扫过期心跳与孤儿目录（state.sweep）
    run      需要加载 state（ctx.state）
    lock     需要独占 .coding/lock
    promote  退出后惰性调度：把 queued 的 run 塞进空槽（cli.promote_queued）

第一段（纯结构重构）needs 表照抄现状：所有命令进出都走 sweep/promote，与
重构前 main() 的 sweep → func → promote_queued 一致；第二段（行为变更）把
写命令的锁上提到出口（exclusive）、只读命令出口不再 promote、14 个命令补装
超时判定。写命令之间共享一把锁，凡 needs 含 lock 的命令都受同一临界区保护。
"""

from __future__ import annotations

import argparse
import contextlib
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, NoReturn

from . import state as st

# 调用方只读这个 seam：needs 仍保留为兼容词表，contract 才承载行为分类。
# 外部 CLI 参数、phase、gates 与 state schema 由 ADR-0047 第一段锁定，不在本层改变。

@dataclass(frozen=True)
class CommandContract:
    """一条命令的小 interface：调用方只需知道 needs、写/只读、超时与 root。"""

    command: str
    needs: tuple[str, ...]
    write: bool
    timeout: bool
    root: str | None = None  # 自定义 root 的推导键；None＝沿用默认仓根


# 出口动作：sweep/promote 的实现在 cli，由 cli 注册，避免 command → cli 反向导入。
EXITS: dict[str, Callable[[Path], Any]] = {}


def register_exit(name: str, fn: Callable[[Path], Any]) -> None:
    """注册出口动作（当前只有 promote）。"""
    EXITS[name] = fn


@dataclass
class Ctx:
    """一条命令的执行上下文：根目录 + 参数，state 读取入口。"""

    args: argparse.Namespace
    root: Path
    command: str = ""
    # 出口是否已持锁：持锁期间 lock() 退化为空上下文，防止嵌套加锁死锁
    _locked: bool = field(default=False, repr=False, compare=False)

    def lock(self, timeout: float = 30.0):
        """取锁；出口已持锁时返回空上下文（文件锁不可重入，禁止嵌套）。"""
        if self._locked:
            return contextlib.nullcontext()
        return st.lock(self.root, timeout)

    def exclusive(self, timeout: float = 30.0):
        """出口统一持锁：进入时置位，期间命令体的 lock() 全部退化。"""

        @contextlib.contextmanager
        def _guard():
            if self._locked:
                yield
                return
            with st.lock(self.root, timeout):
                self._locked = True
                try:
                    yield
                finally:
                    self._locked = False

        return _guard()

    def state(self, run_id: str | None = None, verify: bool = True) -> dict[str, Any]:
        """加载 state；run_id 缺省取 args.run_id。"""
        rid = run_id if run_id is not None else getattr(self.args, "run_id", None)
        return st.load(rid, self.root, verify=verify)


def ctx_for(args: argparse.Namespace, root: Path | None = None, command: str = "") -> Ctx:
    """按参数构造上下文；兼容宿主直调 cmd_*(args) 的路径。"""
    return Ctx(
        args=args,
        root=root if root is not None else st.repo_root(),
        command=command or str(getattr(args, "cmd", "") or ""),
    )


# ---------------------------------------------------------------------------
# needs 表：命令名 → 该命令需要的能力


COMMANDS: dict[str, tuple[str, ...]] = {
    # 写命令：独占锁 + 加载 state
    "run": ("sweep", "run", "lock", "promote"),
    "warp": ("sweep", "run", "lock", "promote"),
    "jump": ("sweep", "run", "lock", "promote"),
    "adopt": ("sweep", "run", "lock", "promote"),
    "plan": ("sweep", "run", "lock", "promote"),
    "gate": ("sweep", "run", "lock", "promote"),
    "claim": ("sweep", "run", "lock", "promote"),
    "release": ("sweep", "run", "lock", "promote"),
    "block": ("sweep", "run", "lock", "promote"),
    "report": ("sweep", "run", "lock", "promote"),
    "review": ("sweep", "run", "lock", "promote"),
    "verdict": ("sweep", "run", "lock", "promote"),
    "accept": ("sweep", "run", "lock", "promote"),
    "return": ("sweep", "run", "lock", "promote"),
    "reopen": ("sweep", "run", "lock", "promote"),
    "stop": ("sweep", "run", "lock", "promote"),
    "confirm": ("sweep", "run", "lock", "promote"),
    "resume": ("sweep", "run", "lock", "promote"),
    "context": ("sweep", "run", "lock", "promote"),
    "usage": ("sweep", "run", "lock", "promote"),
    # 无人值守：锁由 auto 模块在各自锁内维护，出口不再持锁（否则嵌套死锁）
    "auto": ("sweep", "run", "promote"),
    # 只读命令：不加载 state、不持锁、出口不推 run（第二段收窄；改造前任何命令
    # 出口都会 promote_queued，只读轮询会顺带把 queued 提上来，属隐式副作用）
    "dirty": ("sweep",),
    "park": ("sweep",),
    "unpark": ("sweep",),
    "next": ("sweep",),
    "status": ("sweep",),
    "gc": ("sweep",),
    "doctor": ("sweep",),
    "emit": ("sweep",),
    "tick": ("sweep",),
    "assimilate": ("sweep",),
}

NEEDS_VOCAB = ("sweep", "run", "lock", "promote")


def needs_of(command: str) -> tuple[str, ...]:
    """取命令的 needs；未声明直接失败，防止新增命令静默绕过命令层。"""
    if command not in COMMANDS:
        raise RuntimeError(
            f"command {command!r} has no needs declaration; add it to command.COMMANDS"
        )
    return COMMANDS[command]


def contract_of(command: str) -> CommandContract:
    """把 needs 表派生为 contract：兼容旧调用的 adapter，不复制第二份判据。"""
    needs = needs_of(command)
    write = "lock" in needs
    return CommandContract(
        command=command,
        needs=needs,
        write=write,
        timeout=write,
        root=None,
    )


def fail(msg: str) -> NoReturn:
    """统一错误出口：与 cli._err 同格式，退出码 1。"""
    print(f"fleet: {msg}", file=sys.stderr)
    raise SystemExit(1)


def dispatch(args: argparse.Namespace, root: Path | None = None) -> None:
    """统一出口：sweep → (持锁) handler → promote，异常转统一错误出口。"""
    name = str(getattr(args, "cmd", "") or "")
    contract = contract_of(name)
    parts = contract.needs
    ctx = ctx_for(args, root, name)
    try:
        if "sweep" in parts:
            st.sweep(ctx.root)
        if contract.timeout and getattr(args, "run_id", None):
            # 超时判定收进统一出口；具体策略仍由 cli 注入，避免 command → cli 反向导入。
            timeout_fn = EXITS.get("timeout")
            if timeout_fn is not None and timeout_fn(ctx.state(), ctx.root):
                save_fn = EXITS.get("save")
                if save_fn is not None:
                    save_fn(ctx.state())
        handler = args.func  # type: ignore[attr-defined]
        if "lock" in parts:
            with ctx.exclusive():
                handler(args, ctx)
        else:
            handler(args, ctx)
        if "promote" in parts:
            promote = EXITS.get("promote")
            if promote is not None:
                promote(ctx.root)
    except (RuntimeError, FileNotFoundError, TimeoutError) as e:
        fail(str(e))


def assert_parity(parser: argparse.ArgumentParser) -> None:
    """build 期校验：parser 注册的命令与 needs 表必须一一对应。"""
    registered: set[str] = set()
    for action in parser._actions:  # noqa: SLF001 - argparse 无公开读取口
        choices = getattr(action, "choices", None)
        if isinstance(choices, dict):
            registered |= {k for k in choices if not str(k).startswith("-")}
    missing = registered - set(COMMANDS)
    extra = set(COMMANDS) - registered
    if missing or extra:
        raise RuntimeError(
            f"command needs drift: missing={sorted(missing)} extra={sorted(extra)}"
        )
    bad = {n: p for n, p in COMMANDS.items() if set(p) - set(NEEDS_VOCAB)}
    if bad:
        raise RuntimeError(f"unknown needs token: {bad}")
