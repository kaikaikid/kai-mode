"""fleet 命令层：needs 声明、执行上下文与统一出口。

职责边界（ADR-0047）：
- 本层只回答两件事：一条命令需要哪些能力（needs）、进出时该做什么；
- 不承载任何业务逻辑，build_parser 与 cmd_* 薄壳仍留在 cli.py；
- state.lock 是 O_EXCL 文件锁、不可重入，因此"lock"在第一段（纯结构重构）
  仅作声明与验收口径，实际加锁仍由命令体自持（ctx.lock()）；出口统一持锁
  在第二段上提，届时命令体不再自己 lock。

needs 词表：
    sweep    进入前清扫过期心跳与孤儿目录（state.sweep）
    run      需要加载 state（ctx.state）
    lock     需要独占 .coding/lock
    promote  退出后惰性调度：把 queued 的 run 塞进空槽（cli.promote_queued）

needs 表当前记的是"现状真实能力"：过渡期所有命令进出都走 sweep/promote，
与重构前 main() 的 sweep → func → promote_queued 完全一致。只读命令的
promote 收窄属行为变更，留到第二段单独验收，本段不动。
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, NoReturn

from . import state as st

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

    def lock(self, timeout: float = 30.0):
        """独占 .coding/lock（文件锁，不可重入，勿嵌套）。"""
        return st.lock(self.root, timeout)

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
    # 无人值守：状态由 auto 模块在各自锁内维护
    "auto": ("sweep", "run", "lock", "promote"),
    # 只读命令：不加载 state、不持锁（过渡期仍随出口 promote，与重构前一致）
    "dirty": ("sweep", "promote"),
    "park": ("sweep", "promote"),
    "unpark": ("sweep", "promote"),
    "next": ("sweep", "promote"),
    "status": ("sweep", "promote"),
    "gc": ("sweep", "promote"),
    "doctor": ("sweep", "promote"),
    "emit": ("sweep", "promote"),
    "tick": ("sweep", "promote"),
    "assimilate": ("sweep", "promote"),
}

NEEDS_VOCAB = ("sweep", "run", "lock", "promote")


def needs_of(command: str) -> tuple[str, ...]:
    """取命令的 needs；未声明直接失败，防止新增命令静默绕过命令层。"""
    if command not in COMMANDS:
        raise RuntimeError(
            f"command {command!r} has no needs declaration; add it to command.COMMANDS"
        )
    return COMMANDS[command]


def fail(msg: str) -> NoReturn:
    """统一错误出口：与 cli._err 同格式，退出码 1。"""
    print(f"fleet: {msg}", file=sys.stderr)
    raise SystemExit(1)


def dispatch(args: argparse.Namespace, root: Path | None = None) -> None:
    """统一出口：sweep → handler → promote，异常转统一错误出口。"""
    name = str(getattr(args, "cmd", "") or "")
    parts = needs_of(name)
    ctx = ctx_for(args, root, name)
    try:
        if "sweep" in parts:
            st.sweep(ctx.root)
        handler = args.func  # type: ignore[attr-defined]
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
