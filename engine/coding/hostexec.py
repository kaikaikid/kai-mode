"""宿主进程执行：hostguard 检查＋子进程拉起的唯一家（R2）。

之前 auto._host_run 做检查＋spawn，executor.HostCommandExecutor 反向 import
auto 的私有函数——环形依赖，policy 与 caller 脱节。现在：

- 本模块拥有 argv 拆分、hostguard 检查（含批准的 one_shot 施工例外）、
  subprocess 执行（含 timeout）与 worker/reviewer 报告协议；
- auto 的 `_spawn_worker`／`_spawn_reviewer` 只剩薄 wrapper（兼容旧 monkeypatch
  测试），executor 直接调本模块，不再碰 auto 私有函数；
- worker 腿传 execution_kind="one_shot_build"＋批准 scope（只认 adapter 注入的
  `.coding/config.json: approved_exceptions），reviewer 腿永远 role_instance；
- 默认不变成 one_shot：不传 scope 就按 role_instance 拦。
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import hostguard

# 宿主子进程默认上限：auto 腿以前无限等，一个卡死的 worker 能拖住整轮 drive。
HOST_TIMEOUT_SECONDS = 600


def load_approved_exceptions(root: Path | str) -> dict | None:
    """从 `<root>/.coding/config.json` 读 adapter 注入的批准范围；没有就 None。"""
    p = Path(root) / ".coding" / "config.json"
    if not p.is_file():
        return None
    try:
        cfg = json.loads(p.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        return None
    approved = cfg.get("approved_exceptions")
    return approved if isinstance(approved, dict) else None


def build_argv(host_cmd: str, prompt: str) -> list[str]:
    """宿主命令一律 shlex 拆 argv，提示词整段独立传入（不拼 shell 字符串）。"""
    argv = shlex.split(host_cmd, posix=(os.name != "nt"))
    if not argv:
        raise ValueError("empty host command")
    # Windows 下 shlex 按 posix=False 拆分会保留字面引号，powershell -File
    # 收到带引号的路径直接报非法路径；脱一层两侧成对引号。
    argv = [a[1:-1] if len(a) >= 2 and a[0] == a[-1] and a[0] in "\"'" else a
            for a in argv]
    if any(a in ("{brief}", "{task}") for a in argv):
        argv = [prompt if a in ("{brief}", "{task}") else a for a in argv]
    else:  # 没写占位符：追加到末尾
        argv.append(prompt)
    return argv


def run_host_program(host_cmd: str, prompt: str, cwd: str,
                     *, root: Path | str,
                     execution_kind: str = "role_instance",
                     approved_exceptions: dict | None = None,
                     timeout: float = HOST_TIMEOUT_SECONDS) -> subprocess.CompletedProcess:
    """检查归属后跑宿主命令。跨宿主抛 hostguard.CrossHostError，不执行。"""
    argv = build_argv(host_cmd, prompt)
    # 角色实例的入口必须属于当前宿主（ADR-0033 D3）。跨宿主借兵在这里就炸，
    # 不给「先跑起来再说」的缝；批准的一次性施工例外走 execution_kind＋scope。
    r = Path(root)
    hostguard.assert_own_host(host_cmd, hostguard.current_host(r),
                              hostguard.load_table(r),
                              execution_kind=execution_kind,
                              approved_exceptions=approved_exceptions)
    try:
        return subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as e:
        raise TimeoutError(
            f"host command timed out after {timeout}s: {host_cmd.split()[0] if host_cmd.split() else ''}"
        ) from e


def _worktree_of(card: dict, root: Path | str) -> str:
    wt = card.get("worktree") or str(root)
    return str(wt)


def run_worker_card(card: dict, host_cmd: str, *, root: Path | str,
                    approved_exceptions: dict | None = None,
                    timeout: float = HOST_TIMEOUT_SECONDS) -> dict:
    """worker 腿：批准的宿主对走 one_shot_build＋scope，其余按归属判。

    返回 report 或缺件/错误信封（`_needs_subagent`／`_error`），形状与旧
    auto._spawn_worker 一致，调用方不用改分支。
    """
    program = host_cmd.split()[0] if host_cmd.strip() else ""
    if not program:
        return {"_needs_subagent": True, "card": card}
    if not shutil.which(program):
        return {"_error": f"host command not found: {program}; fix TRAVEL_WORKER_CMD or remove it"}
    prompt = (
        "你是执行内核的施工子代理。只改 touchset 范围内的文件，完成后把报告写到 report_path。\n"
        "报告契约：{\"result\":\"done|partial|blocked\",\"files_changed\":[\"path — 改了什么\"],"
        "\"commit\":\"<HEAD sha，无改动留空>\",\"verification\":[\"命令 -> 结果\"],"
        "\"open_questions\":[],\"notes\":\"<=100字\"}\n\n"
        "任务卡：\n" + json.dumps(card, ensure_ascii=False, indent=2)
    )
    r = run_host_program(host_cmd, prompt, _worktree_of(card, root), root=root,
                         execution_kind="one_shot_build",
                         approved_exceptions=approved_exceptions, timeout=timeout)
    if r.returncode != 0:
        return {"_error": f"worker command failed (rc={r.returncode})",
                "_stderr": (r.stderr or "")[-600:], "_stdout": (r.stdout or "")[-300:]}
    rp = Path(card["report_path"])
    if not rp.is_absolute():
        rp = Path(root) / rp
    if rp.is_file():
        try:
            return json.loads(rp.read_text(encoding="utf-8"))
        except Exception as e:
            return {"_error": f"report not parseable: {e}", "_stdout": r.stdout[-500:]}
    return {"_error": f"worker did not write report (rc={r.returncode})",
            "_stdout": r.stdout[-500:], "_stderr": r.stderr[-300:]}


def run_reviewer_card(card: dict, host_cmd: str, *, root: Path | str,
                      timeout: float = HOST_TIMEOUT_SECONDS) -> dict:
    """reviewer 腿：永远 role_instance，不读批准 scope。"""
    program = host_cmd.split()[0] if host_cmd.strip() else ""
    if not program:
        return {"_needs_subagent": True, "card": card}
    if not shutil.which(program):
        return {"_error": f"host command not found: {program}; fix TRAVEL_REVIEWER_CMD or remove it"}
    prompt = (
        "你是执行内核的门卫审查子代理，只读。读 worktree 里 diff_base..HEAD 的实际 diff，"
        "逐条对 AC，不改任何文件。把裁决写到 review_report_path："
        "{\"verdict\":\"accept|return\",\"defects\":[],\"reason\":\"\"}\n\n"
        "审查卡：\n" + json.dumps(card, ensure_ascii=False, indent=2)
    )
    r = run_host_program(host_cmd, prompt, _worktree_of(card, root), root=root,
                         execution_kind="role_instance",
                         approved_exceptions=None, timeout=timeout)
    if r.returncode != 0:
        return {"_error": f"reviewer command failed (rc={r.returncode})",
                "_stderr": (r.stderr or "")[-600:]}
    rp = Path(card["review_report_path"])
    if not rp.is_absolute():
        rp = Path(root) / rp
    if rp.is_file():
        try:
            return json.loads(rp.read_text(encoding="utf-8"))
        except Exception as e:
            return {"_error": f"review report not parseable: {e}"}
    return {"_error": f"reviewer did not write report (rc={r.returncode})",
            "_stdout": r.stdout[-500:]}
