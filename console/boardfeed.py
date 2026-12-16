"""看板数据通道：构建期只读正本 board.db，取全量票。

为什么要这一层：
- `boards/kai-mode/board.json` 是给 AI 读的摘要面，flights 会被 trim_to_bytes 裁空，
  票表用它就是空表；真正一张不落的票在 board.db 的 v_flight 视图里。
- 只读打开（mode=ro + PRAGMA query_only），不写、不加锁、不碰采集链路。

取不到就返回 (None, 原因)，页面按「本项不提供」如实写，不填零。
"""

import json
import os
import sqlite3
import time

BOARD_DIR_REL = os.path.join("boards", "kai-mode")
DB_REL = os.path.join(BOARD_DIR_REL, "board.db")
JSON_REL = os.path.join(BOARD_DIR_REL, "board.json")
CONFIG_REL = os.path.join(BOARD_DIR_REL, "board.config.json")

# 正本五步链（板配置缺项时的兜底顺序，与 board.config.json 的 stages 对齐）
DEFAULT_STAGES = (
    ("queued", "排队"),
    ("flying", "施工中"),
    ("review", "审查"),
    ("to_ship", "待发货"),
    ("closed", "已收尾"),
)
# 离链阶段：不占主链位置，单独一列，避免冒充正流程
DEFAULT_OFF_CHAIN = (
    ("ready", "可领"),
    ("assigned", "已派未动"),
    ("hold", "挡住"),
    ("stale", "停滞"),
    ("unresolved", "残留分支"),
)


def _json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), ""
    except Exception as exc:
        return None, "%s 解析失败：%s" % (os.path.basename(path), exc)


def _cfg(root):
    path = os.path.join(root, CONFIG_REL)
    if not os.path.exists(path):
        return None, "板配置不在（%s）" % CONFIG_REL
    data, why = _json(path)
    if data is None:
        return None, why
    return data, ""


def _stages(cfg):
    """主链与离链阶段：一律以板配置为准，配置缺项才退回兜底常量。"""
    stages = [(s.get("key"), s.get("label") or s.get("key"))
              for s in (cfg or {}).get("stages") or [] if s.get("key")]
    off = [(s.get("key"), s.get("label") or s.get("key"))
           for s in (cfg or {}).get("off_chain_stages") or [] if s.get("key")]
    return (stages or list(DEFAULT_STAGES)), (off or list(DEFAULT_OFF_CHAIN))


# 采集进程（写 boards/*/board.db）与本通道（只读）并发时，只读打开会短时撞锁：
# 一次写事务可能超过 connect 的 busy 等待，直接放弃就会把 47 张票数成 0，页面写
# 「看板数据取不到」。这里重试的只是「瞬时锁」，重试用尽仍读不到就照实报原因，
# 不拿旧快照、也不拿 0 冒充。
LOCK_RETRY = 3
LOCK_WAIT = 0.4


def _transient(exc):
    """是不是瞬时锁／句柄问题（只读打开与采集写入撞车时会抛这几类）。"""
    text = str(exc).lower()
    return ("locked" in text or "busy" in text or "unable to open" in text
            or "disk i/o" in text)


def _flights(root):
    """只读打开 board.db 取全量票。返回 (rows, why)。"""
    path = os.path.join(root, DB_REL)
    if not os.path.exists(path):
        return None, "看板库不在（%s），先跑一次采集" % DB_REL
    uri = "file:%s?mode=ro" % path.replace("\\", "/").replace("?", "%3f").replace("#", "%23")
    why = ""
    for attempt in range(LOCK_RETRY):
        conn = None
        try:
            conn = sqlite3.connect(uri, uri=True, timeout=4.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA query_only = 1")
            # 排序三键钉死（stage、更新时间、uid）：同一时刻的票也有固定次序，页面不抖
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM v_flight ORDER BY stage, updated_at DESC, uid")]
            return rows, ""
        except Exception as exc:
            why = "看板库读不动：%s" % exc
            if not _transient(exc):
                return None, why
        finally:
            if conn is not None:
                conn.close()
        time.sleep(LOCK_WAIT * (attempt + 1))
    return None, why


def _card(row):
    """票 → 卡片视图。字段只做取值与裁剪，不做判断。"""
    title = (row.get("title") or "").strip()
    why = (row.get("why") or "").strip()
    labels = (row.get("labels") or "").strip()
    return {
        "uid": row.get("uid") or "",
        "no": (row.get("ticket") or "").strip() or "（无票号）",
        "has_ticket": bool((row.get("ticket") or "").strip()),
        "title": title or "（这张票没写标题）",
        "stage": row.get("stage") or "",
        "stage_label": row.get("stage_label") or row.get("stage") or "未标阶段",
        "owner": (row.get("owner") or "").strip() or "未指派",
        "persona": (row.get("persona") or "").strip(),
        "milestone": (row.get("milestone") or "").strip(),
        "why": why,
        "labels": [x.strip() for x in labels.split(",") if x.strip()],
        "url": (row.get("url") or "").strip(),
        "updated_at": row.get("updated_at") or "",
        "closed_at": row.get("closed_at") or "",
        "stale_days": row.get("stale_days"),
        "planned": bool(row.get("planned")),
        "open": bool(row.get("open")),
        "prev_stage": row.get("prev_stage") or "",
        "source": (row.get("source") or "").strip(),
    }


def read_board(root):
    """返回看板快照；库或配置取不到时 snb=None + why。"""
    cfg, cfg_why = _cfg(root)
    rows, rows_why = _flights(root)
    meta, meta_why = _json(os.path.join(root, JSON_REL))
    if rows is None:
        return None, rows_why

    stages, off_chain = _stages(cfg)
    cards = [_card(r) for r in rows]
    by_stage = {}
    for card in cards:
        by_stage.setdefault(card["stage"], []).append(card)

    lanes = []
    for key, label in stages:
        lanes.append({"key": key, "label": label, "kind": "chain",
                      "cards": by_stage.get(key, []), "count": len(by_stage.get(key, []))})
    off_lanes = []
    for key, label in off_chain:
        got = by_stage.get(key, [])
        if got:
            off_lanes.append({"key": key, "label": label, "kind": "off",
                              "cards": got, "count": len(got)})
    # 正本里出现、配置没声明的阶段也照实列出，不吞票
    known = {key for key, _ in stages} | {key for key, _ in off_chain}
    for key, got in sorted(by_stage.items()):
        if key not in known:
            off_lanes.append({"key": key or "unknown",
                              "label": (got[0]["stage_label"] if got else key) or "未标阶段",
                              "kind": "off", "cards": got, "count": len(got)})

    # stale_after 是「阶段 → 容忍天数」的映射，不是单个数；只留数字项，别的写法一律忽略
    raw_stale = (cfg or {}).get("stale_after") or {}
    over = {k: int(v) for k, v in raw_stale.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)}
    snapshot = {
        "source": DB_REL,
        "config_source": CONFIG_REL,
        "board": (meta or {}),
        "meta_why": meta_why,
        "cfg_why": cfg_why,
        "lanes": lanes,
        "off_lanes": off_lanes,
        "cards": cards,
        "total": len(cards),
        "open_total": sum(1 for c in cards if c["open"]),
        "closed_total": sum(1 for c in cards if not c["open"]),
        "stale_after": over,
        "milestones": (meta or {}).get("milestones") or [],
        "degraded": (meta or {}).get("degraded") or [],
        "direction": (meta or {}).get("direction") or "",
        "generated_at": (meta or {}).get("generated_at") or "",
        "kpi": (meta or {}).get("kpi") or {},
        "trend": (meta or {}).get("trend") or [],
        "coding": (meta or {}).get("coding") or {},
    }
    return snapshot, ""
