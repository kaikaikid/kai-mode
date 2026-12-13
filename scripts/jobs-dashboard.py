#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""jobs-dashboard —— 把 state/jobs/*.status.json 渲染成一张自包含状态页（stdlib only）。

用途：定时任务改为手动激活后，给人一个「一眼看全」的入口。
  python scripts/jobs-dashboard.py            # 只渲染并打印摘要
  python scripts/jobs-dashboard.py --open     # 渲染后打开 HTML
输出：state/jobs/dashboard.html（单文件、内联 CSS、零外链、零脚本）。
"""
from __future__ import annotations

import argparse

import build_ui  # 统一外壳：令牌 + kai-ui 组件 + 页面注册表
import datetime as dt
import html
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(REPO, "state", "jobs")
DEFS = os.path.join(REPO, "jobs")
OUT = os.path.join(STATE, "dashboard.html")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from job_runner import build_snapshot, load_jobs  # noqa: E402  # 与 CLI 同一份快照

STATUS_LABEL = {
    "success": ("成功", "ok"),
    "failed": ("失败", "bad"),
    "running": ("运行中", "warn"),
    "skipped": ("跳过", "muted"),
    "unknown": ("未知", "muted"),
}


def load_json(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def tail(path: str, n: int = 12) -> str:
    if not path or not os.path.isfile(path):
        return ""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        return "".join(lines[-n:]).strip()
    except Exception:
        return ""


def fmt_ts(value: str | None) -> str:
    if not value:
        return "—"
    return str(value).replace("T", " ").replace("+08:00", "")


DASH_CSS = """<style>
  .dash-sub { color: var(--ink-55); margin: 0 0 18px; }
  .chips { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 22px; }
  .chip { background: var(--card); border: 1px solid var(--line); border-radius: 999px;
          padding: 6px 14px; color: var(--ink-55); font-size: var(--fs-meta); }
  .chip b { color: var(--ink); font-variant-numeric: tabular-nums; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; }
  .card { background: var(--card); border: 1px solid var(--line); border-radius: var(--r-inner);
          padding: 18px; border-top: 4px solid var(--ink-42); }
  .card.ok { border-top-color: var(--olive); }
  .card.bad { border-top-color: var(--wine); }
  .card.warn { border-top-color: var(--ochre); }
  .card header { display: flex; justify-content: space-between; gap: 12px; align-items: flex-start; }
  .card h2 { margin: 0; font-size: var(--fs-card-title); color: var(--ink); }
  .job { margin: 4px 0 0; color: var(--ink-55); font-size: var(--fs-meta); }
  .badge { border-radius: 999px; padding: 3px 10px; font-size: var(--fs-meta); white-space: nowrap;
           border: 1px solid var(--line); }
  .badge.ok { color: var(--olive); border-color: var(--olive); }
  .badge.bad { color: var(--wine); border-color: var(--wine); }
  .badge.warn { color: var(--ochre); border-color: var(--ochre); }
  .badge.muted { color: var(--ink-42); }
  dl { display: grid; grid-template-columns: 1fr 1fr; gap: 8px 14px; margin: 14px 0; }
  dl div { display: flex; flex-direction: column; }
  dt { color: var(--ink-55); font-size: var(--fs-meta); }
  dd { margin: 0; color: var(--ink); font-variant-numeric: tabular-nums; }
  details { border-top: 1px dashed var(--line); padding-top: 8px; margin-top: 8px; }
  summary { cursor: pointer; color: var(--ink-55); }
  pre { white-space: pre-wrap; word-break: break-word; background: var(--soft); color: var(--ink);
        border: 1px solid var(--line); border-radius: var(--r-input); padding: 10px;
        max-height: 260px; overflow: auto; font-size: var(--fs-meta); }
  .path { color: var(--ink-42); font-size: var(--fs-label); margin: 10px 0 0; word-break: break-all; }
</style>"""

def render() -> tuple[str, list[dict]]:
    # 与 CLI 同一份快照：有哪些 job、什么状态，以 job_runner.build_snapshot
    # 为准；dashboard 只在上面补展示用的 message/log Tail，不再自己扫盘拼事实。
    rows: list[dict] = []
    for snap in build_snapshot(load_jobs()):
        name = snap["job"]
        st = load_json(os.path.join(STATE, f"{name}.status.json"))
        status = snap["status"] if snap["status"] != "never" else "unknown"
        label, cls = STATUS_LABEL.get(status, STATUS_LABEL["unknown"])
        rows.append({
            "name": name,
            "title": snap["title"],
            "status": status,
            "label": label,
            "cls": cls,
            "last_run": fmt_ts(snap["last_run_at"] if snap["last_run_at"] != "-" else None),
            "last_success": fmt_ts(snap["last_success_at"] if snap["last_success_at"] != "-" else None),
            "attempts": snap["attempts"] if snap["attempts"] is not None else "—",
            "exit_code": snap["exit_code"] if snap["exit_code"] is not None else "—",
            "message": (st.get("message") or "").strip(),
            "log": st.get("log") or "",
            "schedule": st.get("schedule") or load_json(os.path.join(DEFS, f"{name}.json")).get("schedule") or {},
            "log_tail": tail(st.get("log") or "", 12),
        })

    ok = sum(1 for r in rows if r["status"] == "success")
    bad = sum(1 for r in rows if r["status"] == "failed")
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")

    def sched_text(s: dict) -> str:
        if not s:
            return "—"
        kind = s.get("kind") or ""
        if kind == "daily":
            return f"每日 {s.get('time', '')}"
        if kind == "weekly":
            return f"每周 {s.get('weekday', '')} {s.get('time', '')}"
        if kind == "interval":
            return f"每 {s.get('amount', '')} {s.get('unit', '')}"
        return json.dumps(s, ensure_ascii=False)

    cards = []
    for r in rows:
        msg = html.escape(r["message"][:600])
        log_tail = html.escape(r["log_tail"])
        cards.append(f"""
    <article class="card {r['cls']}">
      <header>
        <div>
          <h2>{html.escape(r['title'])}</h2>
          <p class="job">{html.escape(r['name'])} · {html.escape(sched_text(r['schedule']))}</p>
        </div>
        <span class="badge {r['cls']}">{r['label']}</span>
      </header>
      <dl>
        <div><dt>上次运行</dt><dd>{html.escape(r['last_run'])}</dd></div>
        <div><dt>上次成功</dt><dd>{html.escape(r['last_success'])}</dd></div>
        <div><dt>尝试</dt><dd>{html.escape(str(r['attempts']))}</dd></div>
        <div><dt>退出码</dt><dd>{html.escape(str(r['exit_code']))}</dd></div>
      </dl>
      <details><summary>运行摘要</summary><pre>{msg or '—'}</pre></details>
      <details><summary>日志尾部</summary><pre>{log_tail or '—'}</pre></details>
      <p class="path">{html.escape(r['log'] or '')}</p>
    </article>""")

# 外壳统一由 build_ui 提供（令牌 + kai-ui 组件 + 注册表），这里只留本页局部样式
    body = f"""<p class="dash-sub">生成于 {html.escape(now)}</p>
  <div class="chips">
    <span class="chip">job <b>{len(rows)}</b></span>
    <span class="chip">成功 <b>{ok}</b></span>
    <span class="chip">失败 <b>{bad}</b></span>
  </div>
  <div class="grid">{''.join(cards) or '<p class="dash-sub">还没有 job 状态文件。</p>'}</div>"""

    page = build_ui.document(
        "后台 job 状态",
        "console",
        DASH_CSS + "\n" + body,
        subtitle="手动激活模式：脚本执行，不唤醒 agent 会话",
    )
    os.makedirs(STATE, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    return OUT, rows


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="jobs-dashboard.py", description="job 状态可视化")
    ap.add_argument("--open", action="store_true", help="渲染后用默认浏览器打开")
    args = ap.parse_args(argv)
    out, rows = render()
    print(f"状态页：{out}")
    for r in rows:
        print(f"  [{r['label']}] {r['name']:<22} 上次运行 {r['last_run']}  退出 {r['exit_code']}")
    if args.open:
        os.startfile(out)  # type: ignore[attr-defined]
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    raise SystemExit(main(sys.argv[1:]))
