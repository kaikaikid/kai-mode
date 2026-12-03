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

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>kai-mode 后台 job 状态</title>
<style>
  :root {{ --bg:#0f1216; --panel:#171c22; --line:#2a323c; --text:#e6edf3; --muted:#8b98a5;
           --ok:#3fb950; --bad:#f85149; --warn:#d29922; --muted2:#6e7681; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:28px; background:var(--bg); color:var(--text);
          font:14px/1.6 "Segoe UI","Microsoft YaHei",system-ui,sans-serif; }}
  h1 {{ margin:0 0 6px; font-size:22px; }}
  .sub {{ color:var(--muted); margin:0 0 20px; }}
  .chips {{ display:flex; gap:10px; flex-wrap:wrap; margin-bottom:22px; }}
  .chip {{ background:var(--panel); border:1px solid var(--line); border-radius:999px;
           padding:6px 14px; color:var(--muted); }}
  .chip b {{ color:var(--text); }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(340px,1fr)); gap:16px; }}
  .card {{ background:var(--panel); border:1px solid var(--line); border-radius:14px;
           padding:18px; border-top:4px solid var(--muted2); }}
  .card.ok {{ border-top-color:var(--ok); }}
  .card.bad {{ border-top-color:var(--bad); }}
  .card.warn {{ border-top-color:var(--warn); }}
  .card header {{ display:flex; justify-content:space-between; gap:12px; align-items:flex-start; }}
  h2 {{ margin:0; font-size:16px; }}
  .job {{ margin:4px 0 0; color:var(--muted); font-size:12px; }}
  .badge {{ border-radius:999px; padding:3px 10px; font-size:12px; white-space:nowrap;
            border:1px solid var(--line); }}
  .badge.ok {{ color:var(--ok); border-color:var(--ok); }}
  .badge.bad {{ color:var(--bad); border-color:var(--bad); }}
  .badge.warn {{ color:var(--warn); border-color:var(--warn); }}
  .badge.muted {{ color:var(--muted); }}
  dl {{ display:grid; grid-template-columns:1fr 1fr; gap:8px 14px; margin:14px 0; }}
  dl div {{ display:flex; flex-direction:column; }}
  dt {{ color:var(--muted); font-size:12px; }}
  dd {{ margin:0; font-variant-numeric:tabular-nums; }}
  details {{ border-top:1px dashed var(--line); padding-top:8px; margin-top:8px; }}
  summary {{ cursor:pointer; color:var(--muted); }}
  pre {{ white-space:pre-wrap; word-break:break-word; background:#0b0e12; border:1px solid var(--line);
         border-radius:8px; padding:10px; max-height:260px; overflow:auto; font-size:12px; }}
  .path {{ color:var(--muted2); font-size:11px; margin:10px 0 0; word-break:break-all; }}
</style>
</head>
<body>
  <h1>kai-mode 后台 job 状态</h1>
  <p class="sub">手动激活模式：脚本执行，不唤醒 agent 会话。生成于 {html.escape(now)}</p>
  <div class="chips">
    <span class="chip">job <b>{len(rows)}</b></span>
    <span class="chip">成功 <b>{ok}</b></span>
    <span class="chip">失败 <b>{bad}</b></span>
  </div>
  <main class="grid">{''.join(cards) or '<p class="sub">还没有 job 状态文件。</p>'}</main>
</body>
</html>
"""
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
