#!/usr/bin/env python3
"""中控台只读聚合服务的取数层。

一处取数，四个分区：手册 / 看板 / 记忆 / 体检。
规矩：
- 只读。这里不发任何写请求，不碰仓内文件（唯一的例外是 doctor 子进程自己写不写，见下）。
- 诚实。取不到就说取不到，给 `available: false` 和 `reason`，不编数字，不用旧值冒充新值。
- 不编造路径。仓内路径一律相对仓根，运行数据路径一律从 engine/memory/memory.paths 读。
- doctor 结果带 TTL 缓存，页面刷得再勤也不会把 10 秒的体检每次都跑一遍。
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time

# ── doctor 读数缓存（TTL 60 秒，与 #42/T11 的约定一致）──────────────────────
DOCTOR_TTL = 60.0
_DOCTOR_LOCK = threading.Lock()
_DOCTOR_CACHE: dict = {"at": 0.0, "payload": None}

# 分区归属：体检的每一项都归到某个域，页面据此分组展示。
# 这张表必须与 doctorlib.CHECKS 一一对应（多一条是臆造，少一条是漏项），
# test_console_service.py 会拿真 CHECKS 比对，新增判据没归类就报红。
DOMAIN_OF = {
    # 内核与契约：注册表、技能规格、协议、角色、输出契约
    "registry-file": "core",
    "registry-fields": "core",
    "capability-registry": "core",
    "skill-frontmatter": "core",
    "frontmatter-yaml": "core",
    "skill-bindings": "core",
    "unregistered-skill": "core",
    "missing-skill-path": "core",
    "skill-spec": "core",
    "command-surface": "core",
    "machine-path": "core",
    "broken-link": "core",
    "pointer-targets": "core",
    "tracked-cache": "core",
    "gitattributes-bat": "core",
    "version-in-readme": "core",
    "canon-dup": "core",
    "naming-vocabulary": "core",
    "payload-budget": "core",
    "payload-refs": "core",
    "fork-drift": "core",
    "adr-index": "core",
    "core-protocol": "core",
    "host-neutral": "core",
    "dispatch-preset": "core",
    "role-instructions": "core",
    "role-boundary": "core",
    "role-registry": "core",
    "role-person-candidates": "core",
    "profiles": "core",
    "workflows": "core",
    "route-integrity": "core",
    "decoupling-gate": "core",
    "project-aliases": "core",
    "spec-shared": "core",
    "output-contract": "core",
    "summary-derived": "core",
    "openbot-projection": "core",
    "kai-team-align": "core",
    "openbot-zero-copy": "core",
    "emoji-derived": "core",
    "slot-binding": "core",
    # 安装与插件
    "plugin-manifest": "install",
    "install-set-match": "install",
    "install-sync": "install",
    "install-profiles": "install",
    "install-receipt": "install",
    "package-layout": "install",
    "config-instance": "install",
    # 技能测试（默认 --without-tests 时跳过，跳过原因照抄判据自己的说法）
    "skill-tests": "skills",
    # 交接件与台账
    "handoff-slots": "handoff",
    "board-reconcile": "handoff",
    "trails-integrity": "handoff",
    "coordination-ledger": "handoff",
    "git-hooks": "handoff",
    "sync-alignment": "handoff",
    "governance-registry": "handoff",
    "goals": "handoff",
    "goals-ledger": "handoff",
    "governance-assets": "handoff",
    "rule-conflict": "handoff",
    "agents-load-audit": "handoff",
    # 记忆
    "memory-quality": "memory",
    # 手册落地页
    "landing-compare": "manual",
    # 统一 UI 面
    "keep-fit-ratchet": "ui",
    "structure-page": "ui",
    "host-root-links": "ui",
    "ui-single-source": "ui",
    "ui-legacy-palette": "ui",
    "ui-dangling-tokens": "ui",
    "ui-scale": "ui",
    "ui-registry": "ui",
    "board-tokens-sync": "ui",
"diagram-contrast": "ui",
    # 手册事实同步（技能数／插件数／ADR 数／默认入口）
    "fact-sync": "manual",
}
DOMAIN_TITLE = {
    "core": "内核与契约",
    "install": "安装与插件",
    "skills": "技能测试",
    "handoff": "交接件与台账",
    "memory": "记忆",
    "manual": "手册",
    "board": "看板",
    "jobs": "计划任务",
    "ui": "统一 UI 面",
    "other": "未归类",
}

MEMORY_PORTS = ((8890, "嵌入代理"), (8899, "llama.cpp 推理"), (8888, "记忆 API"), (8889, "复核 UI"))


def repo_root(start: str | None = None) -> str:
    """engine/console/ 上溯两级即仓根；不靠 cwd，避免从别处启服务时认错仓。"""
    here = start or os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", ".."))


def _read_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _count_lines(path: str) -> int:
    with open(path, encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)


def _port_alive(port: int, host: str = "127.0.0.1", timeout: float = 0.35) -> bool:
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


# ── 分区一：手册 ───────────────────────────────────────────────────────────
def section_manual(root: str) -> dict:
    out: dict = {"available": True, "pages": [], "skills": 0, "plugins": 0}
    manual = os.path.join(root, "manual")
    try:
        pages = sorted(f for f in os.listdir(manual) if f.endswith(".html"))
    except OSError as exc:
        return {"available": False, "reason": "manual/ 读不到：%s" % exc}
    out["pages"] = pages
    out["page_count"] = len(pages)

    # 技能数以 registry.json 为唯一正本（42 条），不去数目录——目录里只装得下插件自带的子集，
    # 数目录会把 42 说成 21，页面上就是假数字。
    reg = os.path.join(root, "registry.json")
    try:
        data = _read_json(reg)
        skills = data.get("skills")
        out["skills"] = len(skills) if isinstance(skills, (list, dict)) else 0
        plugins = data.get("plugins")
        out["plugins"] = len(plugins) if isinstance(plugins, (list, dict)) else 0
    except (OSError, ValueError):
        out["skills_available"] = False
        out["plugins_available"] = False
    return out


# ── 分区二：看板 ───────────────────────────────────────────────────────────
# 票源是 board.db 的 v_flight（全量、不被裁剪），board.json 只出元信息
# （generated_at/kpi/degraded/direction）：它的 flights 会被 render.trim_to_bytes
# 按字节预算裁空，拿它数票数出来永远是 0。数据通道与构建期共用 console/boardfeed.py，
# 不在这里写第二套取票口径。
_BOARDFEED = None


def _boardfeed(root: str):
    """按文件路径加载仓内看板数据通道（engine 不 import console 包，与 server.py 同法）。"""
    global _BOARDFEED
    if _BOARDFEED is None:
        path = os.path.join(root, "console", "boardfeed.py")
        if not os.path.exists(path):
            raise RuntimeError("看板数据通道不在：console/boardfeed.py")
        spec = importlib.util.spec_from_file_location("kb_boardfeed_for_sources", path)
        if spec is None or spec.loader is None:
            raise RuntimeError("看板数据通道加载失败：console/boardfeed.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _BOARDFEED = mod
    return _BOARDFEED


def _age_of(generated) -> int | None:
    """生成时刻 → 数据年龄（秒）。读不懂就 None，不拿 0 冒充刚刷过。"""
    if not isinstance(generated, str):
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})", generated)
    if not m:
        return None
    try:
        ts = time.mktime(tuple(int(x) for x in m.groups()) + (0, 0, -1))
    except (OverflowError, ValueError):
        return None
    return max(0, int(time.time() - ts))


def section_board(root: str, board: str = "kai-mode") -> dict:
    # 正本板走数据通道（board.db）；别的板没有通道时退回 board.json 的 flights
    if board == "kai-mode":
        try:
            snap, why = _boardfeed(root).read_board(root)
        except Exception as exc:  # 通道坏了不遮：如实说，页面按「本项不提供」写
            snap, why = None, "看板数据通道起不来：%s" % exc
        if snap is not None:
            counts: dict = {}
            for card in snap.get("cards") or []:
                key = card.get("stage_label") or card.get("stage") or "unknown"
                counts[key] = counts.get(key, 0) + 1
            generated = snap.get("generated_at") or ""
            return {
                "available": True,
                "board": board,
                "source": snap.get("source") or "",
                "generated_at": generated,
                "age_seconds": _age_of(generated),
                "kpi": snap.get("kpi"),
                "flight_count": snap.get("total") or 0,
                "open_count": snap.get("open_total") or 0,
                "closed_count": snap.get("closed_total") or 0,
                "state_counts": counts,
                "degraded": snap.get("degraded"),
                "direction": snap.get("direction") or "",
            }
        json_why = why
    else:
        json_why = ""

    path = os.path.join(root, "boards", board, "board.json")
    try:
        data = _read_json(path)
    except OSError as exc:
        return {"available": False,
                "reason": "board.json 读不到：%s%s" % (exc, ("；" + json_why) if json_why else "")}
    except ValueError as exc:
        return {"available": False,
                "reason": "board.json 不是合法 JSON：%s%s" % (exc, ("；" + json_why) if json_why else "")}

    flights = data.get("flights") or []
    states: dict = {}
    if isinstance(flights, list):
        for f in flights:
            if isinstance(f, dict):
                # 看板正本用 stage / stage_label（不是 state），拿错字段就会把 17 张票全算成 unknown
                key = f.get("stage_label") or f.get("stage") or "unknown"
                states[key] = states.get(key, 0) + 1
    generated = data.get("generated_at")
    # 这条是兜底路径：flights 可能已被字节预算裁空，页面据 reason 说明票数不全
    return {
        "available": True,
        "board": board,
        "source": os.path.join("boards", board, "board.json"),
        "generated_at": generated,
        "age_seconds": _age_of(generated),
        "kpi": data.get("kpi"),
        "flight_count": len(flights) if isinstance(flights, list) else 0,
        "open_count": None,
        "closed_count": None,
        "state_counts": states,
        "degraded": data.get("degraded"),
        "direction": data.get("direction") or "",
        "reason": json_why or "看板库取不到，票数按 board.json 的摘要面计（可能被裁剪）",
    }


# ── 按需刷新（#41/T10）────────────────────────────────────────────────────
# 规矩：人工点一下就刷，但 60 秒内不许重复采集——采集要跑 GitHub + 读写 board.db，
# 连点会把这台机器和 rate limit 一起打满。限流状态只在内存里，进程重启即清，够用。
REFRESH_MIN_INTERVAL = 60.0
REFRESH_TIMEOUT = 180.0
_REFRESH_LOCK = threading.Lock()
_REFRESH_STATE: dict = {"at": 0.0, "ok": None, "detail": "", "duration": None}


def _iso(ts: float | None = None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() if ts is None else ts))


def refresh_state() -> dict:
    with _REFRESH_LOCK:
        at = _REFRESH_STATE["at"]
        return {
            "last_refresh_at": _iso(at) if at else None,
            "seconds_since": int(time.time() - at) if at else None,
            "ok": _REFRESH_STATE["ok"],
            "detail": _REFRESH_STATE["detail"],
            "duration_seconds": _REFRESH_STATE["duration"],
        }


def _default_refresh_runner(root: str, config: str) -> tuple:
    """跑一次 board 采集。用 refresh_if_dirty.py --force：它是仓内既有入口，
    脏标记与 max-age 的账都在它那里算，聚合服务不另起一套采集。"""
    script = os.path.join(root, "board", "skills", "board", "scripts", "refresh_if_dirty.py")
    if not os.path.isfile(script):
        return 2, "采集脚本缺失：%s" % script
    cmd = [sys.executable, script, "--repo-root", root, "--config", config, "--force", "--quiet"]
    try:
        p = subprocess.run(cmd, cwd=root, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=REFRESH_TIMEOUT)
    except subprocess.TimeoutExpired:
        return 124, "采集超时（%.0f 秒）" % REFRESH_TIMEOUT
    except OSError as exc:
        return 2, "采集起不来：%s" % exc
    tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()
    return p.returncode, (tail[-1] if tail else "")


def refresh_board(root: str, board: str = "kai-mode", force: bool = False,
                  runner=None) -> dict:
    """触发一次看板刷新。

    返回里无论成败都带当前 board 分区读数：采集失败时页面显示的是上一份 board.json
    和它的年龄，而不是空白——这条是 #41 的 AC4。
    """
    now = time.time()
    with _REFRESH_LOCK:
        last = _REFRESH_STATE["at"]
        if last and (now - last) < REFRESH_MIN_INTERVAL and not force:
            since = int(now - last)
            return {
                "refreshed": False,
                "reason": "刚刷过",
                "last_refresh_at": _iso(last),
                "seconds_since": since,
                "next_allowed_in": int(REFRESH_MIN_INTERVAL - since),
                "board": section_board(root, board),
            }

    # 板配置随板走：正本在 boards/<板>/board.config.json（与 console/boardfeed.py 的 CONFIG_REL 一致）
    config = os.path.join(root, "boards", board, "board.config.json")
    if not os.path.isfile(config):
        return {
            "refreshed": False,
            "ok": False,
            "reason": "板配置不在（boards/%s/board.config.json）" % board,
            "detail": "板配置不在（boards/%s/board.config.json）" % board,
            "last_refresh_at": _iso(_REFRESH_STATE["at"]),
            "board": section_board(root, board),
        }
    started = time.time()
    runner = runner or _default_refresh_runner
    rc, detail = runner(root, config)
    duration = round(time.time() - started, 1)
    ok = rc == 0
    with _REFRESH_LOCK:
        _REFRESH_STATE.update({"at": time.time(), "ok": ok,
                               "detail": detail, "duration": duration})
    out = {
        "refreshed": ok,
        "ok": ok,
        "rc": rc,
        "detail": detail,
        "duration_seconds": duration,
        "last_refresh_at": _iso(_REFRESH_STATE["at"]),
        "board": section_board(root, board),
    }
    if not ok:
        # 失败不改仓内任何字节，只把上一次读数和年龄交出去，页面据此标「陈旧」
        out["reason"] = "采集失败，返回上一次 board.json"
        out["stale"] = True
    return out


# ── 分区三：记忆 ───────────────────────────────────────────────────────────
def _parse_paths(path: str) -> dict:
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def section_memory(root: str) -> dict:
    paths_file = os.path.join(root, "engine", "memory", "memory.paths")
    try:
        paths = _parse_paths(paths_file)
    except OSError as exc:
        return {"available": False, "reason": "memory.paths 读不到：%s" % exc}
    ports = [{"port": p, "name": name, "alive": _port_alive(p)} for p, name in MEMORY_PORTS]
    data_dir = paths.get("pg0_data_dir", "")
    return {
        "available": True,
        "pg0_instance": paths.get("pg0_instance", ""),
        "pg0_data_dir_exists": bool(data_dir) and os.path.isdir(data_dir),
        "ports": ports,
        "alive_count": sum(1 for p in ports if p["alive"]),
        "port_count": len(ports),
    }


# ── 分区四：体检 ───────────────────────────────────────────────────────────
def _run_doctor(root: str, timeout: float = 180.0) -> dict:
    """子进程跑 doctor --json。不跑 --with-tests：那是 11 分半的技能测试，页面等不起。"""
    cmd = [sys.executable, os.path.join(root, "scripts", "doctor.py"), "--root", root, "--json"]
    try:
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "doctor 超时（%.0f 秒）" % timeout}
    except OSError as exc:
        return {"ok": False, "error": "doctor 起不来：%s" % exc}
    raw = (proc.stdout or "").strip()
    try:
        payload = json.loads(raw)
    except ValueError:
        return {"ok": False, "error": "doctor 输出不是 JSON（rc=%d）：%s" % (proc.returncode, raw[:200])}
    payload["rc"] = proc.returncode
    payload["run_seconds"] = None
    return payload


def doctor_report(root: str, ttl: float = DOCTOR_TTL, force: bool = False) -> dict:
    """带 TTL 的体检读数。响应永远带 checked_at（这次的读数是哪来的）与 rc。"""
    now = time.time()
    with _DOCTOR_LOCK:
        cached = _DOCTOR_CACHE["payload"]
        if cached is not None and not force and (now - _DOCTOR_CACHE["at"]) < ttl:
            out = dict(cached)
            out["cached"] = True
            out["cache_age_seconds"] = int(now - _DOCTOR_CACHE["at"])
            return out
    started = time.time()
    payload = _run_doctor(root)
    elapsed = time.time() - started
    payload["cached"] = False
    payload["checked_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    payload["run_seconds"] = round(elapsed, 2)
    payload["cache_age_seconds"] = 0
    payload["ttl_seconds"] = int(ttl)
    with _DOCTOR_LOCK:
        _DOCTOR_CACHE["at"] = time.time()
        _DOCTOR_CACHE["payload"] = payload
    return dict(payload)


def group_checks(payload: dict) -> dict:
    """把逐项判据按域分组。每项只留 id/status/detail，够页面用，不塞内部结构。"""
    groups: dict = {}
    for chk in payload.get("checks") or []:
        cid = chk.get("id", "")
        domain = DOMAIN_OF.get(cid, "other")
        groups.setdefault(domain, []).append(
            {"id": cid, "status": chk.get("status"), "detail": chk.get("detail")}
        )
    out = {}
    for domain, items in groups.items():
        out[domain] = {
            "title": DOMAIN_TITLE.get(domain, domain),
            "total": len(items),
            "red": sum(1 for i in items if i["status"] == "fail"),
            "skip": sum(1 for i in items if i["status"] == "skip"),
            "items": items,
        }
    return out


def section_health(root: str) -> dict:
    payload = doctor_report(root)
    checks = payload.get("checks") or []
    if not checks:
        return {
            "available": False,
            "reason": payload.get("error", "体检没有返回任何判据"),
            "checked_at": payload.get("checked_at"),
        }
    return {
        "available": True,
        "ok": bool(payload.get("ok")),
        "rc": payload.get("rc"),
        "checked_at": payload.get("checked_at"),
        "cached": payload.get("cached"),
        "cache_age_seconds": payload.get("cache_age_seconds"),
        "ttl_seconds": payload.get("ttl_seconds"),
        "run_seconds": payload.get("run_seconds"),
        "total": len(checks),
        "green": sum(1 for c in checks if c.get("status") == "ok"),
        "red": sum(1 for c in checks if c.get("status") == "fail"),
        "skip": sum(1 for c in checks if c.get("status") == "skip"),
    }


# ── 汇总 ───────────────────────────────────────────────────────────────────
def overview(root: str | None = None, board: str = "kai-mode") -> dict:
    root = root or repo_root()
    sections = {}
    for name, fn in (
        ("manual", lambda: section_manual(root)),
        ("board", lambda: section_board(root, board)),
        ("memory", lambda: section_memory(root)),
        ("health", lambda: section_health(root)),
    ):
        try:
            sections[name] = fn()
        except Exception as exc:  # 一个分区炸了不许拖倒整页
            sections[name] = {"available": False, "reason": "%s: %s" % (type(exc).__name__, exc)}
    return {
        "ok": True,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "repo_root": root,
        "sections": sections,
    }
