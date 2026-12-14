"""中控台事实读数：数字只在这里取，页面与分区一律不许手写。

口径（与 doctor / 看板正本对齐）：
- 技能数、插件数认 registry.json 正本；
- 门禁项数认 scripts/doctorlib 的 CHECKS 注册表；
- 在办票数与看板时间认 boards/kai-mode/board.json；
- 取不到的项返回 None，并附 reason，页面按「本项不提供」如实显示（不填零）。
"""

import json
import os
import sys

# 聚合服务（T8）绝对地址：页面内 API 一律用绝对地址，禁止相对路径。
API_BASE = "http://127.0.0.1:8892"
API_PATHS = {
    "overview": "/api/overview",
    "board": "/api/board",
    "doctor": "/api/doctor",
    "refresh": "/api/refresh",
}


def api_url(name):
    """取聚合服务端点绝对地址。"""
    if name not in API_PATHS:
        raise KeyError("未知端点：%s" % name)
    return API_BASE + API_PATHS[name]


def _read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _missing(where, why):
    return {"value": None, "source": where, "reason": why}


def registry_counts(root):
    """技能数 / 插件数：registry.json 正本。"""
    path = os.path.join(root, "registry.json")
    if not os.path.exists(path):
        return _missing("registry.json", "仓库里没有 registry.json 正本"), _missing("registry.json", "仓库里没有 registry.json 正本")
    try:
        data = _read_json(path)
    except Exception as exc:  # 正本坏了要如实说，不能静默当 0
        why = "registry.json 解析失败：%s" % exc
        return _missing("registry.json", why), _missing("registry.json", why)
    skills = data.get("skills") or []
    plugins = data.get("plugins") or []
    return (
        {"value": len(skills), "source": "registry.json", "unit": "条"},
        {"value": len(plugins), "source": "registry.json", "unit": "个"},
    )


def check_count(root):
    """门禁项数：doctorlib.CHECKS 注册表长度（不跑门禁，只读注册表）。"""
    scripts = os.path.join(root, "scripts")
    added = scripts not in sys.path
    if added:
        sys.path.insert(0, scripts)
    try:
        import doctorlib  # noqa: PLC0415 - 持仓内模块，需先补 sys.path
    except Exception as exc:
        return _missing("scripts/doctorlib", "doctorlib 不可导入：%s" % exc)
    finally:
        if added and scripts in sys.path:
            sys.path.remove(scripts)
    checks = getattr(doctorlib, "CHECKS", None)
    if not checks:
        return _missing("scripts/doctorlib", "doctorlib 里没有 CHECKS 注册表")
    return {"value": len(checks), "source": "scripts/doctorlib/__init__.py", "unit": "项"}


def board_summary(root):
    """在办票数与看板时间：board.json 正本。"""
    path = os.path.join(root, "boards", "kai-mode", "board.json")
    if not os.path.exists(path):
        return _missing("boards/kai-mode/board.json", "看板数据不在库里，先跑一次采集")
    try:
        data = _read_json(path)
    except Exception as exc:
        return _missing("boards/kai-mode/board.json", "board.json 解析失败：%s" % exc)
    flights = data.get("flights") or []
    stages = {}
    for row in flights:
        label = row.get("stage_label") or row.get("stage") or "未知"
        stages[label] = stages.get(label, 0) + 1
    return {
        "value": len(flights),
        "source": "boards/kai-mode/board.json",
        "unit": "张",
        "generated_at": data.get("generated_at") or "",
        "stage_counts": stages,
        "direction": data.get("direction") or "",
    }


def read_facts(root):
    """汇总事实快照。任何一项取不到都给 reason，页面如实标注。"""
    skills, plugins = registry_counts(root)
    board = board_summary(root)
    facts = {
        "skills": skills,
        "plugins": plugins,
        "checks": check_count(root),
        "flights": {
            "value": board.get("value"),
            "source": board.get("source"),
            "unit": board.get("unit", "张"),
            "reason": board.get("reason"),
            "stage_counts": board.get("stage_counts") or {},
            "direction": board.get("direction") or "",
        },
        "snapshot_at": board.get("generated_at") or "",
        "api_base": API_BASE,
    }
    return facts


def fact_value(item):
    """统一取数字：取不到返回 None（页面显示「本项不提供」，绝不填 0）。"""
    return item.get("value")
