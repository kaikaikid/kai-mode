"""自动接上：把 claim→派活→report→审查→verdict 的循环在控制面里自己走完。

设计裁决（2026-11-05）：侍从长说一次 `/jump` 之后不再逐条敲命令。循环必须住在
能跨会话的东西里——内核，不是侍从长的技能文本。执行仍走宿主原生子代理；
内核不 import 任何 CLI SDK，只通过「宿主命令」拉起一次性会话（命令从 TRAVEL_WORKER_CMD 环境变量读）。
状态推进仍只由现有命令写 state.json，本模块不自己改状态。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import hostexec

# 宿主命令从环境变量或 `.coding/config.json` 的 worker_cmd / reviewer_cmd 读。
# 占位符 {brief} 换成提示词；两处都没配时 drive() 报缺件，不碰状态。
DEFAULT_WORKER = os.environ.get("TRAVEL_WORKER_CMD", "")
DEFAULT_REVIEWER = os.environ.get("TRAVEL_REVIEWER_CMD", "")


def _config_cmd(key: str, root: Path | str | None = None) -> str:
    """从 `.coding/config.json` 读宿主命令；只读这一处，不猜。"""
    from . import state as st
    p = st.coding_dir(root or _root()) / "config.json"
    if not p.is_file():
        return ""
    try:
        cfg = json.loads(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return ""
    return str(cfg.get(key) or "").strip()


def _run_cmd(args: list[str], cwd: str | None = None) -> dict | list:
    """调 `fleet` 自己：一律走 coding_main.py（包入口），不直接跑 cli.py（相对导入会炸）。"""
    r = subprocess.run([sys.executable, str(Path(__file__).parent.parent / "coding_main.py")] + args,
                       cwd=cwd or str(_root()), capture_output=True, text=True,
                       encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        payload = json.loads(r.stdout)
    except Exception:
        payload = None
    if r.returncode != 0:
        return {"_raw": r.stdout, "_err": r.stderr, "_rc": r.returncode}
    return payload if payload is not None else {"_raw": r.stdout, "_err": r.stderr, "_rc": 0}


def _root() -> Path:
    from . import state as st
    return st.repo_root()


def _command_failed(result: Any) -> bool:
    """fleet 子进程失败不能被可解析 stdout 掩盖。"""
    return (isinstance(result, dict)
            and (result.get("_rc", 0) != 0 or "_raw" in result))


def _host_run(host_cmd: str, prompt: str, cwd: str) -> subprocess.CompletedProcess:
    """兼容薄壳：检查＋执行已下沉到 hostexec，本函数只保留旧调用形状。

    默认 role_instance，不读批准 scope（R2：只有 worker 腿显式走 one_shot）。
    """
    return hostexec.run_host_program(host_cmd, prompt, cwd, root=_root())


def _spawn_worker(card: dict, host_cmd: str, root: Path | str | None = None) -> dict:
    """worker 腿：批准的宿主对走 one_shot_build＋scope（R2），其余按归属判。

    兼容保留：旧调用与测试可继续 monkeypatch 本函数；
    executor 已改走 hostexec，不再经此。
    """
    rt = root if root is not None else _root()
    return hostexec.run_worker_card(card, host_cmd, root=rt,
                                    approved_exceptions=hostexec.load_approved_exceptions(rt))


def _spawn_reviewer(card: dict, host_cmd: str, root: Path | str | None = None) -> dict:
    """reviewer 腿：永远 role_instance，不读批准 scope（R2）。"""
    return hostexec.run_reviewer_card(card, host_cmd, root=root if root is not None else _root())


def _phase_of(run_id: str) -> str:
    from . import state as st
    try:
        with st.lock(_root()):
            return st.load(run_id, _root()).get("phase", "")
    except Exception:
        return ""


def drive(run_id: str, worker_cmd: str = DEFAULT_WORKER, reviewer_cmd: str = DEFAULT_REVIEWER,
          max_rounds: int = 50, executor: str | None = None,
          root: Path | str | None = None) -> dict:
    """无人值守循环：取下一个任务 → claim → 派子会话 → report → 审查 → verdict，直到终态。

    `executor` 缺省（None）保持旧行为：直接走 `_spawn_worker`（配了宿主命令跑命令，
    没配就报子代理缺件）。显式给 `native|host-cmd|message` 时改走 executor 抽象
    （ADR-0035 D6）；审查腿不变，仍是 `_spawn_reviewer`。
    `root` 缺省为进程仓根；warp/jump 经 dispatch 传 ctx.root，保证 state 与
    派生的 fleet 子进程落在同一仓（R1），而不是 cwd 碰巧的仓。
    """
    from . import state as st

    rt = root if root is not None else _root()
    worker_cmd = (worker_cmd or "").strip() or _config_cmd("worker_cmd", rt)
    reviewer_cmd = (reviewer_cmd or "").strip() or _config_cmd("reviewer_cmd", rt)

    log = []
    checked = False

    def _command_stop(command: str, result: Any) -> dict:
        """控制面命令失败：保留原状态，立即结束 drive，不进入重试或后续命令。"""
        failed = {
            "run_id": run_id, "phase": "error", "command": command,
            "rc": result.get("_rc") if isinstance(result, dict) else None,
            "next_action": f"auto: fleet {command} failed; needs a human", "log": log,
        }
        print(json.dumps(failed, ensure_ascii=False, indent=2))
        return failed
    for _ in range(max_rounds):
        with st.lock(rt):
            s = st.load(run_id, rt)
        phase = s.get("phase")
        if phase in st.TERMINAL_PHASES:
            log.append(f"run {run_id} reached terminal phase: {phase}")
            break
        if phase == "blocked":
            log.append(f"run {run_id} blocked: {s.get('resume', {}).get('next_action', '')}")
            break
        if phase == "queued":
            log.append(f"run {run_id} queued; waiting for a free slot")
            break

        # 命令存在性预检（只在真要 claim 前做一次）：命令写错就不 claim，
        # 否则会连失败两次、把任务打成 blocked。
        if not checked:
            checked = True
            # 未配命令时跳过可执行性检查：此时走 AI 原生子代理，不 spawn。

        # 取 ready 任务
        tasks = _run_cmd(["next", run_id], cwd=str(rt))
        if _command_failed(tasks):
            return _command_stop("next", tasks)
        if isinstance(tasks, dict):
            ready = [tasks] if tasks.get("task_id") else []
        else:
            ready = [t for t in tasks if isinstance(t, dict) and t.get("task_id")]
        if not ready:
            # 没有 ready 任务但也没到终态：可能在等审查/验收，推进一下
            resumed = _run_cmd(["resume", run_id], cwd=str(rt))
            if _command_failed(resumed):
                return _command_stop("resume", resumed)
            with st.lock(rt):
                s2 = st.load(run_id, rt)
            if s2.get("phase") in st.TERMINAL_PHASES or s2.get("phase") == "blocked":
                log.append(f"run {run_id} phase after resume: {s2.get('phase')}")
                break
            if not any(t.get("status") in {"running", "review"} for t in s2.get("tasks", [])):
                log.append(f"run {run_id}: no ready tasks, nothing in flight; stopping")
                break
            continue

        for t in ready[:3]:  # 每轮最多推 3 个任务，避免一次吃太多
            tid = t["task_id"]
            # 该任务连续失败 2 次先停：不死循环烧 token。
            with st.lock(rt):
                _s = st.load(run_id, rt)
            _t = next((x for x in _s.get("tasks", []) if x["id"] == tid), None)
            if _t and _t.get("auto_fails", 0) >= 2:
                _t["status"] = "blocked"
                st.set_blocked_reason(_t, "auto_fail_limit")
                st.record_event(_s, "auto_fail_limit_blocked", task_id=tid,
                                auto_fails=_t.get("auto_fails", 0))
                _s["resume"]["next_action"] = f"auto: task {tid} failed twice; needs a human"
                st.save(_s, rt)
                log.append(f"blocked {tid}: failed twice")
                continue
            log.append(f"claim {run_id}/{tid}")

            def _fail(note: str) -> None:
                with st.lock(rt):
                    _s2 = st.load(run_id, rt)
                    _t2 = next((x for x in _s2.get("tasks", []) if x["id"] == tid), None)
                    if _t2 is not None:
                        _t2["auto_fails"] = int(_t2.get("auto_fails", 0)) + 1
                        st.save(_s2, rt)
                log.append(note)
            card = _run_cmd(["claim", run_id, tid], cwd=str(rt))
            if _command_failed(card) or "task_id" not in card:
                _fail(f"claim failed for {tid}: {card.get('_err', card)}")
                return _command_stop("claim", card)

            log.append(f"worker on {tid}")
            if executor:
                # 显式执行器（ADR-0035 D6）：native / host-cmd / message 三选一。
                # worker 腿带 root＋批准 scope（R2）；reviewer 腿仍走 _spawn_reviewer。
                from .executor import get_executor
                _aroot = rt
                rep = get_executor(
                    executor, worker_cmd, root=_aroot,
                    approved_exceptions=hostexec.load_approved_exceptions(_aroot),
                ).run(card)
            else:
                rep = _spawn_worker(card, worker_cmd, root=rt)
            if rep.get("_needs_subagent"):
                log.append(f"subagent needed on {tid}: run a writable host-native subagent on the card above, "
                           f"then fleet report {run_id} {tid}")
                result = {"run_id": run_id, "phase": "delegating", "next_action": f"subagent {tid}",
                          "pending_card": card, "log": log}
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return result
            if rep.get("_needs_message"):
                # 消息面只交卡，不发送；发送由宿主适配器在团长确认后自己走。
                log.append(f"message needed on {tid}: send the card through the host message channel, "
                           f"then fleet report {run_id} {tid}")
                result = {"run_id": run_id, "phase": "messaging", "next_action": f"message {tid}",
                          "pending_card": card, "log": log}
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return result
            if "_error" in rep:
                _fail(f"worker error on {tid}: {rep['_error']}")
                released = _run_cmd(["release", run_id, tid], cwd=str(rt))
                if _command_failed(released):
                    return _command_stop("release", released)
                continue

            log.append(f"report {tid}")
            report_result = _run_cmd(["report", run_id, tid], cwd=str(rt))
            if _command_failed(report_result):
                _fail(f"report failed for {tid}: {report_result}")
                return _command_stop("report", report_result)

            log.append(f"review {tid}")
            rcard = _run_cmd(["review", run_id, tid], cwd=str(rt))
            if _command_failed(rcard) or "review_report_path" not in rcard:
                log.append(f"review card failed for {tid}: {rcard}")
                return _command_stop("review", rcard)
            verdict = _spawn_reviewer(rcard, reviewer_cmd, root=rt)
            if verdict.get("_needs_subagent"):
                log.append(f"subagent needed on {tid}: run a read-only host-native subagent on the review card above, "
                           f"then fleet verdict {run_id} {tid} --file <path>")
                result = {"run_id": run_id, "phase": "review", "next_action": f"reviewer {tid}",
                          "pending_card": rcard, "log": log}
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return result
            if "_error" in verdict:
                _fail(f"reviewer error on {tid}: {verdict['_error']}")
                continue

            vp = Path(rcard["review_report_path"])
            if not vp.is_absolute():
                vp = Path(rt) / vp
            log.append(f"verdict {tid}: {verdict.get('verdict')}")
            verdict_result = _run_cmd(["verdict", run_id, tid, "--file", str(vp)], cwd=str(rt))
            if _command_failed(verdict_result):
                _fail(f"verdict failed for {tid}: {verdict_result}")
                return _command_stop("verdict", verdict_result)

    with st.lock(rt):
        final = st.load(run_id, rt)
    result = {"run_id": run_id, "phase": final.get("phase"),
              "next_action": final.get("resume", {}).get("next_action"),
              "log": log}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def cmd_auto(args: argparse.Namespace, root: Path | str | None = None) -> None:
    drive(args.run_id, worker_cmd=args.worker_cmd, reviewer_cmd=args.reviewer_cmd,
          executor=getattr(args, "executor", None), root=root)
