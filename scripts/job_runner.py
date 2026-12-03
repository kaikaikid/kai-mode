#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kai-mode 后台 job 执行器（stdlib only）。

定位：把「后台职能」从人格角色里剥出来，变成 job 定义 + 脚本。job 不唤醒任何
agent 会话，纯脚本执行，结果落状态文件与日志，供人/UI 直接看成功与否。

契约（jobs/<name>.json）：
  {
    "name": "dream-nightly",
    "title": "记忆整理（每日）",
    "schedule": {"kind": "daily", "time": "09:00", "timezone": "Asia/Shanghai"},
    "command": ["python", "scripts/dream.py", "run", "--window", "24h"],
    "timeout_sec": 1800,
    "retry": {"max_retries": 3, "intervals_sec": [600, 1800, 3600]},
    "enabled": true
  }

用法：
  python scripts/job_runner.py list
  python scripts/job_runner.py run --job dream-nightly [--force]
  python scripts/job_runner.py run --all
  python scripts/job_runner.py catch-up        # 到点未成功（含关机错过）则补跑一次
  python scripts/job_runner.py status [--json]

语义：
- 「每天 09:00 或 09:00 后首次打开电脑」由两层拼成：计划任务 09:00 定点触发一次；
  登录触发再跑 catch-up，若当日尚未成功则补跑一次。missed_policy 等价 run-once。
- 失败重试：首次失败后按 intervals_sec 逐级退避，最多 max_retries 次（默认 3 次，
  即最坏共 4 次尝试）。三次都失败即当日收口为 failed，不再等间隔，次日再触发。
- 状态与日志：state/jobs/<name>.status.json、logs/jobs/<name>-YYYYMMDD.log。
- 单实例：state/jobs/<name>.lock 存在且 pid 存活时跳过，避免定点触发与补跑撞车。

退出码：0 成功 / 1 失败 / 2 跳过（已在运行或未到点）/ 3 未知 job 或参数错误。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import secrets
from datetime import date, timedelta
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOB_DIR = os.path.join(REPO, "jobs")
STATE_DIR = os.path.join(REPO, "state", "jobs")
LOG_DIR = os.path.join(REPO, "logs", "jobs")

DEFAULT_INTERVALS = [600, 1800, 3600]
DEFAULT_MAX_RETRIES = 3
KEEP_DAYS = 30


# ---------------------------------------------------------------- 基础设施

def now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def iso(t: dt.datetime | None = None) -> str:
    return (t or now()).isoformat(timespec="seconds")


def today() -> str:
    return now().date().isoformat()


def ensure_dirs() -> None:
    for d in (STATE_DIR, LOG_DIR):
        os.makedirs(d, exist_ok=True)


def status_path(name: str) -> str:
    return os.path.join(STATE_DIR, f"{name}.status.json")


def lock_path(name: str) -> str:
    return os.path.join(STATE_DIR, f"{name}.lock")


def log_path(name: str) -> str:
    return os.path.join(LOG_DIR, f"{name}-{today().replace('-', '')}.log")


def write_json(path: str, payload: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def read_json(path: str, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def read_status(name: str) -> dict:
    return read_json(status_path(name), {}) or {}


def append_log(name: str, line: str) -> None:
    ensure_dirs()
    with open(log_path(name), "a", encoding="utf-8") as f:
        f.write(f"[{iso()}] {line}\n")


# ---------------------------------------------------------------- job 定义

def load_jobs() -> dict[str, dict]:
    jobs: dict[str, dict] = {}
    if not os.path.isdir(JOB_DIR):
        return jobs
    for fn in sorted(os.listdir(JOB_DIR)):
        if not fn.endswith(".json"):
            continue
        path = os.path.join(JOB_DIR, fn)
        spec = read_json(path)
        if not isinstance(spec, dict) or not spec.get("name"):
            continue
        spec.setdefault("enabled", True)
        spec["_path"] = path
        jobs[spec["name"]] = spec
    return jobs


def schedule_time(spec: dict) -> str | None:
    sched = spec.get("schedule") or {}
    return sched.get("time")


def command_for(spec: dict) -> list[str]:
    cmd = list(spec.get("command") or [])
    if not cmd:
        return []
    if cmd[0] in ("python", "python3", "py"):
        cmd[0] = sys.executable
    return cmd


# ---------------------------------------------------------------- 单实例锁
#
# 执行契约（R8）：锁必须是原子的（O_CREAT|O_EXCL），不能 check-then-write；
# 状态提交必须在持有锁期间完成（running 进锁后写，final 解锁前写），
# 否则 A 释放锁、B 接跑之后，A 还能覆盖写 final，崩溃也会留下 dashboard
# 与 CLI 对不上的旧终端态。锁文件带 token，release 只删自己的锁，
# 防止旧实例删掉新实例的锁。

def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True, text=True, timeout=15,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return str(pid) in out and "python" in out.lower()


def _read_lock_file(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


class JobLock:
    """原子单实例锁：O_EXCL 创建，token 归属，stale（pid 已死/文件损坏）才可抢。

    acquire() 成功返回 True 并持有锁；失败返回 False（已有活实例在跑）。
    release() 只删除 token 相符的锁文件——不是自己的锁绝不删。
    """

    def __init__(self, name: str):
        self.name = name
        self.path = lock_path(name)
        self.token = secrets.token_hex(8)
        self._held = False

    def acquire(self) -> bool:
        ensure_dirs()
        for _ in range(3):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if self._live_holder():
                    return False
                # stale 或损坏：删掉再抢；删后循环重试，抢输了下轮会看到活锁
                try:
                    os.remove(self.path)
                except OSError:
                    pass
                continue
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    fd = None
                    json.dump(
                        {"pid": os.getpid(), "since": iso(),
                         "job": self.name, "token": self.token}, f)
            except OSError:
                if fd is not None:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                try:
                    os.remove(self.path)
                except OSError:
                    pass
                return False
            self._held = True
            return True
        # 重试耗尽不等于抢锁成功；只有上面完成创建并写锁的分支能返回 True。
        return False

    def _live_holder(self) -> bool:
        existing = _read_lock_file(self.path)
        try:
            pid = int(existing.get("pid") or 0)
        except (TypeError, ValueError):
            pid = 0
        return bool(pid and pid_alive(pid))

    def release(self) -> None:
        if not self._held:
            return
        self._held = False
        try:
            if _read_lock_file(self.path).get("token") == self.token:
                os.remove(self.path)
        except OSError:
            pass


_HELD: dict[str, JobLock] = {}


def acquire_lock(name: str) -> bool:
    """兼容入口：原子抢锁。成功后须配 release_lock(name)。"""
    lock = JobLock(name)
    if lock.acquire():
        _HELD[name] = lock
        return True
    return False


def release_lock(name: str) -> None:
    """兼容入口：只释放本进程持有的锁；没持有则只清已死的 stale 锁，绝不碰活锁。"""
    lock = _HELD.pop(name, None)
    if lock is not None:
        lock.release()
        return
    try:
        existing = _read_lock_file(lock_path(name))
        pid = int(existing.get("pid") or 0)
    except (TypeError, ValueError):
        pid = 0
    if not (pid and pid_alive(pid)):
        try:
            os.remove(lock_path(name))
        except OSError:
            pass


# ---------------------------------------------------------------- 执行

def execute_once(spec: dict) -> tuple[int, str]:
    """跑一次，返回 (exit_code, 日志摘要)。"""
    cmd = command_for(spec)
    if not cmd:
        return 3, "job 未配置 command"
    env = dict(os.environ)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env["KAI_JOB_NAME"] = spec["name"]
    try:
        proc = subprocess.run(
            cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=int(spec.get("timeout_sec") or 1800), env=env,
        )
    except subprocess.TimeoutExpired:
        return 124, f"超时：{' '.join(cmd)}"
    except OSError as exc:
        return 127, f"启动失败：{exc}"
    tail = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if err:
        tail = (tail + "\n" + err).strip()
    return proc.returncode, tail[-4000:]


def run_job(spec: dict, force: bool = False) -> int:
    name = spec["name"]
    ensure_dirs()
    if not spec.get("enabled", True) and not force:
        append_log(name, "disabled，跳过")
        return 2
    lock = JobLock(name)
    if not lock.acquire():
        append_log(name, "已有实例在跑，跳过")
        return 2

    # 上轮成功标记必须在覆盖 running 之前读走：锁内先写 running，
    # 之后 read_status 读到的是自己，prev 只能提前取。
    prev = read_status(name)
    prev_ok_at = prev.get("last_success_at")
    prev_ok_date = prev.get("last_success_date")

    retry = spec.get("retry") or {}
    max_retries = int(retry.get("max_retries", DEFAULT_MAX_RETRIES))
    intervals = list(retry.get("intervals_sec") or DEFAULT_INTERVALS)
    # 只报告类 job：脚本以「有发现项」作为非零退出，但 job 是否成功应看「跑没跑完」。
    # 声明 ignore_exit_code=true 时，除超时/启动失败外一律视为成功，避免天天重试刷屏。
    ignore_rc = bool(spec.get("ignore_exit_code"))
    started = iso()
    attempts = 0
    code = 1
    tail = ""
    try:
        # running 状态在锁内提交：崩溃后 dashboard/CLI 看到的是 running 而不是
        # 陈旧的 success，catch-up 去重也不会把"死在半路"误判成"本周期已成功"。
        write_json(status_path(name), {
            "job": name,
            "title": spec.get("title") or name,
            "status": "running",
            "started_at": started,
            "last_run_at": started,
            "pid": os.getpid(),
            "schedule": spec.get("schedule") or {},
        })
        while attempts <= max_retries:
            attempts += 1
            code, tail = execute_once(spec)
            append_log(
                name,
                f"attempt {attempts}/{max_retries + 1} exit={code}\n{tail}",
            )
            if code == 0:
                break
            if ignore_rc and code not in (124, 127):
                append_log(name, "ignore_exit_code=true：非零退出（有发现项）不计失败")
                code = 0
                break
            if attempts > max_retries:
                break
            wait = int(intervals[min(attempts - 1, len(intervals) - 1)])
            append_log(name, f"失败，{wait}s 后重试（第 {attempts}/{max_retries} 次重试）")
            time.sleep(wait)

        ok = code == 0
        payload = {
            "job": name,
            "title": spec.get("title") or name,
            "status": "success" if ok else "failed",
            "exit_code": code,
            "attempts": attempts,
            "max_attempts": max_retries + 1,
            "started_at": started,
            "finished_at": iso(),
            "last_run_at": iso(),
            "last_success_at": iso() if ok else prev_ok_at,
            "last_success_date": today() if ok else prev_ok_date,
            "message": tail[-1500:],
            "log": log_path(name),
            "schedule": spec.get("schedule") or {},
        }
        # final 状态在锁内提交：解锁后再写会被后来的实例覆盖（A 写"成功"
        # 盖掉 B 的 running），提交与解锁必须是原子对。
        write_json(status_path(name), payload)
    finally:
        lock.release()

    ok = code == 0
    append_log(name, f"收口 status={'success' if ok else 'failed'} attempts={attempts}")
    return 0 if ok else 1


def _same_iso_week(date_str, ref) -> bool:
    """last_success_date（YYYY-MM-DD）与 ref 是否落在同一 ISO 年周。"""
    try:
        d = date.fromisoformat(str(date_str))
    except Exception:
        return False
    return d.isocalendar()[:2] == ref.date().isocalendar()[:2]


def catch_up(jobs: dict[str, dict], force: bool = False) -> int:
    """到点但本周期（daily：当日；weekly：本周）未成功则补跑，等价 missed_policy=run-once。
    触发点：09:00、开机登录后、以及每 3 小时的兜底巡检。
    语义对齐「09:00 或之后首次打开应用」；weekly 只要本周排期时刻已过且本周未成功就补，
    不要求当天正好是排期日，故关机错过也能在下一次触发时补上。
    """
    current = now()
    codes = []
    for name, spec in jobs.items():
        if not spec.get("enabled", True):
            continue
        sched = spec.get("schedule") or {}
        kind = sched.get("kind", "daily")
        hhmm = schedule_time(spec)
        if not hhmm:
            continue
        hour, minute = (int(x) for x in hhmm.split(":"))
        st = read_status(name)

        if kind == "weekly":
            # weekday 采用 1=周一 … 7=周日（与 job json 里人写法一致）
            want = 0 if sched.get("weekday") is None else (int(sched["weekday"]) - 1) % 7
            due = (current - timedelta(days=(current.weekday() - want) % 7)).replace(
                hour=hour, minute=minute, second=0, microsecond=0
            )
            if current < due and not force:
                continue
            if not force and st.get("last_success_date") and _same_iso_week(st["last_success_date"], current):
                append_log(name, "catch-up：本周已成功，跳过")
                continue
            append_log(name, f"catch-up：本周未成功，补跑（计划 weekly 周{want + 1} {hhmm}）")

        elif kind == "daily":
            due = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if current < due and not force:
                continue
            if not force and st.get("last_success_date") == today():
                append_log(name, "catch-up：本日已成功，跳过")
                continue
            append_log(name, f"catch-up：本日未成功，补跑（计划 daily {hhmm}）")

        else:
            continue

        codes.append(run_job(spec, force=True))
    if 1 in codes:
        return 1
    if 0 in codes:
        return 0
    return 2


def prune_logs(days: int = KEEP_DAYS) -> None:
    if not os.path.isdir(LOG_DIR):
        return
    cutoff = now().timestamp() - days * 86400
    for fn in os.listdir(LOG_DIR):
        path = os.path.join(LOG_DIR, fn)
        try:
            if os.path.getmtime(path) < cutoff:
                os.remove(path)
        except OSError:
            continue


def build_snapshot(jobs: dict[str, dict]) -> list[dict]:
    """共享状态快照：CLI（list/status）与 dashboard 用同一份事实。

    纯读：不建目录、不删日志、不写任何文件。job 定义（jobs/*.json）提供
    标题与排期，state/jobs/*.status.json 提供运行结果；两侧拼出来，
    dashboard 就不可能与 CLI 看到不同的"有哪些 job"。
    """
    rows = []
    for name, spec in jobs.items():
        st = read_status(name)
        rows.append({
            "job": name,
            "title": spec.get("title") or name,
            "schedule": schedule_time(spec) or "-",
            "status": st.get("status") or "never",
            "last_run_at": st.get("last_run_at") or "-",
            "last_success_at": st.get("last_success_at") or "-",
            "attempts": st.get("attempts"),
            "exit_code": st.get("exit_code"),
        })
    return rows


def print_status(jobs: dict[str, dict], as_json: bool) -> None:
    rows = build_snapshot(jobs)
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    if not rows:
        print("没有 job 定义（jobs/*.json）")
        return
    def short(ts):
        return str(ts)[:19].replace("T", " ") if ts and ts != "-" else "-"

    def dwidth(text):
        """显示宽度：CJK 按 2 计，保证中文表头与 ASCII 数据列对齐。"""
        return sum(2 if ord(ch) > 0x2E80 else 1 for ch in str(text))

    def pad(text, width):
        text = str(text)
        return text + " " * max(0, width - dwidth(text))

    cols = [("JOB", 24), ("时间", 8), ("状态", 10), ("上次运行", 20), ("上次成功", 20), ("尝试", 6), ("退出", 0)]
    head = "".join(pad(name, width) for name, width in cols)
    print(head)
    print("-" * dwidth(head.rstrip()))
    for r in rows:
        vals = [
            (r["job"], 24), (r["schedule"], 8), (r["status"], 10),
            (short(r["last_run_at"]), 20), (short(r["last_success_at"]), 20),
            (r["attempts"] or "-", 6), (r["exit_code"], 0),
        ]
        print("".join(pad(v, w) for v, w in vals))


# ---------------------------------------------------------------- CLI

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="job_runner.py", description="kai-mode 后台 job 执行器")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="列出 job 及其最近状态")
    p_run = sub.add_parser("run", help="执行 job（含失败重试）")
    p_run.add_argument("--job")
    p_run.add_argument("--all", action="store_true")
    p_run.add_argument("--force", action="store_true", help="忽略 enabled 与当日成功标记")
    p_acc = sub.add_parser("catch-up", help="到点未成功则补跑（登录后调用）")
    p_acc.add_argument("--force", action="store_true")
    p_st = sub.add_parser("status", help="查看状态")
    p_st.add_argument("job", nargs="?", help="只看某个 job（省略则看全部）")
    p_st.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    # 读命令（list/status）纯读：不建目录、不 prune 日志。
    # 写路径（run/catch-up）才允许副作用；run_job/catch_up/append_log
    # 内部按需 ensure_dirs。
    if args.cmd in ("run", "catch-up"):
        ensure_dirs()
        prune_logs()
    jobs = load_jobs()

    if args.cmd == "list":
        print_status(jobs, as_json=False)
        return 0
    if args.cmd == "status":
        only = getattr(args, "job", None)
        if only:
            if only not in jobs:
                print(f"未知 job：{only}；已有：{', '.join(jobs)}")
                return 3
            jobs = {only: jobs[only]}
        print_status(jobs, as_json=args.json)
        return 0
    if args.cmd == "catch-up":
        return catch_up(jobs, force=args.force)
    if args.cmd == "run":
        if args.all:
            codes = [run_job(spec, force=args.force) for spec in jobs.values()]
            return 0 if codes and all(c == 0 for c in codes) else 1
        if not args.job:
            print("需要 --job <name> 或 --all", file=sys.stderr)
            return 3
        spec = jobs.get(args.job)
        if not spec:
            print(f"未知 job：{args.job}；已有：{', '.join(jobs) or '无'}", file=sys.stderr)
            return 3
        return run_job(spec, force=args.force)
    return 3


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    raise SystemExit(main(sys.argv[1:]))
