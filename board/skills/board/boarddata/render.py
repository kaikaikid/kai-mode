# -*- coding: utf-8 -*-
"""渲染：库 → board.json（AI 面）＋ index.html（人面）。

只读。不采集、不判阶段、不改任何状态。
AI 侧只读 board.json（摘要层，有字节上限）；index.html 是人读面，禁止当数据源解析。

人读面按 Diagram Design 的 editorial 皮肤做（tokens 见 CSS 的 `:root`）：
纸色底、墨色字、1–2 处赭色焦点、发丝线代替阴影、四号网格间距。
焦点色只表示一件事：**有活要干**（方向句的红线 ＋ 待发货段 ＋ 源失败点）。
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path
from datetime import date, datetime

from . import db, stage as stage_mod
from .uids import norm_repo, repo_of_url, short_repo

BOARD_SCHEMA = "board/1"
HISTORY_FILENAME = db.HISTORY_FILENAME  # 存储正主在 db；这里只留别名，值不许另起
HUMAN_ONLY_KEYS = ("all_open",)             # 只给人看的键，不进 AI 字节预算
TREND_KEEP = db.TREND_KEEP                   # 折线画近多少轮（与存储同口径）

# 焦点阶段：只有它被赭色点亮（0 张时不着色——没活要干就别喊）
FOCAL_STAGE = "to_ship"

LABELS = {
    "flights": "任务看板",
    "tickets": "TICKETS",
    "schedule": "任务表",
    "roster": "ROSTER",
    "ticket": "票号",
    "content": "内容",
    "stage": "阶段",
    "owner": "负责角色",
    "lane": "工作树槽位",
    "summary": "内容",
    "note": "备注",
}


# ── KPI ────────────────────────────────────────────────────────────

def compute_kpi(flights: list[dict]) -> dict:
    today = date.today().isoformat()
    flying = {"flying", "review"}
    by_stage: dict[str, int] = {}
    for f in flights:
        k = f.get("stage") or "undefined"
        by_stage[k] = by_stage.get(k, 0) + 1
    k = {
        "total": len(flights),
        "open": sum(1 for f in flights if f.get("open")),
        "by_stage": by_stage,
        "in_flight": sum(1 for f in flights if f["stage"] in flying),
        "to_ship": by_stage.get("to_ship", 0),
        "ready": by_stage.get("ready", 0),
        "queued": by_stage.get("queued", 0),
        "hold": by_stage.get("hold", 0),
        # 停滞单独计数：它不算施工中（挂着分支不动 ≠ 有人在敲）
        "stale": by_stage.get("stale", 0),
        "unresolved": by_stage.get("unresolved", 0),
        "closed": by_stage.get("closed", 0),
        # 未收尾拆两半：有票面的（＝GitHub open 里能对上）与没票面的（残留分支／无票热修）。
        # 不拆的话"板上 57 vs GitHub 52"这种差额只能靠人来问、来猜。
        "open_with_face": sum(1 for f in flights if f.get("open") and (f.get("url") or "")),
        "open_no_face": sum(1 for f in flights if f.get("open") and not (f.get("url") or "")),
        "closed_today": sum(1 for f in flights
                            if (f.get("closed_at") or "").startswith(today)),
        "planned": sum(1 for f in flights if f.get("planned")),
    }
    k["ready_plus_queued"] = k["ready"] + k["queued"]
    return k


def direction_sentence(kpi: dict, cfg: dict) -> str:
    for v in (cfg.get("direction") or {}).get("variants") or []:
        when = v.get("when")
        if when == "to_ship" and kpi["to_ship"]:
            return _fill(v.get("template", ""), kpi)
        if when == "no_to_ship" and not kpi["to_ship"]:
            return _fill(v.get("template", ""), kpi)
    return _fill((cfg.get("direction") or {}).get("template", ""), kpi)


def _fill(tpl: str, kpi: dict) -> str:
    for k, v in kpi.items():
        if isinstance(v, (dict, list)):
            continue
        tpl = tpl.replace("{%s}" % k, str(v))
    return tpl


# ── 摘要层（AI 面）────────────────────────────────────────────────

def _chain_order(cfg: dict) -> dict:
    order = {}
    for i, s in enumerate(list(cfg.get("stages") or [])
                          + list(cfg.get("off_chain_stages") or [])):
        order[s.get("key") or ""] = i
    return order


def _sort_flights(rows: list[dict], order: dict) -> list[dict]:
    """先按阶段链序，同阶段内新的在前。"""
    rows = sorted(rows, key=lambda f: f.get("updated_at") or "", reverse=True)
    return sorted(rows, key=lambda f: order.get(f.get("stage") or "", 999))


def _face_row(f: dict, cfg: dict) -> dict:
    """人面一行：把库里躺着、以前没上页面的字段全带上。"""
    labels = [x.strip() for x in (f.get("labels") or "").split(",") if x.strip()]
    nxt = (cfg.get("next_text") or {}).get(f.get("stage") or "", "")
    return {
        "ticket": f.get("ticket"), "title": f.get("title"),
        "stage": f.get("stage"), "stage_label": f.get("stage_label"),
        "next_label": "" if nxt == f.get("stage_label") else nxt,
        "owner": f.get("owner") or "", "owner_from": f.get("owner_from") or "",
        "why": f.get("why") or "", "url": f.get("url") or "",
        "milestone": f.get("milestone") or "",
        "risk": next((l.split(":", 1)[1] for l in labels if l.startswith("risk:")), ""),
        "prio": next((l for l in labels if len(l) == 2 and l[0] == "P"), ""),
        "updated_at": f.get("updated_at") or "",
        "stale_days": f.get("stale_days"), "prev_stage": f.get("prev_stage") or "",
    }


def _degraded(sources: dict) -> list[dict]:
    """源没全绿就点名——静默少票比报错更坏。"""
    return [{"id": k, "status": (v or {}).get("status") or "",
             "detail": (v or {}).get("detail") or ""}
            for k, v in (sources or {}).items()
            if (v or {}).get("status") not in ("ok", None)]


# history 存储归 db 拥有（R9）：本模块只读趋势线做展示，不直接碰文件。
# read_trend/append_history 留作兼容别名，一律转调 db；
# 新代码请直接用 db.read_trend / db.append_history。


def read_trend(board_dir: str | None, keep: int = TREND_KEEP) -> list[dict]:
    """兼容别名：读 history.jsonl 末尾 N 轮。正主在 db.read_trend。"""
    return db.read_trend(board_dir, keep=keep)


def append_history(board_dir: str, run_id: str, kpi: dict, sources: dict,
                   coding_trend: dict | None = None) -> bool:
    """兼容别名：追写一行 KPI。正主在 db.append_history。

    注意调用时机：只能在产物（board.json/index.html）落盘成功之后，
    否则趋势线会先含本轮、页面却还是旧快照。走 refresh writer。
    """
    return db.append_history(board_dir, run_id, kpi, sources, coding_trend)


# ── 执行内核面（coding-runs 源）─────────────────────────────────────
#
# 三问：现在需要我做什么 / 系统健康吗 / 这件事的来龙去脉。
# 这里只做前两问的摘要；完整任务图仍在 .coding/runs/*/state.json。

CODING_PHASE_ORDER = {"blocked": 0, "closing": 1, "reviewing": 2,
                      "delegating": 3, "design": 4, "planning": 5,
                      "queued": 6, "done": 7, "cancelled": 8, "failed": 9}
CODING_NEEDS_ORDER = {"blocked": 0, "gate": 1, "session": 2, "ship": 3}


def _coding_needs(row: dict) -> tuple[str, str]:
    """一个 run 现在是否需要人；返回 (kind, why)，不需要返回 ("", "")。"""
    phase = row.get("phase") or ""
    gates = row.get("gates") or {}
    if phase == "blocked":
        return "blocked", row.get("next_action") or "run blocked"
    # rejected 门也是停点：cmd_gate reject 后 run 停在该阶段等人重定，
    # 只认 pending 会让被拒的 run 永久卡死在页面外。
    if phase == "closing" and gates.get("g2") in {"pending", "rejected"}:
        return "gate", "等 G2 发货" if gates.get("g2") == "pending" else "G2 被拒 · 回审查后重发货"
    if phase == "planning" and gates.get("g0") in {"pending", "rejected"}:
        return "gate", "等 G0 计划" if gates.get("g0") == "pending" else "G0 被拒 · 等重规划"
    if phase == "design" and gates.get("g1") in {"pending", "rejected"}:
        return "gate", "等 G1 设计" if gates.get("g1") == "pending" else "G1 被拒 · 等改设计"
    for s in row.get("sessions") or []:
        if s.get("status") == "failed":
            return "session", f"{s.get('task_id') or 'worker'} 失败"
    ship = row.get("ship") or {}
    if ship and ship.get("ok") is False:
        return "ship", ship.get("message") or "发货失败"
    return "", ""


def _coding_gate_waiting(row: dict) -> bool:
    """只有「当前阶段真的在等的那道门」才算 gate_pending；别的门 pending 是正常态。
    rejected 也算等门：run 停在那里等人，与 pending 同性质。"""
    phase = row.get("phase") or ""
    gates = row.get("gates") or {}
    waiting = {"pending", "rejected"}
    return ((phase == "planning" and gates.get("g0") in waiting)
            or (phase == "design" and gates.get("g1") in waiting)
            or (phase == "closing" and gates.get("g2") in waiting))


def _coding_run_view(row: dict) -> dict:
    return {
        "run_id": row.get("run_id") or "",
        "issue": row.get("issue") or "",
        "phase": row.get("phase") or "",
        "stage": row.get("stage") or "",
        "priority": row.get("priority") or "normal",
        "fleet_id": row.get("fleet_id") or "",
        "gates": row.get("gates") or {},
        "tasks": {"total": _safe_int(row.get("tasks_total")),
                  "done": _safe_int(row.get("tasks_done")),
                  "running": _safe_int(row.get("tasks_running")),
                  "blocked": _safe_int(row.get("tasks_blocked"))},
        "sessions": row.get("sessions") or [],
        "ship": row.get("ship") or {},
        "next_action": row.get("next_action") or "",
        "updated_at": row.get("updated_at") or "",
        "age_min": row.get("age_min"),
        "branch": row.get("branch") or "",
        "worktree": row.get("worktree") or "",
    }


def _build_coding(rows: list[dict], cfg: dict, history: list[dict] | None = None) -> dict:
    """把 coding_run 行整理成执行内核面摘要；没有 run 时返回空壳。"""
    summary_cfg = cfg.get("summary") or {}
    max_runs = int(summary_cfg.get("coding_max_runs") or 20)
    max_needs = int(summary_cfg.get("coding_needs_max") or 8)

    needs = []
    for row in rows:
        kind, why = _coding_needs(row)
        if kind:
            needs.append({"run_id": row.get("run_id") or "", "issue": row.get("issue") or "",
                          "phase": row.get("phase") or "", "kind": kind, "why": why,
                          "age_min": row.get("age_min")})
    needs.sort(key=lambda n: (CODING_NEEDS_ORDER.get(n["kind"], 9),
                              -(n.get("age_min") or 0)))

    ordered = sorted(rows, key=lambda r: (0 if _coding_needs(r)[0] else 1,
                                          CODING_PHASE_ORDER.get(r.get("phase") or "", 99),
                                          -(r.get("age_min") or 0)))
    truncated = len(ordered) > max_runs
    runs = [_coding_run_view(r) for r in ordered[:max_runs]]

    fleets: dict[str, dict] = {}
    for row in rows:
        fid = row.get("fleet_id") or "default"
        f = fleets.setdefault(fid, {"fleet_id": fid, "ships": 0, "ship_limit": 0,
                                    "crew": 0, "crew_limit": 0, "urgent": 0})
        # 与控制面 slot_usage 同一口径：queued 不占 run 名额（排队不算施工中）。
        if row.get("phase") not in {"done", "cancelled", "failed", "queued"}:
            f["ships"] += 1
            f["ship_limit"] = max(f["ship_limit"], _safe_int(row.get("ship_limit")))
        f["crew"] += _safe_int(row.get("tasks_running"))
        f["crew_limit"] = max(f["crew_limit"], _safe_int(row.get("crew_limit")))
        if row.get("priority") == "urgent":
            f["urgent"] += 1

    return {
        "fleets": [fleets[k] for k in sorted(fleets)],
        "needs_person": needs[:max_needs],
        "runs": runs,
        "counts": {
            "runs": len(rows),
            "blocked": sum(1 for r in rows if r.get("phase") == "blocked"),
            "gate_pending": sum(1 for r in rows if _coding_gate_waiting(r)),
            "urgent": sum(1 for r in rows if r.get("priority") == "urgent"),
            "needs_person": len(needs),
            "truncated": truncated,
        },
        "trend": _coding_trend(history),
    }


CODING_TREND_KEEP = 12


def _safe_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _coding_trend(history: list[dict] | None) -> list[dict]:
    """最近 N 轮的执行内核概览（给折线）：施工中 / 需要人 / blocked / 等门。

    每轮刷板时 `coding_run` 表都被整表替换，历史从 history.jsonl 的 kpi 侧照不进来，
    所以在 append_history 侧另记一份 coding 快照（`coding_trend` 键），这里只读。
    老行没有该键 ⇒ 跳过，不冒充 0。
    """
    out = []
    for r in (history or []):
        ct = r.get("coding_trend")
        if isinstance(ct, dict):
            out.append({"at": r.get("at") or "", **ct})
    return out[-CODING_TREND_KEEP:]


def build_summary(conn, cfg: dict, board_dir: str | None = None) -> dict:
    run = db.latest_run(conn)
    summary_cfg = cfg.get("summary") or {}
    includes = summary_cfg.get("flight_stages")
    all_flights = db.fetch_flights(conn)                 # 全量＝KPI 与里程碑的分母
    flights = [f for f in all_flights
               if not includes or f.get("stage") in includes]
    schedules = db.fetch_schedules(conn, run) if run else []
    # 任务表只出「每个槽位自己最新那张表」：各槽位写表的日子不一样
    # （康娜天天写；加急委托槽位只在有加急活时才写），取**全场**最大日期会把落后
    # 槽位的整张表筛掉（2026-10-29 实测：主/副槽位 10-29、加急委托槽位 10-27
    # ⇒ 加急委托槽位的行一条不剩，看着像"加急委托手上没活"）。
    if schedules:
        latest: dict[str, str] = {}
        for s in schedules:
            lane = s.get("lane") or ""
            d = s.get("table_date") or ""
            if d > latest.get(lane, ""):
                latest[lane] = d
        schedules = [s for s in schedules
                     if (s.get("table_date") or "") == latest.get(s.get("lane") or "", "")]
    # 加急腿：加急委托槽位的任务行 ＋ 打了加急标签的开放票。两条信号任一成立就亮。
    urgent_cfg = (cfg.get("view") or {}).get("urgent") or {}
    urgent_lanes = set(urgent_cfg.get("lanes") or ["ace"])
    urgent_label = urgent_cfg.get("label") or "ace-queue"
    ace_sched = [s for s in schedules if (s.get("lane") or "") in urgent_lanes]
    schedules = [s for s in schedules if (s.get("lane") or "") not in urgent_lanes]
    # 「在手」＝票还没关。任务表里留着已关票的行是完工留痕，不是待办
    # （2026-10-29 实测：6 张 ace-queue 票全部已关，却仍被算成 6 张超编）。
    closed = {f.get("ticket") for f in all_flights if not f.get("open")}
    ace_sched = [s for s in ace_sched if (s.get("ticket") or "") not in closed]
    ace_tickets = [f for f in all_flights
                   if f.get("open")
                   and urgent_label in [x.strip() for x in (f.get("labels") or "").split(",")]]
    kpi = compute_kpi(all_flights)
    sources = db.fetch_sources(conn)
    runtime = db.fetch_runtime(conn)
    coding_rows = db.fetch_coding(conn, run) if run else []
    trend = read_trend(board_dir)
    # 本轮 coding 计数先算出来，append_history 写进 history 后 trend 才含本轮；
    # 顺序反了会永远少一轮（审查发现）。
    coding_payload = _build_coding(coding_rows, cfg, history=trend)

    # 按阶段链顺序排（库只按 stage 字母序，链序只有配置知道）；同阶段内新的在前
    order = _chain_order(cfg)
    flights = _sort_flights(flights, order)

    max_flights = int(summary_cfg.get("max_flights") or 20)
    # AI 面的判据留首句就够（全文在人面展开行里）。不截的话一条 800 字的任务表备注
    # 能把 20 行的预算吃光——实测 board.json 被裁到只剩 1 张票，那就是假"没事干"。
    ai_why_chars = int(summary_cfg.get("ai_why_chars") or 160)
    keep = summary_cfg.get("flight_fields") or [
        "ticket", "title", "stage", "stage_label", "next_label", "owner",
        "why", "updated_at", "milestone", "url", "labels", "owner_from",
        "stale_days"]
    shown = []
    for f in flights[:max_flights]:
        row = {}
        for k in keep:
            if k == "next_label":
                nxt = (cfg.get("next_text") or {}).get(f["stage"], "")
                # 下一步等于阶段名时它没说新东西，别在界面上重复一遍
                row[k] = "" if nxt == f.get("stage_label") else nxt
            else:
                v = f.get(k)
                if k == "why" and isinstance(v, str) and len(v) > ai_why_chars:
                    v = v[:ai_why_chars].rstrip() + "…"
                row[k] = v
        shown.append(row)

    # 卡点 / 里程碑：从 *全量* flights 算（shown 截断到 max_flights，会漏掉 hold 票）。
    blocked = [{"ticket": f.get("ticket"), "title": f.get("title"),
                "owner": f.get("owner") or "", "why": f.get("why") or ""}
               for f in all_flights if (f.get("stage") or "") == "hold"][:8]
    # 里程碑进度必须用全量分母：以前用被 flight_stages 过滤掉的列表（不含 closed），
    # 进度条恒 0%——那是算错，不是真没进度。
    ms_groups: dict[str, list] = {}
    for f in all_flights:
        ms_groups.setdefault(f.get("milestone") or "（无里程碑）", []).append(f)
    milestones = [{"name": ms, "total": len(fs),
                   "done": sum(1 for f in fs if (f.get("stage") or "") == "closed")}
                  for ms, fs in sorted(ms_groups.items(), key=lambda kv: -len(kv[1]))]

    return {
        "schema": BOARD_SCHEMA,
        "kind": "summary",
        "name": cfg.get("name"),
        "title": cfg.get("title") or cfg.get("name"),
        "subtitle": cfg.get("subtitle") or "",
        "generated_at": datetime.now().astimezone().replace(microsecond=0).isoformat(),
        "run_id": run,
        "stage_chain": stage_mod.stage_chain(cfg.get("stages") or []),
        "direction": direction_sentence(kpi, cfg),
        "kpi": kpi,
        "flights": shown,
        # 人面专用：未收尾全量、不截断。字节预算是给 AI 上下文用的，不该管人的屏幕。
        "all_open": [_face_row(f, cfg) for f in
                     _sort_flights([f for f in all_flights if f.get("open")], order)],
        "degraded": _degraded(sources),
        "trend": read_trend(board_dir),
        "schedules": [
            {"lane": s["lane"], "ticket": s["ticket"], "summary": s["summary"],
             "note": s["note"], "table_date": s.get("table_date") or ""} for s in schedules
        ][: int(summary_cfg.get("max_schedule_rows") or 20)],
        "urgent": {
            "label": urgent_label,
            "lanes": sorted(urgent_lanes),
            "rows": [{"lane": s["lane"], "ticket": s["ticket"], "summary": s["summary"],
                      "note": s["note"], "table_date": s.get("table_date") or ""}
                     for s in ace_sched],
            "tickets": [_face_row(f, cfg) for f in
                        _sort_flights(ace_tickets, _chain_order(cfg))],
        },
        "sources": sources,
        "runtime": runtime,
        "coding": coding_payload,
        "blocked": blocked,
        "milestones": milestones,
        "handoffs": db.fetch_handoffs(conn, run) if run else [],
        "counts": {"flights_total": len(flights), "flights_included": len(shown),
                   "flights_truncated": len(flights) > len(shown),
                   "open_total": kpi["open"]},
    }


def dumps(payload: dict, indent: int | None = None) -> bytes:
    return json.dumps(payload, ensure_ascii=False,
                      indent=indent).encode("utf-8")


def _cap_text(row: dict, key: str, cap: int) -> dict:
    """正文截断：超长只留首句 + 省略号。拷贝进出，不改原行。"""
    out = dict(row)
    text = out.get(key) or ""
    if len(text) > cap:
        out[key] = text[:cap].rstrip() + "…"
    return out


def _ai_face_urgent(urgent: dict, note_cap: int, why_cap: int) -> dict:
    """加急段的 AI 面拷贝：行备注与票面判据都截断（原文留给人面）。"""
    out = dict(urgent)
    out["rows"] = [_cap_text(r, "note", note_cap) for r in (urgent.get("rows") or [])]
    out["tickets"] = [_cap_text(t, "why", why_cap) for t in (urgent.get("tickets") or [])]
    return out


def trim_to_bytes(payload: dict, max_bytes: int,
                  indent: int | None = None) -> tuple[dict, bool]:
    """超限从尾部丢票，并标记截断（不静默超限）。

    `indent` 必须与真正写盘时一致：以前按紧凑 JSON 量、按 indent=1 写，
    量出来的字节比实际少约 20%，预算形同虚设（实测超预算 2.3 KB 还自认为合规）。
    """
    raw = dumps(payload, indent)
    if len(raw) <= max_bytes:
        return payload, False
    flights = payload.get("flights") or []
    while flights and len(raw) > max_bytes:
        flights.pop()
        payload["counts"]["flights_included"] = len(flights)
        payload["counts"]["flights_truncated"] = True
        raw = dumps(payload, indent)
    return payload, True


# ── 静态资源：源文件在 assets/，运行时读入后内联进单文件产物 ──────────
#
# 拆开是为了让样式与脚本能被独立编辑、独立 diff、独立 lint（原先 350 行 CSS
# 与 180 行 JS 埋在渲染函数上方，改一个色值要滚过整页 Python）。
# 产物侧规则不变：index.html 仍然自包含（<style> / <script> 内联、无外链、
# 无构建链）。同款思路见 Go 的 //go:embed、Rust 的 include_str!：源码分文件，
# 交付物单件。
#
# 缺文件即硬失败：不回退到任何内置拷贝，避免"两份真相"跑出不一致的板。

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def _asset(name: str) -> str:
    """读 assets/ 下的源文件。首行即内容；补一个前导换行，与原先内联写法逐字节一致。"""
    path = _ASSETS_DIR / name
    if not path.is_file():
        raise FileNotFoundError(
            "缺少静态资源 %s：渲染要求 assets/render.css 与 assets/render.js "
            "与 boarddata 同目录分发（安装或复制技能时勿漏 assets/）。" % path
        )
    return "\n" + path.read_text(encoding="utf-8")


# ── 人读面：设计 tokens ────────────────────────────────────────────
#
# 皮肤＝Diagram Design 内置 editorial 色板（未改品牌：本项目还没有品牌色）。
# 字体源＝system：看板在两台机器上离线打开，不引 Google Fonts（国内不可达，
# 且会挡住首屏）。装了 Geist / Instrument Serif 的机器自动用上，否则落到系统字。
# 要换成 web 字体：板配置 view.font_source = "web"。

# 源文件：boarddata/assets/render.css（加载见上方 _asset）
CSS = _asset("render.css")


def _esc(x) -> str:
    return html.escape("" if x is None else str(x))


# 字体源：缺省 system（零网络，离线可看，国内不受 fonts.googleapis 影响）。
# 要在有网环境用正版 Instrument Serif / Geist：板配置 view.font_source = "web"。
FONT_LINK = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
             'family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600'
             '&family=Geist+Mono:wght@400;500&display=swap">')


def _labels(cfg: dict) -> dict:
    d = dict(LABELS)
    d.update((cfg.get("view") or {}).get("labels") or {})
    return d


def _tag(f: dict) -> str:
    st = f.get("stage") or "undefined"
    lab = f.get("stage_label") or st
    return f'<span class="tag" data-s="{_esc(st)}">{_esc(lab)}</span>'


BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
CODE_RE = re.compile(r"`([^`]*)`")

def _keep1(m):
    return m.group(1)


def _plain(text) -> str:
    """任务表原文带的 markdown 记号洗掉——`**粗体**` 与反引号在页面上是噪音不是格式。"""
    s = str(text or "")
    s = re.sub(BOLD_RE, _keep1, s)
    s = re.sub(CODE_RE, _keep1, s)
    # 任务表原文里常有配不成对的记号（截断或手抖），成对洗完后落单的也清掉：
    # 这个域里 "**" 只可能是粗体、"`" 只可能是代码，不存在合法字面量。
    return s.replace("**", "").replace("`", "")


def _chain_cells(f: dict) -> str:
    """五格迷你阶段链：当前格着色，停滞／卡点转 danger。"""
    st = f.get("stage") or ""
    off = {"queued": ("排队", ""), "ready": ("可领", "d"), "hold": ("卡点", "e"),
           "stale": ("停滞", "e"), "assigned": ("已派未动", "d"),
           "unresolved": ("残留", "d"), "closed": ("收尾", "d")}
    idx = -1
    if st == "flying":
        idx = 1
    elif st == "review":
        idx = 2
    elif st == "to_ship":
        idx = 3
    cells = []
    for i in range(5):
        if idx >= 0:
            cells.append('<i class="on"></i>' if i == idx else "<i></i>")
        else:
            cls = off.get(st, ("", ""))[1]
            cells.append(f'<i class="{cls}"></i>' if i == 0 else "<i></i>")
    label = off.get(st, ("", ""))[0] if idx < 0 else (f.get("stage_label") or "")
    return f'<span class="chain">{"".join(cells)}</span><span class="stg">{_esc(label)}</span>'


def _badges(f: dict) -> str:
    out = []
    risk = f.get("risk") or ""
    if risk == "high":
        out.append('<span class="tag hi">risk:high</span>')
    elif risk:
        out.append(f'<span class="tag">risk:{_esc(risk)}</span>')
    if f.get("prio"):
        out.append(f'<span class="tag">{_esc(f["prio"])}</span>')
    return "".join(out)


def _age_cell(f: dict) -> str:
    days = f.get("stale_days")
    if days is None:
        days = stage_mod.dwell_days(f.get("updated_at"))
    if days is None:
        txt = "—"
    else:
        txt = "今天" if days == 0 else ("昨天" if days == 1 else f"{days} 天前")
    cls = "upd s" if f.get("stage") == "stale" else "upd"
    return f'<td class="{cls}">{_esc(txt)}</td>'


def _search_blob(f: dict) -> str:
    return _esc(" ".join(str(x or "") for x in (
        f.get("ticket"), f.get("title"), f.get("milestone"), f.get("owner"),
        f.get("why"), f.get("risk"), f.get("prio"))).lower())


def _repo_key(f: dict, cfg: dict) -> str:
    """行/卡所属仓库（``owner/name``）。

    多仓库板要能按仓库筛：票号本身不带仓库，有票面就认票面 URL，
    没票面的本地卡片与残留分支归本仓（板配置的 repo）。
    """
    return (norm_repo(repo_of_url(f.get("url") or ""))
            or norm_repo(cfg.get("repo")))


def _repo_attr(f: dict, cfg: dict) -> str:
    """data-repo 属性串；认不出仓库就不写（空串不等于匹配任何值）。"""
    k = _repo_key(f, cfg)
    return f' data-repo="{_esc(k)}"' if k else ""


def _repo_counts(payload: dict, cfg: dict) -> dict:
    """未收尾的仓库分布：{owner/name: 张数}。单仓板靠它决定要不要出仓库筛。"""
    out: dict[str, int] = {}
    for f in (payload.get("all_open") or []):
        k = _repo_key(f, cfg)
        if k:
            out[k] = out.get(k, 0) + 1
    return out


def _flight_rows(payload: dict, cfg: dict) -> str:
    """人面任务行：未收尾全量、按里程碑分组、组内链序→停滞天数降序。"""
    rows = payload.get("all_open") or []
    if not rows:
        return (f'<tr><td colspan="4" class="empty">'
                f'没有未收尾的票（源里读到 {payload.get("counts", {}).get("flights_total", 0)} 张）'
                f'</td></tr>')
    order = _chain_order(cfg)
    # 多仓库板：两个仓库可能各有一张 #12。票号不再唯一，行内定位键改用 uid；
    # 票号重号时补仓库短名，否则人面看不出是哪家的票。
    dup: dict[str, int] = {}
    for f in rows:
        t = f.get("ticket") or ""
        dup[t] = dup.get(t, 0) + 1
    groups: dict[str, list] = {}
    for f in rows:
        groups.setdefault(f.get("milestone") or "（未挂里程碑）", []).append(f)
    keys = sorted(groups, key=lambda k: (-len(groups[k]), k))
    ms_totals = {m["name"]: m for m in (payload.get("milestones") or [])}
    out = []
    for name in keys:
        pool = groups[name]
        m = ms_totals.get(name) or {}
        total = int(m.get("total") or 0) or len(pool)
        done = int(m.get("done") or 0)
        pct = int(round(100 * done / total)) if total else 0
        out.append(f'<tr class="grp"><td colspan="4"><b>{_esc(name)}</b>{len(pool)} 张在表'
                   f'<span class="gbar"><i style="width:{pct}%"></i></span>'
                   f'全量 {done}/{total}</td></tr>')
        pool = sorted(pool, key=lambda f: (order.get(f.get("stage") or "", 999),
                                           -(f.get("stale_days") or 0)))
        for f in pool:
            url = f.get("url") or ""
            key = _esc(f.get("uid") or f.get("ticket") or "-")
            tk = _esc(f.get("ticket") or "-")
            if dup.get(f.get("ticket") or "", 0) > 1:
                rp = short_repo(repo_of_url(url))
                if rp:
                    tk += f'<span class="no">{_esc(rp)}</span>'
            tk_cell = (f'<a class="no" href="{_esc(url)}" target="_blank" '
                       f'rel="noreferrer" onclick="event.stopPropagation()">{tk}</a>'
                       if url else f'<span class="no">{tk}</span>')
            why = _esc(_plain(f.get("why"))[:150])
            nxt = _plain(f.get("next_label")) or ""
            owner = f.get("owner") or ""
            own = (f'<span class="own">{_esc(owner)}</span>' if owner
                   else '<span class="own dash">未派</span>')
            if f.get("owner_from") == "infer":
                own += ('<span class="infer" title="推断：任务表里没这张票的任务行，'
                        '按协议独占权推的">推</span>')
            out.append(
                '<tr class="flight" tabindex="0" data-k="' + key + '" data-stage="'
                + _esc(f.get("stage") or "") + '"' + _repo_attr(f, cfg)
                + ' data-search="' + _search_blob(f) + '">'
                + f'<td>{tk_cell}<div class="msl">{_esc(name)}</div></td>'
                + f'<td><span class="ttl">{_esc(f.get("title"))}{_badges(f)}'
                + (f'<span class="why">{why}</span>' if why else "") + '</span></td>'
                + f'<td>{_chain_cells(f)}<br>{own}</td>'
                + _age_cell(f)
                + "</tr>"
                + '<tr class="det" data-d="' + key + '"' + _repo_attr(f, cfg)
                + '><td colspan="4"><div class="kv">'
                + f'<span class="k">负责角色</span><span class="v">{_esc(owner or "—")}'
                + ('（推断）' if f.get("owner_from") == "infer" else "") + '</span>'
                + f'<span class="k">下一步</span><span class="v">{_esc(nxt or "—")}</span>'
                + f'<span class="k">阶段判据</span><span class="v">{why or "—"}</span>'
                + f'<span class="k">更新</span><span class="v">{_esc(f.get("updated_at") or "—")}</span>'
                + '<span class="k">入口</span><span class="v">'
                + (f'<a class="no" href="{_esc(url)}" target="_blank" rel="noreferrer">'
                   'GitHub 票面 ↗</a>' if url else "无票面（残留分支）")
                + "</span></div></td></tr>")
    return "".join(out)


def _flag(degraded: list[dict]) -> str:
    """降级旗：哪个源没读到、少读了什么，写在脸上而不是让人猜。"""
    if not degraded:
        return ""
    parts = []
    for d in degraded:
        parts.append(f'<b>{_esc(d.get("id"))}</b>（{_esc(d.get("status"))}）'
                     + (f' {_esc(d.get("detail"))}' if d.get("detail") else ""))
    return ('<div class="flag" role="alert">源未全绿 ⇒ 板上的数可能偏少：'
            + "；".join(parts) + "。</div>")


def _spark_map(payload: dict) -> dict:
    """近 N 轮 KPI 迷你折线的 points（history.jsonl）。少于 2 轮不给，不空喊趋势。"""
    rows = [r for r in (payload.get("trend") or []) if isinstance(r, dict)]
    if len(rows) < 2:
        return {}
    out = {}
    for key in ("open", "stale", "to_ship"):
        vals = [int(((r.get("kpi") or {}).get(key)) or 0) for r in rows]
        hi = max(vals) or 1
        step = 86 / max(1, len(vals) - 1)
        pts = " ".join("%.1f,%.1f" % (n * step, 22 - (v / hi) * 20)
                       for n, v in enumerate(vals))
        out[key] = (pts, vals[-1])
    return out


def _spark(sm: dict, key: str) -> str:
    """迷你趋势线；没有对应序列就给空串，卡片只显示当前值。"""
    if not key or key not in sm:
        return ""
    return (f'<svg width="64" height="18" viewBox="0 0 86 24" aria-hidden="true">'
            f'<polyline fill="none" stroke="currentColor" stroke-width="1.4" '
            f'points="{sm[key][0]}"/></svg>')


def _trend(payload: dict) -> str:
    """趋势已并入 _bento 的 KPI 卡（值与趋势合一），这里不再单独立块。

    原来底部这块与顶部 KPI 卡同名重复（未收尾／停滞／待发货各出现两次）。
    保留本函数是为了调用方不用改。
    """
    return ""


def _sidebar(cfg: dict, payload: dict, kpi: dict) -> str:
    """侧栏＝纯导航。读数、源灯、搜索框一律不进这里（用户令）。"""
    face = payload.get("all_open") or []
    u = payload.get("urgent") or {}
    coding = payload.get("coding") or {}
    coding_runs_n = (coding.get("counts") or {}).get("runs") or len(coding.get("runs") or [])
    secs = ([("s-coding", "⏱", "执行内核", coding_runs_n)] if coding_runs_n else []) + [
        ("s-urgent", "▲", "紧急任务",
         len({(r.get("ticket") or "") for r in (u.get("rows") or [])}
             | {(x.get("ticket") or "") for x in (u.get("tickets") or [])})),
        ("s-shift", "▤", "任务表", len(payload.get("schedules") or [])),
        ("s-board", "✈", "任务看板", len(face)),
        ("s-mile", "◎", "里程碑", len(payload.get("milestones") or [])),
        ("s-hand", "▥", "交接日报", len(payload.get("handoffs") or []))]
    nav = "".join(f'<a href="#{key}" data-sec="{key}"><span class="ic" aria-hidden="true">'
                  f'{ic}</span>{_esc(lab)}<span class="c">{n}</span></a>'
                  for key, ic, lab, n in secs)
    stages = [("all", "○", "全部", len(face)),
              ("flying", "◉", "施工中", kpi["in_flight"]),
              ("stale", "▲", "停滞", kpi["stale"]),
              ("to_ship", "▶", "待发货", kpi["to_ship"]),
              ("hold", "■", "卡点", kpi["hold"]),
              ("ready", "◇", "可领", kpi["ready"]),
              ("queued", "·", "排队", kpi["queued"]),
              ("unresolved", "×", "残留分支", kpi["unresolved"])]
    stg = "".join(f'<a href="#s-board" data-stage="{key}"><span class="ic" aria-hidden="true">'
                  f'{ic}</span>{_esc(lab)}<span class="c">{n}</span></a>'
                  for key, ic, lab, n in stages if n or key == "all")
    # 按仓库筛：只有多仓板才出（单仓板多一行筛子＝噪音）
    rc = _repo_counts(payload, cfg)
    rep = ""
    if len(rc) > 1:
        items = [("all", "○", "全部仓库", len(face))]
        items += [(k, "◇", short_repo(k), rc[k])
                  for k in sorted(rc, key=lambda x: (-rc[x], x))]
        rep = ('<div><div class="grp-t">按仓库筛</div><nav class="nav" id="repos">'
               + "".join(
                   f'<a href="#s-board" data-repo="{_esc(k)}">'
                   f'<span class="ic" aria-hidden="true">{ic}</span>'
                   f'{_esc(lab)}<span class="c">{n}</span></a>'
                   for k, ic, lab, n in items)
               + '</nav></div>')
    return (
        '<aside class="side"><div class="brand"><span class="mark" aria-hidden="true">FC'
        '</span><b>' + _esc(payload["title"]) + "</b></div>"
        f'<div><div class="grp-t">段</div><nav class="nav" id="nav">{nav}</nav></div>'
        f'<div><div class="grp-t">按阶段筛</div><nav class="nav" id="stages">{stg}</nav></div>'
        + rep
        + (
        '<details class="foot"><summary>口径与数据源</summary><p>'
        '施工中＝任务表施工中段 或 分支近期有提交；有指派人／只有残留分支<b>不算施工中</b>。<br>'
        '停滞＝施工中证据超过阈值没动（阈值按阶段分档，写在板配置里）。<br>'
        '负责角色带「推」＝按协议推断，不是有人认领。<br>'
        '库 board.db · 人面未收尾全量不截断。<br>'
        '未收尾＝有票面（能在 GitHub 对上）＋无票面（残留分支、无票热修）'
        '⇒ 它会比 GitHub 的 open 数大，差额是本地施工中的残留，不是漏抓。'
        '</p></details></aside>'))


def _bento(payload: dict, kpi: dict, cfg: dict) -> str:
    """上层信息用小卡片（B-01 只准 1×1／2×1，一卡一任务，内容卡 ≤R3 20）。

    值与趋势合一：迷你折线并入对应卡片，不再单独摆一块——
    否则「未收尾／停滞／待发货」会在页面上各出现两次。
    """
    sm = _spark_map(payload)
    out = ['<div class="card b1"><p class="lab"><i aria-hidden="true"></i>未收尾</p>'
           f'<div class="num" title="近 24 轮未收尾趋势">{kpi["open"]}{_spark(sm, "open")}</div>'
           f'<div class="sub">有票面 {kpi["open_with_face"]} · '
           f'无票面 {kpi["open_no_face"]}</div></div>']
    for key, lab, sub, cls, sk in (
            ("to_ship", "待发货", "康娜合并推送", "is-hot", "to_ship"),
            ("stale", "停滞", "超阈值没动", "is-warn", "stale"),
            ("hold", "卡点", "等解", "is-warn", ""),
            ("flying", "施工中", "有活证据", "", "")):
        n = kpi["in_flight"] if key == "flying" else kpi[key]
        tip = f' title="近 24 轮{lab}趋势"' if sk else ""
        out.append(f'<div class="card b1 {cls}" data-stage="{key}" role="button" tabindex="0">'
                   f'<p class="lab"><i aria-hidden="true"></i>{_esc(lab)}</p>'
                   f'<div class="num"{tip}>{n}{_spark(sm, sk)}</div>'
                   f'<div class="sub">{_esc(sub)}</div></div>')
    sched = payload.get("schedules") or []
    day = max((s.get("table_date") or "") for s in sched) if sched else ""
    out.append('<div class="card b1"><p class="lab"><i aria-hidden="true"></i>今日任务表</p>'
               f'<div class="num">{len(sched)}'
               '<span style="font-size:14px;font-weight:500;color:var(--text-muted)"> '
               '行 · 任务表只由康娜写</span></div>'
               f'<div class="sub">{_esc(day or "今天还没有任务表")}</div></div>')
    out.append('<div class="card b2 dir"><p class="lab"><i aria-hidden="true"></i>下一轮方向</p>'
               f"<p>{_esc(payload['direction'] or '暂无方向句')}</p></div>")
    return f'<div class="bento">{"".join(out)}</div>'


def _lane_order(cfg: dict) -> list:
    """槽位顺序＝板配置 sources[].lanes 的书写顺序。

    以前按字母排，deputy 天然排在 main 前面 ⇒ 主槽位被挤到右边，
    与协议里"主槽位优先"读反了。顺序是配置，不是排序键。
    """
    out = []
    for sc in cfg.get("sources") or []:
        for lane in (sc.get("lanes") or []):
            if lane not in out:
                out.append(lane)
    return out


def _ordered_lanes(lanes: set, order: list) -> list:
    known = [l for l in order if l in lanes]
    return known + sorted(l for l in lanes if l not in known)


def _shift_section(payload: dict, cfg: dict) -> str:
    role_labels = cfg.get("role_labels") or {}
    sched = payload.get("schedules") or []
    repo = cfg.get("repo") or ""       # 空仓库 slug 时宁可不给链接，也不拼 github.com//issues/N 死链
    blocks = []
    for lane in _ordered_lanes({s.get("lane") for s in sched} or {"main"}, _lane_order(cfg)):
        rows = [s for s in sched if s.get("lane") == lane]
        # 每个槽位写自己的日期（各槽位推进节奏不同），别拿全场最大日期冒充
        day = max((s.get("table_date") or "") for s in rows) if rows else ""
        items = "".join(
            (f'<li><a href="https://github.com/{_esc(repo)}/issues/'
             f'{_esc((r.get("ticket") or "").lstrip("#"))}"'
             f' target="_blank" rel="noreferrer">{_esc(r.get("ticket") or "（无票号）")}</a>'
             if repo else
             f'<li><span class="no">{_esc(r.get("ticket") or "（无票号）")}</span>')
            + _esc(r.get("summary") or "")
            + (f'<em>{_esc(_plain(r.get("note"))[:120])}</em>' if r.get("note") else "")
            + "</li>" for r in rows[:14])
        blocks.append(f'<div class="shift"><div class="hd"><b>{_esc(role_labels.get(lane) or lane)}'
                      f'</b><span>{len(rows)} 行 · {_esc(day or "—")}</span></div>'
                      f"<ol>{items or '<li>今天没有任务行</li>'}</ol></div>")
    return ('<details class="sect" id="s-shift" open><summary><h2>任务表</h2>'
            '<span class="hint">置顶 · 先看今天谁干什么 · 任务表只由康娜写</span>'
            '<span class="arw" aria-hidden="true">收起</span></summary>'
            f'<div class="sect-body"><div class="shifts">{"".join(blocks)}</div></div></details>')


def _coding_age(age_min) -> str:
    if age_min is None:
        return "—"
    m = int(age_min)
    if m < 1:
        return "刚刚"
    if m < 60:
        return f"{m} 分钟前"
    h = m // 60
    return f"{h} 小时前" if h < 24 else f"{h // 24} 天前"


def _coding_section(payload: dict, cfg: dict) -> str:
    """执行内核面：先「需要人」，再 fleet 用量，最后 run 卡片。

    没有 run 时整段不出现——健康状态不占空间（借 dsh Panel 的「quiet by default」）。
    """
    coding = payload.get("coding") or {}
    runs = coding.get("runs") or []
    if not runs:
        return ""
    needs = coding.get("needs_person") or []
    counts = coding.get("counts") or {}
    fleets = coding.get("fleets") or []

    need_html = ""
    if needs:
        items = []
        kind_label = {"blocked": "挡住", "gate": "等门", "session": "会话", "ship": "发货"}
        for n in needs:
            items.append(
                '<li><span class="tag hi">' + _esc(kind_label.get(n.get("kind"), n.get("kind")))
                + '</span> <b>' + _esc(n.get("run_id")) + '</b> '
                + _esc((n.get("issue") or "")[:60])
                + '<em>' + _esc(n.get("why") or "") + ' · '
                + _esc(_coding_age(n.get("age_min"))) + '</em></li>')
        total_needs = counts.get("needs_person")
        head = str(len(needs)) if not total_needs or int(total_needs) == len(needs) \
            else f"{len(needs)}/{total_needs}"
        need_html = ('<div class="coding-needs"><div class="hd"><b>需要人</b><span>'
                     + head + ' 件</span></div><ol>' + "".join(items)
                     + '</ol></div>')

    fleet_html = ""
    if fleets:
        bits = []
        for f in fleets:
            ships = f"{f.get('ships', 0)}"
            if f.get("ship_limit"):
                ships += f"/{f['ship_limit']}"
            crew = f"{f.get('crew', 0)}"
            if f.get("crew_limit"):
                crew += f"/{f['crew_limit']}"
            bits.append(f'<span class="tag">{_esc(f.get("fleet_id") or "default")} · '
                        f'run {_esc(ships)} · 队员 {_esc(crew)}</span>')
        fleet_html = '<div class="coding-fleets">' + "".join(bits) + '</div>'

    phase_label = {"queued": "排队", "planning": "规划", "design": "设计",
                   "delegating": "施工", "reviewing": "审查", "closing": "待发货",
                   "blocked": "挡住", "done": "完成", "cancelled": "取消", "failed": "失败"}
    cards = []
    for r in runs:
        tasks = r.get("tasks") or {}
        total = _safe_int(tasks.get("total"))
        done = _safe_int(tasks.get("done"))
        running = _safe_int(tasks.get("running"))
        blocked = _safe_int(tasks.get("blocked"))
        pct = int(round(100 * done / total)) if total else 0
        kind, why = _coding_needs(r)
        cls = "coding-card needs" if kind else "coding-card"
        gates = r.get("gates") or {}
        pending = []
        if _coding_gate_waiting(r):
            gate = {"planning": "G0", "design": "G1", "closing": "G2"}.get(r.get("phase"))
            if gate:
                pending = [gate]
        gate_bit = (" · 等 " + "/".join(pending)) if pending else ""
        fleet = r.get("fleet_id") or ""
        prio = r.get("priority") or "normal"
        prio_bit = '<span class="tag hi">加急</span>' if prio == "urgent" else ""
        issue = (r.get("issue") or r.get("run_id") or "")[:70]
        nxt = (r.get("next_action") or "")[:90]
        cards.append(
            f'<div class="{cls}"><div class="chd"><span class="tag" data-s="'
            f'{_esc(r.get("stage") or "")}">{_esc(phase_label.get(r.get("phase"), r.get("phase")))}</span>'
            f'<b>{_esc(issue)}</b>{prio_bit}<span class="rid">{_esc(r.get("run_id"))}</span></div>'
            f'<div class="cmeta">任务 {done}/{total} · 在跑 {running} · 挡住 {blocked}'
            f'{gate_bit}{(" · " + _esc(fleet)) if fleet else ""}</div>'
            f'<div class="cbar"><i style="width:{pct}%"></i></div>'
            + (f'<div class="cmeta">{_esc(why or nxt)}</div>' if (why or nxt) else "")
            + f'<div class="cmeta">{_esc(_coding_age(r.get("age_min")))}</div></div>')

    hint = (f'{counts.get("runs", len(runs))} 个 run · 需要人 {counts.get("needs_person", len(needs))}'
            f' · 等门 {counts.get("gate_pending", 0)} · 加急 {counts.get("urgent", 0)}')
    trend_html = _coding_trend_spark(coding.get("trend") or [])
    return ('<details class="sect" id="s-coding" open><summary><h2>执行内核</h2>'
            '<span class="hint">' + _esc(hint) + '</span>'
            '<span class="arw" aria-hidden="true">收起</span></summary>'
            '<div class="sect-body">' + need_html + fleet_html + trend_html
            + '<div class="coding-grid">' + "".join(cards) + '</div></div></details>')


def _coding_trend_spark(trend: list[dict]) -> str:
    """执行内核概览迷你趋势：需要人 / 施工中 run 数，纯文本火花（与 KPI 火花同思路，零 JS）。"""
    if len(trend) < 2:
        return ""
    blocks = "▮".join("1" if (t.get("needs_person") or 0) else "0"
                      for t in trend[-12:])
    flying = "▮".join("1" if (t.get("runs") or 0) else "0" for t in trend[-12:])
    return ('<div class="coding-trend"><span class="ct-l">需要人 近'
            + str(min(len(trend), 12)) + '轮</span>'
            + '<span class="ct-b" title="每格一轮；亮＝有需要人的 run">' + blocks + '</span>'
            + '<span class="ct-l">有run</span>'
            + '<span class="ct-b" title="每格一轮；亮＝板上有执行内核 run">' + flying + '</span></div>')


def _urgent_section(payload: dict, cfg: dict) -> str:
    """紧急任务＝加急委托这条腿。加急优先可见，所以排在任务表之前。"""
    role_labels = cfg.get("role_labels") or {}
    u = payload.get("urgent") or {}
    rows = u.get("rows") or []
    tickets = u.get("tickets") or []
    label = u.get("label") or "ace-queue"
    repo = cfg.get("repo") or ""
    total = len({(r.get("ticket") or "") for r in rows} | {(t.get("ticket") or "") for t in tickets})
    max_urgent = int(((cfg.get("view") or {}).get("urgent") or {}).get("max") or 1)
    over = total - max_urgent if total > max_urgent else 0
    ace_name = role_labels.get("ace") or "加急委托"   # 叫法跟配置与术语表走，不在代码里另立一名
    head = (f'<span class="hint">{_esc(ace_name)} · 用户直连加急通道 · 协议同刻只许 {max_urgent} 张</span>')
    if over:
        head = (f'<span class="hint is-over">超编：同刻 {total} 张（协议只许 {max_urgent} 张）</span>')
    if not total:
        body = ('<p class="empty">当前没有加急任务。<br>亮起方式（任一即可）：'
                f'① 给票打 <code>{_esc(label)}</code> 标签；'
                '② 或落加急委托任务表 <code>&lt;任务表目录&gt;/&lt;日期&gt;-ace.md</code>'
                '（该表只由加急委托写）。</p>')
    else:
        items = []
        seen = set()
        for r in rows:
            key = r.get("ticket") or r.get("summary")
            if key in seen:
                continue
            seen.add(key)
            tk = r.get("ticket") or "（无票号）"
            # 只有真票号才配 GitHub 链接；无票热修（H-…）拼出去就是死链
            if repo and re.fullmatch(r"#\d+", tk):
                cell = ('<a class="no" href="https://github.com/'
                        + _esc(repo) + "/issues/" + tk[1:]
                        + '" target="_blank" rel="noreferrer">' + _esc(tk) + "</a>")
            else:
                cell = '<span class="no">' + _esc(tk) + "</span>"
            items.append("<li>" + cell + _esc(r.get("summary") or "")
                + ('<em>' + _esc(_plain(r.get("note"))[:120]) + '</em>' if r.get("note") else "")
                + "</li>")
        for tk in tickets:
            if tk.get("ticket") in seen:
                continue
            seen.add(tk.get("ticket"))
            items.append('<li><a class="no" href="' + _esc(tk.get("url") or "#")
                         + '" target="_blank" rel="noreferrer">' + _esc(tk.get("ticket"))
                         + '</a>' + _esc(tk.get("title") or "")
                         + '<em>' + _esc(tk.get("stage_label") or "")
                         + (' · ' + _esc(tk.get("owner")) if tk.get("owner") else "")
                         + '</em></li>')
        body = ('<div class="urgent-box"><div class="hd"><b>'
                + _esc(role_labels.get("ace") or "加急委托") + '</b><span>'
                + str(total) + ' 张 · 加急</span></div><ol>' + "".join(items) + "</ol></div>")
    return ('<details class="sect urgent" id="s-urgent" open><summary><h2>紧急任务</h2>'
            + head + '<span class="arw" aria-hidden="true">收起</span></summary>'
            '<div class="sect-body">' + body + "</div></details>")


def _milestone_grid(milestones: list[dict]) -> str:
    rows = []
    for m in milestones:
        total = int(m.get("total") or 0)
        done = int(m.get("done") or 0)
        if total < 3:
            continue
        pct = int(round(100 * done / total)) if total else 0
        rows.append(f'<div class="mile"><div class="r"><b>{_esc(m.get("name"))}</b>'
                    f"<span>{done}/{total} · {pct}%</span></div>"
                    f'<div class="bar"><i style="width:{pct}%"></i></div></div>')
    body = "".join(rows) or '<p class="empty">无可算里程碑</p>'
    return f'<div class="miles">{body}</div>'


def _handoff_section(handoffs: list[dict], link_prefix: str = "") -> str:
    """交接日报：只列索引，正文在文件里（相对链接，file:// 下可直接跳）。"""
    if not handoffs:
        return '<p class="empty">没有读到交接日报</p>'
    items = []
    for h in handoffs:
        tp = h.get("rel_path") or ""
        title = _plain((h.get("title") or "").strip("` "))[:60] or os.path.basename(tp)
        href = _esc(link_prefix + tp) if tp else ""
        ti = (f'<a href="{href}" title="{_esc(tp)}"><span class="dt">{_esc(h.get("doc_date"))}</span>'
              f'<span class="ti">{_esc(h.get("slot"))} · {_esc(title)}</span></a>') if href else \
            f'<span class="ti">{_esc(title)}</span>'
        items.append(ti)
    return f'<div class="hands">{"".join(items)}</div>'


def _kanban(payload: dict, cfg: dict) -> str:
    """看板主区（KWP 形态）：列＝阶段，卡＝票。只读，不可拖拽。

    列顺序＝配置阶段链；链外阶段（停滞/卡点/可领/已派/残留）只有真有票才成列，
    免得每天多出五根空栏杆。
    """
    rows = payload.get("all_open") or []
    order = _chain_order(cfg)
    labels = {}
    for s in list(cfg.get("stages") or []) + list(cfg.get("off_chain_stages") or []):
        labels[s.get("key") or ""] = s.get("label") or s.get("key")
    groups: dict[str, list] = {}
    for f in rows:
        groups.setdefault(f.get("stage") or "undefined", []).append(f)
    cols = [s.get("key") for s in (cfg.get("stages") or [])]
    for s in (cfg.get("off_chain_stages") or []):
        k = s.get("key")
        if k and k != "closed" and groups.get(k):
            cols.append(k)
    out = []
    for key in cols:
        pool = sorted(groups.get(key) or [],
                      key=lambda f: (order.get(f.get("stage") or "", 999),
                                     -(f.get("stale_days") or 0)))
        cards = []
        for f in pool:
            url = f.get("url") or ""
            tk = f.get("ticket") or "-"
            tk_cell = (f'<a class="no" href="{_esc(url)}" target="_blank" rel="noreferrer">{_esc(tk)}</a>'
                       if url else f'<span class="no">{_esc(tk)}</span>')
            why = _esc(_plain(f.get("why"))[:110])
            owner = f.get("owner") or ""
            owner_bit = (f'<span class="own">{_esc(owner)}</span>' if owner else "")
            ms = _esc(f.get("milestone") or "")
            age = _age_text(f)
            cards.append('<div class="kcard" data-stage="' + _esc(key) + '"' + _repo_attr(f, cfg)
                         + ' data-search="'
                         + _search_blob(f) + '"><div class="kt">' + tk_cell
                         + _esc(f.get("title")) + _badges(f) + '</div><div class="km">'
                         + owner_bit + _tag(f)
                         + (f'<span class="msl">{ms}</span>' if ms else "")
                         + f'<span class="kage">{_esc(age)}</span></div>'
                         + (f'<div class="kw">{why}</div>' if why else "")
                         + "</div>")
        out.append('<section class="col" data-col="' + _esc(key) + '"><div class="colhead">'
                   + _esc(labels.get(key) or key)
                   + '<span class="cnt">' + str(len(pool)) + '</span></div>'
                   + '<div class="colcards">'
                   + ("".join(cards) or '<p class="board-empty">空</p>')
                   + "</div></section>")
    return '<div class="board" id="board">' + "".join(out) + "</div>"


def _age_text(f: dict) -> str:
    days = f.get("stale_days")
    if days is None:
        days = stage_mod.dwell_days(f.get("updated_at"))
    if days is None:
        return "—"
    return "今天" if days == 0 else ("昨天" if days == 1 else f"{days} 天前")


def _queue_section(payload: dict) -> str:
    """待发货队列（ship-queue 源）：康娜还没发出去的票。读不到就明说读不到。"""
    q = (payload.get("runtime") or {}).get("queue") or {}
    rows = q.get("rows") or []
    if not rows:
        detail = "尚无队列（康娜跑过 ship-queue sync 后才有）" if q else "未接 ship-queue 源"
        return ('<details class="sect" id="s-queue"><summary><h2>待发货队列</h2>'
                f'<span class="hint">{_esc(detail)}</span>'
                '<span class="arw" aria-hidden="true">展开</span></summary></details>')
    items = []
    for r in rows:
        held = f'<span class="held">{_esc(r["held"])}</span>' if r.get("held") else ""
        items.append('<div class="qrow"><span class="tk">#' + _esc(r.get("ticket"))
                     + '</span><span class="ac">ac ' + _esc(r.get("ac") or "?")
                     + '</span><span class="sha">' + _esc((r.get("sha") or "")[:7])
                     + '</span><span class="br">' + _esc(r.get("branch") or "")
                     + '</span>' + held + "</div>")
    return ('<details class="sect" id="s-queue" open><summary><h2>待发货队列</h2>'
            f'<span class="hint">{len(rows)} 张 · 由康娜写，新判词下一轮进队</span>'
            '<span class="arw" aria-hidden="true">收起</span></summary>'
            f'<div class="sect-body">{"".join(items)}</div></details>')


def _statusbar(sources: dict, runtime: dict | None = None) -> str:
    lamps = []
    for sid, v in (sources or {}).items():
        status = (v or {}).get("status") or ""
        cls = "ok" if status == "ok" else ("bad" if status == "fail" else "")
        lamps.append(f'<span class="lamp {cls}" title="{_esc(sid)} {_esc(status)}">'
                     f'<i aria-hidden="true"></i>{_esc(sid)} {_esc((v or {}).get("detail") or "")}'
                     f"</span>")
    tower = (runtime or {}).get("tower") or {}
    tower_lamp = ""
    if tower:
        state = tower.get("state") or ""
        cls = "ok" if state == "running" else ""
        age = tower.get("age_min")
        txt = (f"{tower.get('holder')} 心跳 {age:.0f} 分钟前" if age is not None
               else "康娜空闲")
        if state == "stale":
            txt = f"{tower.get('holder')} 令牌可能已死（心跳 {age:.0f} 分钟前）" \
                if age is not None else "康娜令牌状态未知"
        tower_lamp = (f'<span class="lamp {cls}" title="康娜令牌"><i aria-hidden="true"></i>'
                      f'康娜 {_esc(txt)}</span>')
    return ('<div class="statusbar"><span class="lamps">' + "".join(lamps) + '</span>'
            + tower_lamp +
            '<span class="sp"></span><span>board · 只读各源，不写票面与任务表</span></div>')


# 源文件：boarddata/assets/render.js（加载见上方 _asset）
JS = _asset("render.js")


def render_html(payload: dict, cfg: dict) -> str:
    kpi = payload["kpi"]
    view = cfg.get("view") or {}
    lb = _labels(cfg)
    gen = (payload.get("generated_at") or "").replace("T", " ")[:16]
    run = payload.get("run_id") or ""
    out_root = ((cfg.get("output") or {}).get("root") or ".").strip("/")
    depth = (len([p for p in out_root.split("/") if p]) if out_root else 0) + 1
    face = payload.get("all_open") or payload["flights"]
    try:
        ts_ms = int(datetime.fromisoformat(payload["generated_at"]).timestamp() * 1000)
    except (ValueError, KeyError):
        ts_ms = 0

    return f"""<!doctype html>
<html lang="zh-CN" data-ui-theme="soft"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{_esc(payload['title'])}</title>
<style>{CSS}</style></head><body>
<a class="skip" href="#s-board">跳到任务看板</a>
<div class="shell">
{_sidebar(cfg, payload, kpi)}
<main class="main"><div class="inner">
  <p class="pstamp">打印件 · 快照 <b>{_esc(gen)}</b> · run {_esc(run)} ·
    未收尾 {kpi['open']} 张（屏上可交互，纸上是死数）</p>
  <header class="page-head">
    <span class="eyebrow">{_esc((view.get("eyebrow") or "RUN"))} · {_esc(payload.get("subtitle") or "")}</span>
    <h1>{_esc(payload['title'])}</h1>
    <span class="read" id="stamp">快照 <b>{_esc(gen)}</b> ·
      <span id="age" data-ts="{ts_ms}">刚刚</span></span>
    <span class="read"><b>{kpi['open']}</b> 张未收尾
      （有票面 {kpi['open_with_face']} · 无票面 {kpi['open_no_face']}）·
      <b>{kpi['closed']}</b> 张已收尾</span>
  </header>
  <div class="tools">
    <button class="tbtn" id="qbtn" title="搜索（Ctrl+K）">搜索<span class="k">Ctrl K</span></button>
    <div class="viewtoggle" id="viewtoggle">
      <button id="boardBtn" class="active" type="button">看板</button>
      <button id="listBtn" type="button">列表</button>
    </div>
    <button class="tbtn" id="expand" title="展开或收起全部行细节">展开细节</button>
    <button class="tbtn" id="theme" title="切换亮暗">◐ 外观</button>
    <span class="sp"></span>
    <button class="tbtn is-primary" id="refresh"
      title="重读磁盘上最新的板；要立刻重建请双击板目录的 refresh.vbs">刷新</button>
  </div>
  {_flag(payload.get("degraded") or [])}
  {_bento(payload, kpi, cfg)}
  {_coding_section(payload, cfg)}
  {_urgent_section(payload, cfg)}
  {_shift_section(payload, cfg)}
  {_queue_section(payload)}
  <details class="sect" id="s-board" open>
    <summary><h2>{_esc(lb['flights'])}</h2><span class="hint" id="crumb" aria-live="polite">{len(face)} 张未收尾 · 看板按阶段分列</span>
      <span class="arw" aria-hidden="true">收起</span></summary>
    <div class="sect-body">
      <div id="boardView">{_kanban(payload, cfg)}</div>
      <div id="listView" hidden>
      <table><thead><tr>
        <th class="fixed" scope="col" style="width:132px">{_esc(lb['ticket'])} / 里程碑</th>
        <th class="fixed" scope="col">{_esc(lb['content'])} · 徽章 · 判据</th>
        <th class="fixed" scope="col" style="width:152px">{_esc(lb['stage'])} / {_esc(lb['owner'])}</th>
        <th class="fixed" scope="col" style="width:76px">距今</th>
      </tr></thead><tbody id="tbody">
        {_flight_rows(payload, cfg)}
      </tbody></table>
      </div>
      <p class="empty" id="empty" hidden>没有符合筛选条件的票</p>
    </div>
  </details>
  <details class="sect" id="s-mile" open>
    <summary><h2>里程碑进度</h2><span class="hint">已收尾 ÷ 全部（全量分母）</span>
      <span class="arw" aria-hidden="true">收起</span></summary>
    <div class="sect-body">{_milestone_grid(payload.get("milestones") or [])}</div>
  </details>
  <details class="sect" id="s-hand">
    <summary><h2>交接日报</h2><span class="hint">索引 · 点开看全文</span>
      <span class="arw" aria-hidden="true">展开</span></summary>
    <div class="sect-body">{_handoff_section(payload.get("handoffs") or [], "../" * depth)}</div>
  </details>
  {_trend(payload)}
</div></main>
</div>
{_statusbar(payload.get("sources") or {}, payload.get("runtime") or {})}
<div class="ov" id="ov"><div class="pal" role="dialog" aria-modal="true" aria-label="搜索票">
  <input id="q" type="search" autocomplete="off" placeholder="搜票号 / 标题 / 里程碑 / 负责角色 / 判据" aria-label="搜票">
  <p class="tip"><span>Esc 关闭 · 再按一次清筛选</span>
    <span style="margin-left:auto">筛选态写进网址</span></p>
</div></div>
<script>{JS}</script>
</body></html>"""



# ── 落盘 ───────────────────────────────────────────────────────────

def build_output_files(payload: dict, cfg: dict) -> dict[str, bytes]:
    """在内存里生成同一轮的两个产物；发布与失败补偿归 db。"""
    max_bytes = int((cfg.get("summary") or {}).get("max_bytes") or 25600)

    # 人面先出（拿全量 all_open）；AI 面再按字节预算裁剪。
    # 以前是一起裁，结果人的屏幕被 AI 的上下文预算管着——正本只画 12 行、
    # 页脚小字写"余量见 board.json"，而 board.json 里也只有那 12 行。
    html_text = _wrap_kai_shell(render_html(payload, cfg)).encode("utf-8")
    ai_payload = {k: v for k, v in payload.items() if k not in HUMAN_ONLY_KEYS}
    ai_payload["counts"] = dict(payload.get("counts") or {})
    ai_payload["schedules"] = [dict(s) for s in (payload.get("schedules") or [])]
    # 任务表备注一条能到 2 千字，实测占 board.json 的 65% 预算，把任务卡挤到只剩两条。
    # 全文留在人面展开行里，AI 面只留首句。
    note_cap = int((cfg.get("summary") or {}).get("ai_note_chars") or 160)
    label_cap = int((cfg.get("summary") or {}).get("ai_label_max") or 6)
    for f in ai_payload.get("flights") or []:
        lb = f.get("labels")
        if isinstance(lb, list) and len(lb) > label_cap:
            f["labels"] = lb[:label_cap] + [f"…共 {len(lb)} 枚"]
    for s in ai_payload["schedules"]:
        note = s.get("note") or ""
        if len(note) > note_cap:
            s["note"] = note[:note_cap].rstrip() + "…"
    # 同一把尺要盖住 AI 面的每一处正文：原来只截了任务卡判据与任务表备注，
    # 加急行的备注、卡点行的判据都留着全文（一条能到 2 千字）——
    # 2026-10-29 实测：这些正文把 25.6 KB 预算吃光，AI 面最后只剩 0 张任务卡。
    ai_payload["urgent"] = _ai_face_urgent(payload.get("urgent") or {},
                                         note_cap=note_cap,
                                         why_cap=int((cfg.get("summary") or {}).get("ai_why_chars") or 160))
    ai_payload["blocked"] = [_cap_text(b, "why", int((cfg.get("summary") or {}).get("ai_why_chars") or 160))
                             for b in (payload.get("blocked") or [])]
    # 执行内核面：人面可以全量，AI 面只留摘要（run 卡片 + 需要人），
    # 否则一个大 run 的 issue 正文就能把 board.json 预算吃光。
    coding = ai_payload.get("coding") or {}
    if coding.get("runs"):
        ai_runs = int((cfg.get("summary") or {}).get("ai_coding_runs") or 8)
        ai_needs = int((cfg.get("summary") or {}).get("ai_coding_needs") or 5)
        if len(coding["runs"]) > ai_runs:
            coding["runs"] = coding["runs"][:ai_runs]
            coding.setdefault("counts", {})["truncated"] = True
        if len(coding.get("needs_person") or []) > ai_needs:
            coding["needs_person"] = coding["needs_person"][:ai_needs]
        cap = int((cfg.get("summary") or {}).get("ai_why_chars") or 160)
        for r in coding.get("runs") or []:
            for k in ("issue", "next_action"):
                if len(r.get(k) or "") > cap:
                    r[k] = r[k][:cap].rstrip() + "…"
        for n in coding.get("needs_person") or []:
            for k in ("issue", "why"):
                if len(n.get(k) or "") > cap:
                    n[k] = n[k][:cap].rstrip() + "…"
    # 趋势是给人画折线用的：全量正本在 history.jsonl，AI 面只留最近几轮。
    # 24 轮要 13 KB——占掉一半预算，任务卡全被挤没。
    trend_keep = int((cfg.get("summary") or {}).get("ai_trend_rounds") or 8)
    if isinstance(ai_payload.get("trend"), list) and len(ai_payload["trend"]) > trend_keep:
        ai_payload["trend"] = ai_payload["trend"][-trend_keep:]
    ai_payload, trimmed = trim_to_bytes(ai_payload, max_bytes, indent=1)
    if trimmed:
        ai_payload["counts"]["flights_truncated"] = True
    payload["counts"] = ai_payload["counts"]

    bj = dumps(ai_payload, 1)

    return {"board.json": bj, "index.html": html_text}


def write_outputs(board_dir: str, payload: dict, cfg: dict) -> dict:
    """兼容入口：只发布两个产物；refresh 走 db 的三件套事务发布。"""
    return db.publish_files(board_dir, build_output_files(payload, cfg))


# ---------------------------------------------------------------------------
# kai-mode 统一外壳（生成期注入，勿手改；见 scripts/build_manual.py / build_ui.py）
# ---------------------------------------------------------------------------
def _wrap_kai_shell(html_text: str) -> str:
    """把人读面包进统一外壳（顶栏 + 侧栏 + 翻页 + 主题）。

    失败一律原样返回：看板可用性优先于样式一致性。
    """
    try:
        import importlib.util
        import re as _re
        import sys as _sys

        here = os.path.dirname(os.path.abspath(__file__))
        repo_root = os.path.normpath(os.path.join(here, "..", "..", "..", ".."))
        ui_py = os.path.join(repo_root, "scripts", "build_ui.py")
        if not os.path.exists(ui_py):
            return html_text
        mod = _sys.modules.get("kai_build_ui")
        if mod is None:
            spec = importlib.util.spec_from_file_location("kai_build_ui", ui_py)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _sys.modules["kai_build_ui"] = mod

        body_m = _re.search(r"<body[^>]*>(.*?)</body>", html_text, _re.S | _re.I)
        if not body_m:
            return html_text
        head_m = _re.search(r"<head[^>]*>(.*?)</head>", html_text, _re.S | _re.I)
        head_html = head_m.group(1) if head_m else ""
        inner = body_m.group(1)

        scripts = _re.findall(r"<script\b[^>]*>.*?</script>", inner, _re.S | _re.I)
        inner = _re.sub(r"<script\b[^>]*>.*?</script>", "", inner, flags=_re.S | _re.I).strip()
        styles = _re.findall(r"<style[^>]*>.*?</style>", head_html, _re.S | _re.I)
        # 看板产物自包含：只搬 <style>，其余头部（title/meta/图标）由外壳提供
        head_extra = '<meta name="kai-base" content="../../">\n' + "\n".join(styles)
        return mod.document("kai-mode · 任务看板", "board", inner,
                            head_extra=head_extra, tail="\n".join(scripts))
    except Exception:
        return html_text
