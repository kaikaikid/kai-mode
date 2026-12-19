# -*- coding: utf-8 -*-
"""唯一直接接触 SQLite 的模块。

其他模块（采集 / 判据 / 渲染）一律通过本模块的接口读写，不自己拼 SQL、
不自己开连接。换存储后端时只改这里。

约定：
- 一板一库：`<板库根>/<板名>/board.db`
- 每次采集一个 `run_id`（ISO 时间戳），同一个 run 内的行共享它
- `v_flight` 视图只认「最新 run 出现过的任务卡」，避免残留旧票
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import uuid
from datetime import datetime, timezone

SCHEMA_VERSION = "1"
DB_FILENAME = "board.db"

# 口径刀（2026-10-26）新增列：SQLite 的 ALTER 不认 IF NOT EXISTS，
# 所以补列走 Python 侧幂等确保（PRAGMA 查一下再决定加不加），不写进 .sql。
ENSURE_COLUMNS = {
    "flight": (
        ("owner_from", "TEXT"),     # lane | assignee | infer | ""（负责角色是事实还是推断）
        ("prev_stage", "TEXT"),     # 被降级成「停滞」前原本在哪一阶段
        ("stale_days", "INTEGER"),  # 距上次更新几天（渲染期也会现算，这里留痕）
    ),
}


def _ensure_columns(conn) -> list[str]:
    """给已存在的表补新列（幂等）。返回实际补上的列名。"""
    added = []
    for table, cols in ENSURE_COLUMNS.items():
        have = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        if not have:                       # 表还没建（首次 migrate 前）→ 交给 .sql
            continue
        for name, typ in cols:
            if name not in have:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {typ}")
                added.append(f"{table}.{name}")
    conn.commit()
    return added


def now_iso() -> str:
    """本地时区的 ISO 秒级时间戳（人读友好；排序仍单调）。"""
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


def new_run_id() -> str:
    """一轮采集的 id。同级格式保证字符串排序＝时间排序。"""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def db_path(board_dir: str) -> str:
    return os.path.join(board_dir, DB_FILENAME)


def connect(path: str) -> sqlite3.Connection:
    """开库并确保目录存在。调用方负责 close。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate(conn: sqlite3.Connection, schema_dir: str) -> list[str]:
    """按文件名顺序跑 schema/*.sql（幂等）。返回本次实际读到的文件。

    补列先于建视图：`v_flight` 要 SELECT 新列，列不在就会在查询期炸。
    """
    if not os.path.isdir(schema_dir):
        raise FileNotFoundError(f"schema 目录不存在：{schema_dir}")
    _ensure_columns(conn)
    applied = []
    for fn in sorted(os.listdir(schema_dir)):
        if not fn.endswith(".sql"):
            continue
        with open(os.path.join(schema_dir, fn), encoding="utf-8") as f:
            conn.executescript(f.read())
        applied.append(fn)
    conn.commit()
    return applied


def schema_version(conn: sqlite3.Connection) -> str | None:
    try:
        row = conn.execute(
            "SELECT value FROM schema_meta WHERE key = 'schema_version'"
        ).fetchone()
        return row["value"] if row else None
    except sqlite3.OperationalError:
        return None


# ── 采集记账 ────────────────────────────────────────────────────────

def record_source(conn, run_id, source_id, type_, status, row_count=0, detail=None):
    conn.execute(
        "INSERT INTO source_run(run_id, source_id, type, status, row_count, detail, at)"
        " VALUES (?,?,?,?,?,?,?)",
        (run_id, source_id, type_, status, int(row_count), detail, now_iso()),
    )


# ── 任务卡写入 ──────────────────────────────────────────────────────

_FLIGHT_COLS = (
    "uid", "ticket", "title", "stage", "stage_label", "owner", "persona",
    "milestone", "planned", "why", "source", "url", "labels", "open",
    "updated_at", "closed_at", "seen_run",
    "owner_from", "prev_stage", "stale_days",
)


def upsert_flight(conn, rec: dict, run_id: str) -> None:
    """按 uid 覆盖写。缺的列走默认值；list 字段落成逗号分隔。"""
    row = {c: rec.get(c) for c in _FLIGHT_COLS}
    row["labels"] = ",".join(rec.get("labels") or []) or None
    row["source"] = rec.get("source") or "unknown"
    row["stage"] = rec.get("stage") or "undefined"
    row["stage_label"] = rec.get("stage_label") or row["stage"]
    if not row.get("title"):
        row["title"] = rec.get("ticket") or rec.get("uid") or "（无标题）"
    row["seen_run"] = run_id
    row["planned"] = 1 if rec.get("planned") else 0
    row["open"] = 0 if (rec.get("closed") or rec.get("open") is False) else 1
    row["updated_at"] = rec.get("updated_at") or now_iso()
    conn.execute(
        "INSERT INTO flight(uid, ticket, title, stage, stage_label, owner, persona,"
        " milestone, planned, why, source, url, labels, open, updated_at, closed_at,"
        " seen_run, owner_from, prev_stage, stale_days)"
        " VALUES (:uid,:ticket,:title,:stage,:stage_label,:owner,:persona,"
        " :milestone,:planned,:why,:source,:url,:labels,:open,:updated_at,:closed_at,"
        " :seen_run,:owner_from,:prev_stage,:stale_days)"
        " ON CONFLICT(uid) DO UPDATE SET"
        " ticket=excluded.ticket, title=excluded.title, stage=excluded.stage,"
        " stage_label=excluded.stage_label, owner=excluded.owner, persona=excluded.persona,"
        " milestone=excluded.milestone, planned=excluded.planned, why=excluded.why,"
        " source=excluded.source, url=excluded.url, labels=excluded.labels,"
        " open=excluded.open, updated_at=excluded.updated_at,"
        " closed_at=COALESCE(excluded.closed_at, flight.closed_at),"
        " seen_run=excluded.seen_run, owner_from=excluded.owner_from,"
        " prev_stage=excluded.prev_stage, stale_days=excluded.stale_days",
        row,
    )


def add_evidence(conn, uid: str, kind: str, value: str | None, run_id: str) -> None:
    conn.execute(
        "INSERT INTO evidence(uid, kind, value, at, run_id) VALUES (?,?,?,?,?)",
        (uid, kind, value, now_iso(), run_id),
    )


def replace_schedules(conn, run_id: str, rows: list[dict]) -> int:
    """一轮采集的任务表快照整体替换（幂等，不累加）。"""
    conn.execute("DELETE FROM schedule_row WHERE run_id = ?", (run_id,))
    for i, r in enumerate(rows, 1):
        conn.execute(
            "INSERT OR REPLACE INTO schedule_row"
            "(lane, table_date, line_no, ticket, summary, note, run_id)"
            " VALUES (?,?,?,?,?,?,?)",
            (r["lane"], r["table_date"], r.get("line_no", i),
             r.get("ticket"), r.get("summary"), r.get("note"), run_id),
        )
    return len(rows)


def record_board_run(conn, run_id, kpi: dict, sources: dict,
                     board_sha256: str | None = None,
                     html_sha256: str | None = None) -> None:
    import json
    conn.execute(
        "INSERT INTO board_run(run_id, at, kpi_json, sources_json, board_sha256, html_sha256)"
        " VALUES (?,?,?,?,?,?)",
        (run_id, now_iso(), json.dumps(kpi, ensure_ascii=False),
         json.dumps(sources, ensure_ascii=False), board_sha256, html_sha256),
    )


def replace_runtime(conn, run_id: str, payload: dict) -> None:
    """一轮一条运行态快照（队列＋令牌）；只留最近 N 轮，治库无限涨。"""
    import json
    conn.execute("INSERT OR REPLACE INTO runtime_state(run_id, at, payload)"
                 " VALUES (?,?,?)",
                 (run_id, now_iso(), json.dumps(payload, ensure_ascii=False)))
    conn.execute("DELETE FROM runtime_state WHERE run_id NOT IN"
                 " (SELECT run_id FROM runtime_state ORDER BY run_id DESC LIMIT ?)",
                 (RUNTIME_KEEP,))


def fetch_runtime(conn) -> dict:
    import json
    row = conn.execute("SELECT payload FROM runtime_state"
                       " ORDER BY run_id DESC LIMIT 1").fetchone()
    if not row:
        return {}
    try:
        data = json.loads(row["payload"])
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


RUNTIME_KEEP = 20


def replace_handoffs(conn, run_id: str, rows: list[dict]) -> int:
    """一轮采集的交接索引整体替换（幂等，不累加）。"""
    conn.execute("DELETE FROM handoff_doc WHERE run_id = ?", (run_id,))
    for i, r in enumerate(rows):
        conn.execute(
            "INSERT OR REPLACE INTO handoff_doc"
            "(run_id, slot, rel_path, title, doc_date, ord) VALUES (?,?,?,?,?,?)",
            (run_id, r.get("slot"), r.get("rel_path"), r.get("title"),
             r.get("doc_date"), r.get("ord", i)),
        )
    return len(rows)


def replace_coding(conn, run_id: str, rows: list[dict]) -> int:
    """一轮采集的 V2 run 快照整体替换（幂等，不累加）。"""
    import json
    conn.execute("DELETE FROM coding_run WHERE seen_run = ?", (run_id,))
    for r in rows:
        conn.execute(
            "INSERT OR REPLACE INTO coding_run"
            "(run_id, issue, phase, stage, priority, fleet_id, ship_limit, crew_limit,"
            " gates_json, tasks_total, tasks_done, tasks_running, tasks_blocked, sessions_json,"
            " ship_json, next_action, updated_at, age_min, branch, worktree, seen_run)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (r.get("run_id"), r.get("issue"), r.get("phase"), r.get("stage"),
             r.get("priority"), r.get("fleet_id"),
             int(r.get("ship_limit") or 0), int(r.get("crew_limit") or 0),
             json.dumps(r.get("gates") or {}, ensure_ascii=False),
             int(r.get("tasks_total") or 0), int(r.get("tasks_done") or 0),
             int(r.get("tasks_running") or 0), int(r.get("tasks_blocked") or 0),
             json.dumps(r.get("sessions") or [], ensure_ascii=False),
             json.dumps(r.get("ship") or {}, ensure_ascii=False),
             r.get("next_action"), r.get("updated_at"), r.get("age_min"),
             r.get("branch"), r.get("worktree"), run_id),
        )
    return len(rows)


def fetch_coding(conn, run_id: str) -> list[dict]:
    """读一轮采集的 V2 run 快照；JSON 列解析成对象，坏 JSON 退回空值。"""
    import json
    out = []
    for row in conn.execute(
        "SELECT * FROM coding_run WHERE seen_run = ? ORDER BY run_id", (run_id,)
    ):
        d = dict(row)
        for src, dst, default in (("gates_json", "gates", {}),
                                  ("sessions_json", "sessions", []),
                                  ("ship_json", "ship", {})):
            raw = d.pop(src, None)
            try:
                d[dst] = json.loads(raw) if raw else default
            except ValueError:
                d[dst] = default
        out.append(d)
    return out


# ── 读取（渲染层只用这些）─────────────────────────────────────────

def latest_run(conn) -> str | None:
    row = conn.execute("SELECT MAX(run_id) AS r FROM source_run").fetchone()
    return row["r"] if row and row["r"] else None


def fetch_flights(conn, includes: list[str] | None = None) -> list[dict]:
    sql = "SELECT * FROM v_flight"
    args: list = []
    if includes:
        sql += " WHERE stage IN (%s)" % ",".join("?" * len(includes))
        args = list(includes)
    sql += " ORDER BY stage, updated_at DESC"
    return [dict(r) for r in conn.execute(sql, args)]


def fetch_schedules(conn, run_id: str) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM schedule_row WHERE run_id = ? "
        "ORDER BY table_date DESC, lane, line_no", (run_id,)
    )]


def fetch_handoffs(conn, run_id: str) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM handoff_doc WHERE run_id = ? ORDER BY ord", (run_id,)
    )]


def fetch_sources(conn) -> dict:
    run = latest_run(conn)
    if not run:
        return {}
    return {r["source_id"]: {"status": r["status"], "rows": r["row_count"],
                             "detail": r["detail"]}
            for r in conn.execute(
                "SELECT * FROM source_run WHERE run_id = ?", (run,))}


def commit(conn) -> None:
    conn.commit()


def prune_stale_coding_runs(conn, run_id: str, seen_ids: set[str]) -> int:
    """删掉本轮快照没见到的 coding_run 残留行（run 目录被 gc 后旧行不会自然消失）。

    存储细节收进 db：采集层只报"本轮见到了哪些 run"，怎么删由本模块拥有。
    返回删除行数。调用方负责提交——本函数不 commit。
    """
    cur = conn.execute(
        "SELECT COUNT(*) AS n FROM coding_run WHERE seen_run != ?", (run_id,))
    before = cur.fetchone()["n"]
    if seen_ids:
        conn.execute(
            "DELETE FROM coding_run WHERE seen_run != ? AND run_id NOT IN (%s)"
            % ",".join("?" * len(seen_ids)),
            (run_id, *sorted(seen_ids)),
        )
    else:
        conn.execute("DELETE FROM coding_run WHERE seen_run != ?", (run_id,))
    after = conn.execute(
        "SELECT COUNT(*) AS n FROM coding_run WHERE seen_run != ?", (run_id,)).fetchone()["n"]
    return max(0, before - after)


# ── history store（趋势线正本 history.jsonl 也归 db 拥有）────────────
#
# R9：history 是存储格式，不是渲染逻辑。render 只读它做趋势线，
# 写 history 与读 history 都只能走这里；collect/render 不得直接碰文件。

HISTORY_FILENAME = "history.jsonl"       # 每轮一行 KPI：趋势线的正本
TREND_KEEP = 24                           # 折线画近多少轮


def _history_path(board_dir: str) -> str:
    return os.path.join(board_dir, HISTORY_FILENAME)


def read_trend(board_dir: str | None, keep: int = TREND_KEEP) -> list[dict]:
    """读 history.jsonl 末尾 N 轮（趋势线用）。文件不在就返回空，不报错。"""
    import json
    if not board_dir:
        return []
    path = _history_path(board_dir)
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue                # 坏行跳过，不拖垮整条趋势
    except OSError:
        return []
    return rows[-keep:]


def build_history_row(run_id: str, kpi: dict, sources: dict,
                      coding_trend: dict | None = None) -> dict:
    """内存里拼出一轮 history 行（含本轮）：先给产物用，落盘等产物成功后再说。"""
    degraded = [k for k, v in (sources or {}).items()
                if (v or {}).get("status") not in ("ok", None)]
    row = {"run_id": run_id, "at": now_iso(),
           "kpi": {k: v for k, v in kpi.items() if k != "by_stage"},
           "by_stage": kpi.get("by_stage") or {},
           "degraded": degraded}
    if coding_trend is not None:
        row["coding_trend"] = coding_trend
    return row


def append_history(board_dir: str, run_id: str, kpi: dict, sources: dict,
                   coding_trend: dict | None = None) -> bool:
    """每轮追写一行 KPI（同一 run 幂等，只留一行）。写失败返回 False，不抛异常。

    调用时机只能是 refresh writer 在产物（board.json/index.html）落盘成功之后：
    history 一旦追写，趋势线就含本轮；产物失败时绝不能先写 history。
    """
    import json
    keep = [r for r in read_trend(board_dir, keep=100000)
            if r.get("run_id") != run_id]
    keep.append(build_history_row(run_id, kpi, sources, coding_trend))
    try:
        with open(_history_path(board_dir), "w", encoding="utf-8") as f:
            for r in keep:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    except OSError:
        return False
    return True


def _replace_file(src: str, dst: str) -> None:
    """Windows 上读者短暂占用文件时重试；最终失败仍抛给发布事务。"""
    import time
    for attempt in range(6):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.05 * (attempt + 1))


def _publish_files(board_dir: str, files: dict[str, bytes],
                   conn: sqlite3.Connection | None = None) -> dict:
    """固定文件名发布的补偿事务：先备份并暂存整代，再替换、提交 DB。

    任一暂存/替换/commit 失败，已发布文件全部恢复到备份字节；没有旧文件的
    产物则移除。conn 非空时，只有三件套都落盘后才提交采集事务。
    """
    os.makedirs(board_dir, exist_ok=True)
    names = list(files)
    # 暂存目录用 os.mkdir（默认 0o777，继承 board_dir 的 ACL），不用 tempfile.mkdtemp：
    # Python 3.12 在 Windows 上把 0o700 的目录写成显式限制性 ACL（OWNER RIGHTS/SYSTEM/
    # Administrators）。看板定时任务以提权令牌运行时，os.replace 后的产物属主是
    # Administrators，非提权的本机用户会被挡在读之外（2026-12-16 boards/kai-mode 锁死事故）。
    backup_dir = os.path.join(board_dir, ".publish-" + uuid.uuid4().hex[:12])
    os.mkdir(backup_dir)
    try:
        backups = {}
        for name in names:
            target = os.path.join(board_dir, name)
            backup = os.path.join(backup_dir, name)
            if os.path.exists(target):
                with open(target, "rb") as f:
                    old = f.read()
                with open(backup, "wb") as f:
                    f.write(old)
                backups[name] = backup
            else:
                backups[name] = None

        staged = {}
        for name, data in files.items():
            tmp = os.path.join(backup_dir, name + ".new")
            with open(tmp, "wb") as f:
                f.write(data)
            staged[name] = tmp

        published = []
        try:
            for name in names:
                _replace_file(staged[name], os.path.join(board_dir, name))
                published.append(name)
            if conn is not None:
                commit(conn)
        except Exception:
            if conn is not None:
                try:
                    conn.rollback()
                except sqlite3.Error:
                    pass
            for name in reversed(published):
                target = os.path.join(board_dir, name)
                backup = backups[name]
                if backup is None:
                    if os.path.exists(target):
                        os.remove(target)
                else:
                    _replace_file(backup, target)
            raise
    finally:
        shutil.rmtree(backup_dir, ignore_errors=True)

    return {name: {"path": os.path.join(board_dir, name),
                   "sha256": hashlib.sha256(data).hexdigest(),
                   "bytes": len(data)}
            for name, data in files.items()}


def publish_files(board_dir: str, files: dict[str, bytes]) -> dict:
    """无 DB 的兼容发布（初始化用）；失败时同样恢复旧代。"""
    return _publish_files(board_dir, files)


def publish_generation(conn: sqlite3.Connection, board_dir: str, run_id: str,
                       files: dict[str, bytes], history_row: dict,
                       kpi: dict, sources: dict) -> dict:
    """board.json/index.html/history/DB 的唯一发布点，失败整体补偿。"""
    import json

    # 旧 history 只追加/替换本轮，保持原有幂等语义。
    rows = [r for r in read_trend(board_dir, keep=100000)
            if r.get("run_id") != run_id]
    rows.append(history_row)
    history = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    all_files = dict(files)
    all_files[HISTORY_FILENAME] = history.encode("utf-8")
    paths = {name: {"sha256": hashlib.sha256(data).hexdigest(),
                    "bytes": len(data)} for name, data in all_files.items()}
    record_board_run(conn, run_id, kpi, sources,
                     paths["board.json"]["sha256"], paths["index.html"]["sha256"])
    result = _publish_files(board_dir, all_files, conn)
    return {name: result[name] for name in files}


def rollback(conn) -> None:
    """事务回滚：产物写失败时用，保证消费者选不到新 run。"""
    try:
        conn.rollback()
    except Exception:
        pass


if __name__ == "__main__":  # 手工建库／查版本
    import argparse
    ap = argparse.ArgumentParser(description="board 库维护")
    ap.add_argument("--db", required=True, help="board.db 路径")
    ap.add_argument("--schema", required=True, help="schema 目录")
    a = ap.parse_args()
    c = connect(a.db)
    files = migrate(c, a.schema)
    print(f"已应用：{', '.join(files)}")
    print(f"schema_version = {schema_version(c)}")
    c.close()
