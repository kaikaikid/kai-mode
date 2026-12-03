"""执行器抽象（ADR-0035 D6）：把「谁去执行任务卡」从 auto 循环里拆出来。

三种实现，形状都是 `run(card) -> report`：

  · NativeExecutor      —— 交给宿主原生子代理；返回 `_needs_subagent`＋card。
  · HostCommandExecutor —— 宿主命令腿：经 hostexec 跑进程＋读报告，不经过
    auto 私有函数（R2：executor 拥有 host 执行实现，单向依赖 hostexec）。
  · MessageExecutor     —— 交给消息面（异步任务卡）；返回 `_needs_message`＋card，**不实际发消息**。

默认选择（`executor=None`）保持旧行为：auto.drive 直接走 `_spawn_worker`
（配了宿主命令跑命令，没配就报子代理缺件）。显式选择时才换成对应执行器。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from . import hostexec

EXECUTOR_NAMES = ("native", "host-cmd", "message")


@runtime_checkable
class Executor(Protocol):
    """执行器接口：吃任务卡，吐报告（或如实报缺件）。"""

    name: str

    def run(self, card: dict[str, Any]) -> dict[str, Any]:  # pragma: no cover - 协议
        ...


class NativeExecutor:
    """宿主原生子代理：内核不 spawn，只把卡交出去。"""

    name = "native"

    def run(self, card: dict[str, Any]) -> dict[str, Any]:
        return {"_needs_subagent": True, "card": card}


class HostCommandExecutor:
    """宿主命令腿：经 hostexec 执行＋读报告；worker 腿带批准 scope（R2）。

    root 缺省取进程 cwd 的仓根；drive() 会显式传入 run 所在仓。
    """

    name = "host-cmd"

    def __init__(self, host_cmd: str = "", *, root: Path | str | None = None,
                 approved_exceptions: dict | None = None) -> None:
        self.host_cmd = host_cmd or ""
        self._root = root
        self._approved_exceptions = approved_exceptions

    def run(self, card: dict[str, Any]) -> dict[str, Any]:
        from . import state as st

        root = self._root if self._root is not None else st.repo_root()
        approved = (self._approved_exceptions
                    if self._approved_exceptions is not None
                    else hostexec.load_approved_exceptions(root))
        return hostexec.run_worker_card(card, self.host_cmd, root=root,
                                        approved_exceptions=approved)


class MessageExecutor:
    """消息面执行器：只交卡，不发送。发送由宿主适配器在确认后自己走。"""

    name = "message"

    def run(self, card: dict[str, Any]) -> dict[str, Any]:
        return {"_needs_message": True, "card": card}


def get_executor(name: str, host_cmd: str = "", *,
                 root: Path | str | None = None,
                 approved_exceptions: dict | None = None
                 ) -> NativeExecutor | HostCommandExecutor | MessageExecutor:
    """按名字取执行器；未知名字直接报错，不猜默认。"""
    key = (name or "").strip()
    if key == "native":
        return NativeExecutor()
    if key == "host-cmd":
        return HostCommandExecutor(host_cmd, root=root,
                                   approved_exceptions=approved_exceptions)
    if key == "message":
        return MessageExecutor()
    raise ValueError(f"unknown executor: {name!r} (expected one of {', '.join(EXECUTOR_NAMES)})")
