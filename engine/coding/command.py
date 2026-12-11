"""fleet 命令层：needs 声明、执行上下文与统一出口。

职责边界（ADR-0047）：
- 本层拥有四件事：一条命令的写分类、锁策略、超时复用与 post-lock 编排；
- 不承载任何业务逻辑，build_parser 与 cmd_* 薄壳仍留在 cli.py；
- state.lock 是 O_EXCL 文件锁、不可重入；出口按 contract 持锁一次，
  命令体里的 ctx.lock() 在已持锁时退化成空上下文——既保住原有分段落锁的
  书写位置，也避免嵌套加锁死锁。

needs 词表（兼容保留，行为以 contract 为准）：
    sweep    进入前清扫过期心跳与孤儿目录（state.sweep）
    run      需要加载 state（ctx.state）
    lock     需要独占 .coding/lock（历史标记；以 contract.hold_lock 为准）
    promote  退出后惰性调度：把 queued 的 run 塞进空槽（cli.promote_queued）

contract 四权（与 needs 解耦）：
    write      是否会写盘（state 或 git 对象/stash/worktree）。park/unpark/gc/
               assimilate 实际写盘，必须是 write，哪怕历史上被标成只读。
    hold_lock  出口是否为 handler 持外层独占锁。warp/rush/auto 为 False：
               它们在 handler 之后/之内驱动 auto，而 auto 派生的 fleet 子进程
               要抢同一把 .coding/lock；外层持锁＝默认无人值守入口自锁。
    timeout    是否在统一出口做超时判定（复用已加载的同一 state 对象，
               落账到同一个 root；禁止 load(A)→save(B) 跨仓写）。
    post_auto  handler 的状态工作完成后，在锁外做 auto 编排（warp/rush）。
               dispatch 保证：post_auto 命令的 handler 不在外层锁内运行。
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
    """一条命令的小 interface：调用方只需知道 needs、写/锁/超时与 root。"""

    command: str
    needs: tuple[str, ...]
    write: bool
    hold_lock: bool
    timeout: bool
    post_auto: bool = False
    verify: bool = True
    root: str | None = None  # 自定义 root 的推导键；None＝沿用默认仓根


# 出口动作：sweep/promote/timeout/save 的实现在 cli，由 cli 注册，避免 command → cli 反向导入。
EXITS: dict[str, Callable[..., Any]] = {}


def register_exit(name: str, fn: Callable[..., Any]) -> None:
    """注册出口动作（promote/timeout/save）。"""
    EXITS[name] = fn


_ACTIVE_ROOT: Path | None = None


@contextlib.contextmanager
def scoped_root(root: Path):
    """dispatch 期间的执行域 root：命令体里的模块级 `_save(s)` 经此落到同一仓。

    直接调用 `cmd_*(args)`（无 dispatch）时退回 `_root()`，行为与旧版一致；
    harness 盖住的旧单参 `_save(s)`  seam 因此不用改签名。
    """
    global _ACTIVE_ROOT
    prev = _ACTIVE_ROOT
    _ACTIVE_ROOT = root
    try:
        yield
    finally:
        _ACTIVE_ROOT = prev


def active_root() -> Path | None:
    """当前执行域 root；dispatch 外为 None。"""
    return _ACTIVE_ROOT


@dataclass
class Ctx:
    """一条命令的执行上下文：根目录 + 参数，state 读取与落盘的唯一入口。

    约定：拿到 ctx 的命令体一律用 `ctx.root` 代替 `_root()`、用 `ctx.save(s)`
    代替 `_save(s)`／`st.save(s, _root())`。自定义 root（dispatch(root=A) 而
    cwd 在 B）时，只有这条链能保证 load 与 save 落在同一个仓。
    """

    args: argparse.Namespace
    root: Path
    command: str = ""
    verify: bool = True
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

    def state(self, run_id: str | None = None, verify: bool | None = None) -> dict[str, Any]:
        """加载 state；run_id 缺省取 args.run_id。"""
        rid = run_id if run_id is not None else getattr(self.args, "run_id", None)
        return st.load(rid, self.root, verify=self.verify if verify is None else verify)

    def save(self, s: dict[str, Any]) -> None:
        """落盘到本上下文的 root：唯一写入口，禁止直调 st.save(s, _root())。"""
        st.save(s, self.root)


def ctx_for(args: argparse.Namespace, root: Path | None = None, command: str = "") -> Ctx:
    """按参数构造上下文；兼容宿主直调 cmd_*(args) 的路径。"""
    return Ctx(
        args=args,
        root=root if root is not None else st.repo_root(),
        command=command or str(getattr(args, "cmd", "") or ""),
    )


# ---------------------------------------------------------------------------
# needs 表：命令名 → 该命令需要的能力（兼容词表；锁行为以 contract 为准）


COMMANDS: dict[str, tuple[str, ...]] = {
    # 写命令：加载 state；出口锁策略见 contract（warp/rush/auto 例外，见下）
    "run": ("sweep", "run", "lock", "promote"),
    "warp": ("sweep", "run", "promote"),
    "rush": ("sweep", "run", "promote"),
    # rush 的隐藏兼容别名：旧脚本仍可调，行为与 rush 完全一致
    "jump": ("sweep", "run", "promote"),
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
    # 写盘但历史上被标成只读：park/unpark 动 stash，gc 删 worktree，
    # assimilate 直接 merge。必须持锁串行，不再搭 promote 便车。
    "park": ("sweep", "lock"),
    "unpark": ("sweep", "lock"),
    "gc": ("sweep", "lock"),
    "assimilate": ("sweep", "lock"),
    # 无人值守：锁由 auto 模块在各自锁内维护，出口不再持锁（否则嵌套死锁）
    "auto": ("sweep", "run", "promote"),
    # 只读命令：不加载 state、不持锁、出口不推 run
    "dirty": ("sweep",),
    "next": ("sweep",),
    "status": ("sweep",),
    "doctor": ("sweep",),
    "emit": ("sweep",),
    "tick": ("sweep",),
}

NEEDS_VOCAB = ("sweep", "run", "lock", "promote")

# contract 明细：write/hold_lock/timeout/post_auto 四权，不从 needs 派生第二遍。
# warp/rush：write 但出口不持锁（handler 内短临界区各自持锁，auto 在锁外跑）。
_CONTRACT_FLAGS: dict[str, tuple[bool, bool, bool, bool]] = {
    # command: (write, hold_lock, timeout, post_auto)
    "run": (True, True, True, False),
    "warp": (True, False, True, True),
    "rush": (True, False, True, True),
    "jump": (True, False, True, True),  # rush 的隐藏兼容别名
    "adopt": (True, True, True, False),
    "plan": (True, True, True, False),
    "gate": (True, True, True, False),
    "claim": (True, True, True, False),
    "release": (True, True, True, False),
    "block": (True, True, True, False),
    "report": (True, True, True, False),
    "review": (True, True, True, False),
    "verdict": (True, True, True, False),
    "accept": (True, True, True, False),
    "return": (True, True, True, False),
    "reopen": (True, True, True, False),
    "stop": (True, True, True, False),
    "confirm": (True, True, True, False),
    "resume": (True, True, True, False),
    "context": (True, True, True, False),
    "usage": (True, True, True, False),
    "park": (True, True, False, False),
    "unpark": (True, True, False, False),
    "gc": (True, True, False, False),
    "assimilate": (True, True, False, False),
    "auto": (True, False, False, False),
    "dirty": (False, False, False, False),
    "next": (False, False, False, False),
    "status": (False, False, False, False),
    "doctor": (False, False, False, False),
    "emit": (False, False, False, False),
    "tick": (False, False, False, False),
}


# stop 必须能读取被外部篡改的 state 去杀进程；其余命令仍验签。
_CONTRACT_VERIFY: dict[str, bool] = {"stop": False}


def needs_of(command: str) -> tuple[str, ...]:
    """取命令的 needs；未声明直接失败，防止新增命令静默绕过命令层。"""
    if command not in COMMANDS:
        raise RuntimeError(
            f"command {command!r} has no needs declaration; add it to command.COMMANDS"
        )
    return COMMANDS[command]


def contract_of(command: str) -> CommandContract:
    """取命令的 contract：四权走明细表，不复制第二份判据。"""
    needs = needs_of(command)
    if command not in _CONTRACT_FLAGS:
        raise RuntimeError(
            f"command {command!r} has no contract flags; add it to command._CONTRACT_FLAGS"
        )
    write, hold_lock, timeout, post_auto = _CONTRACT_FLAGS[command]
    return CommandContract(
        command=command,
        needs=needs,
        write=write,
        hold_lock=hold_lock,
        timeout=timeout,
        post_auto=post_auto,
        verify=_CONTRACT_VERIFY.get(command, True),
        root=None,
    )


def fail(msg: str) -> NoReturn:
    """统一错误出口：与 cli._err 同格式，退出码 1。"""
    print(f"fleet: {msg}", file=sys.stderr)
    raise SystemExit(1)


def dispatch(args: argparse.Namespace, root: Path | None = None) -> None:
    """统一出口：sweep →（持锁）handler → promote，异常转统一错误出口。

    - timeout：在同一 state 对象上判定＋落账，load/save 同一 root；
    - warp/rush（post_auto）：handler 不在外层锁内运行，auto 编排在锁外。
    """
    name = str(getattr(args, "cmd", "") or "")
    contract = contract_of(name)
    parts = contract.needs
    ctx = ctx_for(args, root, name)
    ctx.verify = contract.verify
    try:
        if "sweep" in parts:
            st.sweep(ctx.root)
        handler = args.func  # type: ignore[attr-defined]

        def apply_timeout() -> None:
            if contract.timeout and getattr(args, "run_id", None):
                # 同一对象复用、同一 root 落账；禁止二次 load 丢弃判定。
                s = ctx.state()
                timeout_fn = EXITS.get("timeout")
                if timeout_fn is not None and timeout_fn(s, ctx.root):
                    save_fn = EXITS.get("save")
                    if save_fn is not None:
                        save_fn(s, ctx.root)

        with scoped_root(ctx.root):
            if contract.hold_lock:
                with ctx.exclusive():
                    apply_timeout()
                    handler(args, ctx)
            else:
                # post_auto 命令不能持外层锁（子进程还要抢锁）；其 timeout 自持短锁。
                if contract.timeout and getattr(args, "run_id", None):
                    with ctx.exclusive():
                        apply_timeout()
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
    missing_flags = set(COMMANDS) - set(_CONTRACT_FLAGS)
    if missing_flags:
        raise RuntimeError(f"command without contract flags: {sorted(missing_flags)}")
