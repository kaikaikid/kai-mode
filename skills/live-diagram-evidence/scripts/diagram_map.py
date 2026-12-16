#!/usr/bin/env python3
"""证据 → diagram-design 图型数据映射（54 型全覆盖）。

设计原则
--------
1. **只映射有证据的字段**。每个图型声明 `support`：
   - `derived`  ：完全可由 evidence 派生（本脚本生成 data 块）
   - `partial`  ：主体结构可派生，但合规渲染还需要证据之外的输入（时间、人员、
                  业务语义、协议字段等），生成时显式列出缺失项
   - `external` ：代码证据无法支撑，本技能拒绝伪造，只给出需要的输入清单；
                  若用户按 `examples/external-inputs/<type>.json` 模板补齐外部输入，
                  用 `--inputs DIR` 即可把 sample 折成该型 data 块出图（缺模板仍如实
                  声明缺口，不猜）
2. 每个图型声明 `attrs`（该型在 diagram-design 契约中使用的 `data-*` 属性），
   这些属性名逐条取自 `skills/diagram-design/references/type-*.md`，不臆造。
3. 输出 `data` 里出现 `null` 的字段表示"证据里没有"，必须保留，不许填推测值。

用法
----
    python diagram_map.py --evidence evidence.json --out out/diagrams
    python diagram_map.py --evidence evidence.json --out out/diagrams --diagram all --repo .
    python diagram_map.py --matrix          # 只看 54 型能力矩阵

    # external 型补齐了外部输入后出图（模板见 examples/external-inputs/）
    python diagram_map.py --evidence evidence.json --out out/diagrams \\
        --diagram flowchart,state,org-chart --inputs examples/external-inputs
    python diagram_map.py --check-inputs    # 自检模板：字段齐全、sample 覆盖契约属性
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

SCHEMA_VERSION = "diagram-map-1"
EXTERNAL_INPUT_SCHEMA = "external-input-1"

# 技能根目录按脚本位置推导，不写死任何机器路径，保证换机器/换用户可直接复用。
SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INPUTS_DIR = os.path.join(SKILL_ROOT, "examples", "external-inputs")
EXTERNAL_TEMPLATE_REL = "examples/external-inputs"

# ---------------------------------------------------------------- 图型规格表
# attrs 为契约中出现的 data-* 属性名（逐条自 type-*.md 提取，去重保序）。
TYPE_SPECS = {
    "architecture": dict(
        cn="架构图", support="derived", deriv="architecture", max_nodes=12,
        source="nodes + relationships",
        attrs=["data-node-id", "data-parent", "data-kind", "data-role", "data-scope-id",
               "data-scope-kind", "data-flow", "data-from", "data-to", "data-target",
               "data-grammar", "data-peering"]),
    "architecture-delta": dict(
        cn="架构变更图", support="external", deriv=None, max_nodes=12,
        source="需要两次快照（before/after evidence）",
        attrs=["data-object-id", "data-change", "data-status", "data-signature", "data-snapshot",
               "data-grid", "data-diagram", "data-role", "data-kind", "data-from", "data-to",
               "data-target"],
        needs=["两份 evidence（旧版/新版）", "变更语义（added/removed/changed）审批口径"]),
    "axonometric-plan": dict(
        cn="轴测平面图", support="external", deriv=None, max_nodes=12,
        source="需要建筑/机位平面坐标",
        attrs=["data-axo-plan", "data-room", "data-plate", "data-box", "data-name", "data-origin",
               "data-rect", "data-z", "data-h", "data-kind", "data-focal", "data-motion-item",
               "data-at", "data-step", "data-t", "data-role"],
        needs=["房间/机位的二维坐标与层高", "焦点对象"]),
    "bar": dict(cn="柱状图", support="partial", deriv="treemap", max_nodes=12,
                source="目录 LOC / 符号数 / 依赖数", attrs=[],
                needs=["明确度量口径（LOC、符号数、入度或出度）"]),
    "data-flow": dict(
        cn="数据流图", support="derived", deriv="data-flow", max_nodes=12,
        source="relationships（import 方向）",
        attrs=["data-flow", "data-type", "data-quality"]),
    "db-schema": dict(cn="数据库模式图", support="external", deriv=None, max_nodes=12,
                      source="需要 DDL/迁移文件", attrs=[],
                      needs=["建表/迁移 SQL 或 ORM 模型定义"]),
    "dependency": dict(
        cn="依赖图", support="derived", deriv="dependency", max_nodes=9,
        source="relationships + 入度/出度",
        attrs=["data-from", "data-to", "data-ranks", "data-name", "data-series", "data-value",
               "data-size", "data-span"]),
    "deployment": dict(cn="部署图", support="external", deriv=None, max_nodes=12,
                       source="需要环境与主机清单", attrs=[],
                       needs=["运行环境/主机/容器清单", "网络与端口拓扑"]),
    "dp-integration": dict(cn="数据平台集成图", support="external", deriv=None, max_nodes=12,
                           source="需要平台组件清单", attrs=[], needs=["平台组件与集成链路清单"]),
    "dp-security-matrix": dict(cn="数据平台安全矩阵", support="external", deriv=None, max_nodes=12,
                               source="需要权限矩阵", attrs=["data-flow"], needs=["角色 × 资源权限矩阵"]),
    "er": dict(cn="ER 图", support="external", deriv=None, max_nodes=12,
               source="需要实体关系定义", attrs=[], needs=["实体、主键、外键定义（DDL 或 ORM）"]),
    "event-modeling": dict(
        cn="事件建模图", support="external", deriv=None, max_nodes=12,
        source="需要业务事件与聚合定义",
        attrs=["data-event-id", "data-event-kind", "data-event-rel", "data-event-stage",
               "data-stage-order", "data-diagram-role", "data-diagram-type", "data-from", "data-to"],
        needs=["业务事件流（command/event/aggregate/view）"]),
    "exploded": dict(
        cn="爆炸视图", support="external", deriv=None, max_nodes=12,
        source="需要零件层级与爆炸方向",
        attrs=["data-exploded", "data-part", "data-level", "data-name", "data-origin", "data-rect",
               "data-z", "data-closed-z", "data-gap", "data-kind", "data-focal", "data-motion-item",
               "data-step", "data-t", "data-role"],
        needs=["零件层级与装配关系", "爆炸距离与方向"]),
    "fishbone": dict(cn="鱼骨图", support="external", deriv=None, max_nodes=12,
                     source="需要因果归因清单", attrs=[], needs=["问题与原因分类（人工归因）"]),
    "flowchart": dict(cn="流程图", support="external", deriv=None, max_nodes=12,
                      source="需要决策逻辑", attrs=[],
                      needs=["决策点与分支条件（代码里只有 import 图，没有业务流程）"]),
    "gantt": dict(cn="甘特图", support="external", deriv=None, max_nodes=12,
                  source="需要任务排期", attrs=[], needs=["任务清单、起止日期、里程碑"]),
    "git-graph": dict(
        cn="提交图", support="derived", deriv="git-graph", max_nodes=40,
        source="git log",
        attrs=["data-commit", "data-column", "data-lane", "data-tag", "data-from", "data-to",
               "data-y", "data-q1", "data-ranks", "data-series", "data-size", "data-span",
               "data-value", "data-kind"]),
    "heatmap": dict(
        cn="热力图", support="derived", deriv="heatmap", max_nodes=40,
        source="目录 × 语言 文件数",
        attrs=["data-row", "data-col", "data-value", "data-focal"]),
    "high-level": dict(cn="高层视图", support="derived", deriv="high-level", max_nodes=12,
                       source="顶层目录聚合", attrs=[]),
    "it-state": dict(cn="IT 状态图", support="external", deriv=None, max_nodes=12,
                     source="需要运行时健康数据", attrs=["data-platform"],
                     needs=["主机/服务的运行指标与健康状态"]),
    "journey": dict(cn="用户旅程图", support="external", deriv=None, max_nodes=12,
                    source="需要用户行为数据", attrs=["data-flow"],
                    needs=["用户阶段、行为、情绪与触点"]),
    "kanban": dict(cn="看板", support="external", deriv=None, max_nodes=12,
                   source="需要任务状态", attrs=[], needs=["任务卡片与其状态列"]),
    "layers": dict(cn="分层图", support="derived", deriv="layers", max_nodes=12,
                   source="路径深度 + 目录", attrs=[]),
    "line": dict(
        cn="折线图", support="partial", deriv="heatmap", max_nodes=12,
        source="按目录聚合的度量序列",
        attrs=["data-axis", "data-baseline", "data-bin", "data-bins", "data-end", "data-from",
               "data-index", "data-layer", "data-period", "data-ranks", "data-ridge", "data-role",
               "data-scaled", "data-series", "data-state", "data-tick", "data-to", "data-total",
               "data-values"],
        needs=["时间序列（本技能只能给静态快照，时间维度需多次 capture）"]),
    "loop": dict(cn="闭环图", support="external", deriv=None, max_nodes=12,
                 source="需要反馈回路语义", attrs=[], needs=["回路环节与反馈条件"]),
    "medallion": dict(cn="数据湖分层图", support="external", deriv=None, max_nodes=12,
                      source="需要数据分层定义", attrs=["data-flow", "data-storage"],
                      needs=["bronze/silver/gold 等分层与存储位置"]),
    "nested": dict(cn="嵌套图", support="derived", deriv="nested", max_nodes=12,
                   source="目录树", attrs=[]),
    "org-chart": dict(cn="组织架构图", support="external", deriv=None, max_nodes=12,
                      source="需要人员数据", attrs=[], needs=["人员与汇报关系"]),
    "packet-structure": dict(
        cn="报文结构图", support="external", deriv=None, max_nodes=12,
        source="需要协议字段定义",
        attrs=["data-packet-axis", "data-packet-baseline", "data-packet-field", "data-packet-row",
               "data-packet-row-label", "data-packet-label", "data-packet-source",
               "data-packet-source-label", "data-bit-offset", "data-bit-width", "data-bit-boundary",
               "data-field-name", "data-diagram-type"],
        needs=["报文/协议字段与其位宽定义"]),
    "polar": dict(
        cn="极坐标图", support="partial", deriv="heatmap", max_nodes=12,
        source="多维度得分",
        attrs=["data-polar-chart", "data-polar-ring", "data-polar-spoke", "data-polar-ray",
               "data-polar-marker", "data-polar-rule", "data-polar-background"],
        needs=["多维度评分口径"]),
    "procedure-chart": dict(
        cn="流程规程图", support="external", deriv=None, max_nodes=12,
        source="需要行政流程细节",
        attrs=["data-proc-step", "data-proc-kind", "data-proc-role", "data-proc-artifact",
               "data-proc-track", "data-proc-column", "data-proc-column-id", "data-proc-column-label",
               "data-proc-connector", "data-proc-connector-id", "data-proc-label",
               "data-proc-label-for", "data-proc-symbol", "data-proc-legend", "data-proc-source",
               "data-proc-target-artifact", "data-proc-trace-id", "data-proc-trace-of",
               "data-proc-copies", "data-proc-disposition", "data-proc-distance-m",
               "data-proc-elapsed-min", "data-proc-illustrative", "data-proc-at", "data-block-id",
               "data-block-name", "data-block-parent", "data-diagram", "data-role", "data-from",
               "data-to"],
        needs=["流程步骤、承办角色、表单文书、时限与距离"]),
    "process": dict(cn="过程图", support="partial", deriv="data-flow", max_nodes=12,
                    source="import 方向（过程语义需人工确认）",
                    attrs=["data-flow", "data-type", "data-quality"],
                    needs=["过程边界与输入输出语义"]),
    "pyramid": dict(cn="金字塔图", support="external", deriv=None, max_nodes=12,
                    source="需要层级语义", attrs=[], needs=["层级含义与各层条目"]),
    "quadrant": dict(cn="四象限图", support="partial", deriv="dependency", max_nodes=9,
                     source="入度/出度可作两轴", attrs=[],
                     needs=["两个评价轴的业务含义"]),
    "radar": dict(cn="雷达图", support="partial", deriv="heatmap", max_nodes=12,
                  source="多维度量", attrs=[], needs=["维度口径"]),
    "requirement-traceability": dict(
        cn="需求可追溯图", support="external", deriv=None, max_nodes=6,
        source="需要需求条目（trace_to_svg.py 专责渲染）",
        attrs=["data-trace-id", "data-trace-kind", "data-trace-row", "data-trace-rel",
               "data-trace-from", "data-trace-to", "data-trace-source", "data-trace-missing"],
        needs=["需求/设计/测试条目", "条目到源码的行区间"]),
    "sankey": dict(cn="桑基图", support="external", deriv=None, max_nodes=12,
                   source="需要流量数据", attrs=[], needs=["流量与流向数值"]),
    "sbgn": dict(
        cn="生物过程图", support="external", deriv=None, max_nodes=12,
        source="需要生物实体与过程",
        attrs=["data-compartment", "data-entity-id", "data-process-id", "data-kind", "data-role",
               "data-from", "data-to", "data-diagram"],
        needs=["实体/过程/隔室定义"]),
    "scatter": dict(
        cn="散点图", support="partial", deriv="dependency", max_nodes=40,
        source="模块坐标（x=出度, y=入度, value=LOC）",
        attrs=["data-x", "data-y", "data-value", "data-series", "data-outlier", "data-q1",
               "data-q2", "data-q3", "data-ranks", "data-scaled", "data-tick", "data-name",
               "data-role", "data-whi", "data-wlo"],
        needs=["两个可解释的度量轴（当前给的是度数与 LOC）"]),
    "schedule-network": dict(
        cn="进度网络图", support="external", deriv=None, max_nodes=9,
        source="需要工期与依赖",
        attrs=["data-task-id", "data-task-name", "data-duration", "data-rank", "data-critical",
               "data-project-duration", "data-schedule-field", "data-schedule-link",
               "data-schedule-origin", "data-schedule-summary", "data-time-unit",
               "data-diagram-role", "data-diagram-type", "data-from", "data-to"],
        needs=["任务工期（ES/EF/LS/LF 需要工期数据）"]),
    "sequence": dict(cn="时序图", support="partial", deriv="data-flow", max_nodes=12,
                     source="模块间依赖方向（消息顺序需运行时数据）", attrs=[],
                     needs=["消息先后顺序（需 trace 或日志）"]),
    "service-blueprint": dict(
        cn="服务蓝图", support="external", deriv=None, max_nodes=12,
        source="需要前端/后台触点分层",
        attrs=["data-layer", "data-stage", "data-name", "data-focal", "data-role"],
        needs=["用户行为、前台触点、后台流程、支撑系统四层内容"]),
    "state": dict(cn="状态机", support="external", deriv=None, max_nodes=12,
                  source="需要状态与迁移条件", attrs=[],
                  needs=["状态枚举与迁移条件（代码里的枚举不足以证明迁移）"]),
    "steps": dict(
        cn="步骤图", support="partial", deriv="layers", max_nodes=12,
        source="按路径深度的层级步骤",
        attrs=["data-step", "data-index", "data-focal", "data-role"],
        needs=["步骤的业务含义与顺序"]),
    "story-map": dict(cn="故事地图", support="external", deriv=None, max_nodes=12,
                      source="需要用户故事", attrs=[], needs=["用户活动/任务/故事条目"]),
    "swimlane": dict(cn="泳道图", support="external", deriv=None, max_nodes=12,
                     source="需要角色与流程", attrs=[], needs=["角色划分与各角色步骤"]),
    "timeline": dict(cn="时间轴", support="partial", deriv="git-graph", max_nodes=12,
                     source="git 提交时间", attrs=[],
                     needs=["里程碑语义（提交时间不等于业务里程碑）"]),
    "tree": dict(cn="树图", support="derived", deriv="tree", max_nodes=12,
                 source="单父依赖或目录归属", attrs=[]),
    "treemap": dict(
        cn="矩形树图", support="derived", deriv="treemap", max_nodes=12,
        source="目录树 + LOC",
        attrs=["data-amount", "data-segment", "data-share", "data-value", "data-series",
               "data-size", "data-bins", "data-column", "data-ranks", "data-role"]),
    "uml-class": dict(cn="UML 类图", support="partial", deriv="uml-class", max_nodes=12,
                      source="符号 kind=class/interface + 模块依赖",
                      attrs=[],
                      needs=["成员可见性与方法签名（cst-lite 只到符号级）"]),
    "unit-grid": dict(
        cn="单元格子图", support="external", deriv=None, max_nodes=12,
        source="需要完成度数据",
        attrs=["data-unit-grid", "data-unit-cell", "data-unit-index", "data-unit-count",
               "data-unit-filled", "data-unit-total", "data-unit-percent", "data-unit-columns",
               "data-unit-rows"],
        needs=["每格对应实体的完成/占用状态"]),
    "venn": dict(cn="韦恩图", support="external", deriv=None, max_nodes=12,
                 source="需要集合成员关系", attrs=[], needs=["集合定义与交集成员"]),
    "wardley": dict(cn="Wardley 地图", support="external", deriv=None, max_nodes=12,
                    source="需要业务价值与演化阶段", attrs=[], needs=["组件价值链位置与演化阶段"]),
    "waterfall": dict(
        cn="瀑布图", support="partial", deriv="waterfall", max_nodes=12,
        source="按语言 LOC 增减（需 --baseline 旧 evidence）",
        attrs=["data-carry", "data-name", "data-value", "data-role"],
        needs=["旧版本 evidence.json（--baseline）"]),
}


# ---------------------------------------------------------------- 图事实抽取
def load_evidence(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def graph_facts(doc: dict) -> dict:
    nodes = {n["id"]: n for n in doc.get("nodes", [])}
    edges = [(e["from"], e["to"], e.get("confidence")) for e in doc.get("relationships", [])
             if e.get("to") in nodes]
    fan_in = {nid: 0 for nid in nodes}
    fan_out = {nid: 0 for nid in nodes}
    adj = {nid: [] for nid in nodes}
    radj = {nid: [] for nid in nodes}
    for a, b, _ in edges:
        fan_out[a] += 1
        fan_in[b] += 1
        adj[a].append(b)
        radj[b].append(a)
    return {"nodes": nodes, "edges": edges, "fan_in": fan_in, "fan_out": fan_out,
            "adj": adj, "radj": radj}


def ranks_of(facts: dict) -> dict:
    """0 = 入度为 0 的入口层，向下递增；成环节点留在其可达深度。"""
    depth = {}
    queue = [n for n in facts["nodes"] if facts["fan_in"][n] == 0]
    for n in queue:
        depth[n] = 0
    i = 0
    while i < len(queue):
        cur = queue[i]
        i += 1
        for nxt in facts["adj"][cur]:
            nd = depth[cur] + 1
            if nxt not in depth or depth[nxt] < nd:
                depth[nxt] = nd
                queue.append(nxt)
    for n in facts["nodes"]:
        depth.setdefault(n, 0)
    return depth


def cycles_of(facts: dict, limit: int = 3) -> list:
    seen, cycles = set(), []
    color = {n: 0 for n in facts["nodes"]}

    def dfs(n, stack):
        if len(cycles) >= limit:
            return
        color[n] = 1
        stack.append(n)
        for nxt in facts["adj"][n]:
            if color.get(nxt) == 1:
                key = tuple(sorted(stack[stack.index(nxt):]))
                if key not in seen:
                    seen.add(key)
                    cycles.append(list(stack[stack.index(nxt):]) + [nxt])
            elif color.get(nxt) == 0:
                dfs(nxt, stack)
        stack.pop()
        color[n] = 2

    for n in facts["nodes"]:
        if color[n] == 0:
            dfs(n, [])
    return cycles


def top_nodes(facts: dict, limit: int) -> list:
    def weight(nid):
        return (facts["fan_in"][nid] + facts["fan_out"][nid], facts["nodes"][nid].get("loc", 0))
    return sorted(facts["nodes"], key=lambda n: (-weight(n)[0], -weight(n)[1], n))[:limit]


def keep_edges(facts: dict, ids) -> list:
    ids = set(ids)
    return [(a, b, c) for a, b, c in facts["edges"] if a in ids and b in ids]


def _evidence_ref(doc: dict) -> dict:
    repo = doc.get("repository", {})
    return {"repository": repo.get("url") or repo.get("root") or "local",
            "rev": repo.get("rev"), "captured_at": repo.get("captured_at"),
            "working_tree_dirty_lines": repo.get("working_tree_dirty_lines"),
            "totals": doc.get("totals", {})}


# ---------------------------------------------------------------- 各图型派生
def derive_dependency(ctx) -> dict:
    facts = ctx["facts"]
    ids = top_nodes(facts, TYPE_SPECS["dependency"]["max_nodes"])
    ranks = ranks_of(facts)
    edges = keep_edges(facts, ids)
    dropped = len(facts["nodes"]) - len(ids)
    cycles = [c for c in cycles_of(facts) if all(x in ids for x in c)]
    return {
        "data": {
            "nodes": [{"data-name": nid, "data-from": nid, "data-value": facts["nodes"][nid].get("loc", 0),
                       "data-size": facts["nodes"][nid].get("symbol_count", 0),
                       "label": facts["nodes"][nid].get("label"), "language": facts["nodes"][nid].get("language"),
                       "data-ranks": ranks[nid], "fan_in": facts["fan_in"][nid],
                       "fan_out": facts["fan_out"][nid], "role": "leaf" if facts["fan_out"][nid] == 0 else "internal"}
                      for nid in ids],
            "edges": [{"data-from": a, "data-to": b, "data-span": abs(ranks[a] - ranks[b]),
                       "confidence": c} for a, b, c in edges],
            "cycles": cycles,
        },
        "unknowns": ([{"reason": "budget", "detail": f"{dropped} 个节点超出 9 节点预算，已折叠"}] if dropped else [])
                    + ([{"reason": "cycle-present", "detail": "存在环，可标 1 条回边"}] if cycles else []),
    }


def derive_architecture(ctx) -> dict:
    facts = ctx["facts"]
    ids = top_nodes(facts, TYPE_SPECS["architecture"]["max_nodes"])
    scopes = {}
    for nid in ids:
        top = nid.split(".")[0] if "." in nid else "(root)"
        scopes.setdefault(top, []).append(nid)
    return {"data": {
        "scopes": [{"data-scope-id": s, "data-scope-kind": "directory",
                    "label": s, "node_count": len(v)} for s, v in scopes.items()],
        "nodes": [{"data-node-id": nid, "data-parent": nid.split(".")[0] if "." in nid else "(root)",
                   "data-kind": "module", "data-role": "internal",
                   "label": facts["nodes"][nid].get("label"),
                   "language": facts["nodes"][nid].get("language"),
                   "adapter": facts["nodes"][nid].get("adapter")} for nid in ids],
        "edges": [{"data-from": a, "data-to": b, "data-flow": "imports"} for a, b, _ in keep_edges(facts, ids)],
    }, "unknowns": []}


def derive_layers(ctx) -> dict:
    facts = ctx["facts"]
    layers = {}
    for nid, node in facts["nodes"].items():
        for src in node.get("sources", []):
            depth = src["path"].count("/")
            layers.setdefault(depth, []).append(nid)
            break
    return {"data": {"layers": [{"depth": d, "nodes": sorted(set(v))} for d, v in sorted(layers.items())]},
            "unknowns": []}


def derive_tree(ctx) -> dict:
    facts = ctx["facts"]
    ids = top_nodes(facts, TYPE_SPECS["tree"]["max_nodes"])
    parent = {}
    multi = []
    for nid in ids:
        ps = [p for p in facts["radj"][nid] if p in ids]
        if len(ps) > 1:
            multi.append(nid)
        parent[nid] = ps[0] if ps else None
    if multi or cycles_of(facts):
        return {"data": None,
                "unknowns": [{"reason": "not-a-tree",
                              "detail": f"{len(multi)} 个节点有多父，或图中存在环——按契约应改用 dependency 图"}]}
    roots = [n for n, p in parent.items() if p is None]
    return {"data": {"roots": roots,
                     "nodes": [{"id": n, "parent": parent[n], "label": facts["nodes"][n].get("label")} for n in ids]},
            "unknowns": []}


def derive_high_level(ctx) -> dict:
    facts = ctx["facts"]
    groups = {}
    for nid, node in facts["nodes"].items():
        key = nid.split(".")[0] if "." in nid else "(root)"
        g = groups.setdefault(key, {"nodes": 0, "loc": 0, "languages": set(), "symbols": 0})
        g["nodes"] += 1
        g["loc"] += node.get("loc", 0)
        g["symbols"] += node.get("symbol_count", 0)
        if node.get("language"):
            g["languages"].add(node["language"])
    edges = set()
    for a, b, _ in facts["edges"]:
        ga = a.split(".")[0] if "." in a else "(root)"
        gb = b.split(".")[0] if "." in b else "(root)"
        if ga != gb:
            edges.add((ga, gb))
    return {"data": {
        "groups": [{"name": k, "nodes": v["nodes"], "loc": v["loc"], "symbols": v["symbols"],
                    "languages": sorted(v["languages"])} for k, v in groups.items()],
        "edges": [{"from": a, "to": b} for a, b in sorted(edges)],
    }, "unknowns": []}


def derive_treemap(ctx) -> dict:
    facts = ctx["facts"]
    total = sum(n.get("loc", 0) for n in facts["nodes"].values()) or 1
    groups = {}
    for nid, node in facts["nodes"].items():
        key = nid.split(".")[0] if "." in nid else "(root)"
        groups[key] = groups.get(key, 0) + node.get("loc", 0)
    segs = sorted(groups.items(), key=lambda kv: -kv[1])
    return {"data": {"total_loc": total,
                     "segments": [{"data-segment": k, "data-amount": v,
                                   "data-share": round(v / total, 4),
                                   "data-value": v} for k, v in segs]},
            "unknowns": []}


def derive_nested(ctx) -> dict:
    facts = ctx["facts"]
    tree = {}
    for nid, node in facts["nodes"].items():
        parts = nid.split(".")
        cur = tree
        for p in parts:
            cur = cur.setdefault(p, {})
        cur["__loc__"] = node.get("loc", 0)
        cur["__id__"] = nid
    def walk(d, name=None):
        kids = {k: v for k, v in d.items() if not k.startswith("__")}
        return {"name": name, "loc": d.get("__loc__", 0), "module": d.get("__id__"),
                "children": [walk(v, k) for k, v in sorted(kids.items())]}
    return {"data": walk(tree), "unknowns": []}


def derive_uml_class(ctx) -> dict:
    facts = ctx["facts"]
    classes = []
    for nid, node in facts["nodes"].items():
        if len(classes) >= TYPE_SPECS["uml-class"]["max_nodes"]:
            break
        members = [s for s in node.get("symbols", []) if s.get("kind") in ("class", "interface")]
        if members:
            classes.append({"module": nid, "data-name": node.get("label"),
                            "language": node.get("language"),
                            "types": [{"name": s["name"], "kind": s["kind"],
                                       "start_line": s["start_line"], "end_line": s["end_line"]}
                                      for s in members]})
    ids = [c["module"] for c in classes]
    return {"data": {"classes": classes,
                     "edges": [{"data-from": a, "data-to": b} for a, b, _ in keep_edges(facts, ids)]},
            "unknowns": ([{"reason": "no-visibility", "detail": "cst-lite 不解析成员可见性与方法签名"}]
                         if classes else [{"reason": "no-class-symbols", "detail": "仓库内未识别到 class/interface 符号"}])}


def derive_data_flow(ctx) -> dict:
    facts = ctx["facts"]
    ids = top_nodes(facts, TYPE_SPECS["data-flow"]["max_nodes"])
    return {"data": {
        "nodes": [{"data-flow": "module", "data-type": facts["nodes"][n].get("language"),
                   "label": facts["nodes"][n].get("label"), "id": n} for n in ids],
        "edges": [{"data-from": a, "data-to": b, "data-type": "import", "data-quality": "verified"}
                  for a, b, _ in keep_edges(facts, ids)],
    }, "unknowns": [{"reason": "no-payload", "detail": "import 边不等于数据载荷，data-type 只到模块粒度"}]}


def derive_heatmap(ctx) -> dict:
    facts = ctx["facts"]
    rows, cols = {}, set()
    for nid, node in facts["nodes"].items():
        lang = node.get("language") or "unknown"
        cols.add(lang)
        for src in node.get("sources", []):
            top = src["path"].split("/")[0] if "/" in src["path"] else "(root)"
            rows.setdefault(top, {}).setdefault(lang, 0)
            rows[top][lang] += 1
            break
    cells = [{"data-row": r, "data-col": c, "data-value": v}
             for r, m in sorted(rows.items()) for c, v in sorted(m.items())]
    return {"data": {"rows": sorted(rows), "cols": sorted(cols), "cells": cells}, "unknowns": []}


def derive_git_graph(ctx) -> dict:
    repo = ctx.get("repo")
    if not repo or not os.path.isdir(repo):
        return {"data": None, "unknowns": [{"reason": "no-repo", "detail": "未提供 --repo，无法读取 git log"}]}
    try:
        out = subprocess.run(["git", "-C", repo, "log", "--pretty=format:%H|%h|%ct|%s", "-n", "40"],
                             capture_output=True, text=True, encoding="utf-8", timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"data": None, "unknowns": [{"reason": "git-unavailable", "detail": str(exc)[:120]}]}
    if out.returncode != 0:
        return {"data": None, "unknowns": [{"reason": "no-git", "detail": (out.stderr or "not a git repo").strip()[:120]}]}
    commits = []
    for i, line in enumerate([l for l in out.stdout.splitlines() if l.strip()]):
        parts = line.split("|", 3)
        if len(parts) < 4:
            continue
        commits.append({"data-commit": parts[1], "full": parts[0], "data-y": i,
                        "data-lane": 0, "data-column": 0, "ts": int(parts[2]), "subject": parts[3][:72]})
    return {"data": {"commits": commits, "order": "newest-first"},
            "unknowns": [{"reason": "lane-simplified", "detail": "提交图按单轨时间轴输出，未做拓扑分道"}]}


def loc_by_language(doc: dict) -> dict:
    agg = {}
    for n in doc.get("nodes", []):
        lang = n.get("language") or "unknown"
        agg[lang] = agg.get(lang, 0) + int(n.get("loc") or 0)
    return agg


def derive_waterfall(ctx) -> dict:
    """两份 evidence 做差：按语言聚 LOC，给出 start / delta / end 的桥接步骤。"""
    doc, base = ctx["doc"], ctx.get("baseline")
    if not base:
        return {"data": None,
                "unknowns": [{"reason": "needs-baseline",
                              "detail": "瀑布图需要两份 evidence 做差（--baseline 指向旧 evidence.json）"}]}
    cur, old = loc_by_language(doc), loc_by_language(base)
    langs = sorted(set(cur) | set(old), key=lambda k: (-abs(cur.get(k, 0) - old.get(k, 0)), k))
    steps = []
    for lang in langs[:TYPE_SPECS["waterfall"]["max_nodes"]]:
        before, after = old.get(lang, 0), cur.get(lang, 0)
        delta = after - before
        steps.append({"data-label": lang, "data-start": before, "data-delta": delta,
                      "data-end": after, "data-kind": "increase" if delta > 0 else ("decrease" if delta < 0 else "flat")})
    total_before = sum(old.values())
    total_after = sum(cur.values())
    data = {"steps": steps, "order": "desc",
            "totals": {"loc_before": total_before, "loc_after": total_after,
                       "loc_delta": total_after - total_before,
                       "nodes_before": len(base.get("nodes", [])),
                       "nodes_after": len(doc.get("nodes", [])),
                       "relationships_before": len(base.get("relationships", [])),
                       "relationships_after": len(doc.get("relationships", []))}}
    unknowns = []
    if len(langs) > len(steps):
        unknowns.append({"reason": "budget", "detail": f"{len(langs) - len(steps)} 个语言维度超出 12 步预算，已截断"})
    if total_after == total_before and not any(s["data-delta"] for s in steps):
        unknowns.append({"reason": "no-delta", "detail": "两份证据无差异，桥接步骤全为 0"})
    return {"data": data, "unknowns": unknowns}


DERIVERS = {
    "dependency": derive_dependency,
    "architecture": derive_architecture,
    "layers": derive_layers,
    "tree": derive_tree,
    "high-level": derive_high_level,
    "treemap": derive_treemap,
    "nested": derive_nested,
    "uml-class": derive_uml_class,
    "data-flow": derive_data_flow,
    "heatmap": derive_heatmap,
    "git-graph": derive_git_graph,
    "waterfall": derive_waterfall,
}


# ---------------------------------------------------------------- 外部输入模板
def template_rel_path(dtype: str) -> str:
    """模板在技能内的相对路径（交付说明里只用相对路径，不泄露本机绝对路径）。"""
    return f"{EXTERNAL_TEMPLATE_REL}/{dtype}.json"


def _collect_keys(node, bucket: set) -> set:
    if isinstance(node, dict):
        for k, v in node.items():
            bucket.add(k)
            _collect_keys(v, bucket)
    elif isinstance(node, list):
        for v in node:
            _collect_keys(v, bucket)
    return bucket


def data_keys(data) -> set:
    """递归收集 data 块里出现过的全部键名，用于核对契约 data-* 覆盖。"""
    return _collect_keys(data, set())


def load_external_input(inputs_dir: str | None, dtype: str):
    """读取 <inputs_dir>/<type>.json。返回 (template, path, skip_reason)。

    模板不存在 → (None, None, None)，按缺口处理；
    schema_version 不认识 → (None, None, 原因)，同样按缺口处理，不拿未知格式出图；
    格式不合法（非 JSON / diagram 与文件名不符 / 缺 sample）直接抛 ValueError——
    这些是填错而非版本差异，宁可直接报错，也不许把半成品当数据出图。
    """
    if not inputs_dir:
        return None, None, None
    path = os.path.join(inputs_dir, f"{dtype}.json")
    if not os.path.isfile(path):
        return None, None, None
    with open(path, encoding="utf-8") as fh:
        try:
            tpl = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{os.path.basename(path)} 不是合法 JSON：{exc}") from exc
    if not isinstance(tpl, dict):
        raise ValueError(f"{os.path.basename(path)} 顶层必须是对象")
    got = tpl.get("diagram")
    if got != dtype:
        raise ValueError(f"{os.path.basename(path)} 的 diagram 字段是 {got!r}，与文件名 {dtype!r} 不一致")
    if tpl.get("support") != "external":
        raise ValueError(f"{os.path.basename(path)} 的 support 必须是 'external'，实际 {tpl.get('support')!r}")
    if tpl.get("schema_version") != EXTERNAL_INPUT_SCHEMA:
        return None, None, f"schema_version={tpl.get('schema_version')!r}"
    if not isinstance(tpl.get("sample"), dict) or not tpl["sample"]:
        raise ValueError(f"{os.path.basename(path)} 缺 sample，或 sample 不是非空对象")
    return tpl, path, None


def template_problems(dtype: str, tpl: dict) -> list:
    """自检一份模板：自描述字段是否齐全、needs 是否与规格表一致。"""
    problems = []
    spec = TYPE_SPECS[dtype]
    for key in ("schema_version", "diagram", "cn", "support", "needs", "fields", "sample"):
        if key not in tpl:
            problems.append(f"{dtype}: 缺自描述字段 {key}")
    if tpl.get("schema_version") != EXTERNAL_INPUT_SCHEMA:
        problems.append(f"{dtype}: schema_version 应为 {EXTERNAL_INPUT_SCHEMA}，实际 {tpl.get('schema_version')!r}")
    fields = tpl.get("fields") or []
    if not isinstance(fields, list) or not fields:
        problems.append(f"{dtype}: fields 必须是非空数组")
        fields = []
    for i, fd in enumerate(fields):
        if not isinstance(fd, dict):
            problems.append(f"{dtype}: fields[{i}] 不是对象")
            continue
        for sub in ("name", "type", "meaning"):
            if not (fd.get(sub) or "").strip():
                problems.append(f"{dtype}: fields[{i}] 缺 {sub}")
    need_spec = list(spec.get("needs", []))
    need_tpl = list(tpl.get("needs") or [])
    if need_tpl != need_spec:
        problems.append(f"{dtype}: needs 与规格表不一致（模板 {need_tpl} / 规格 {need_spec}）")
    return problems


def template_coverage(tpl: dict, spec: dict) -> dict:
    keys = data_keys(tpl.get("sample"))
    attrs = list(spec.get("attrs", []))
    return {"attrs": len(attrs),
            "covered": len([a for a in attrs if a in keys]),
            "missing_attrs": [a for a in attrs if a not in keys]}


def check_inputs(inputs_dir: str) -> dict:
    """一次性自检 32 个 external 模板，返回结构化报告（供 --check-inputs 打印）。"""
    external = [n for n, s in TYPE_SPECS.items() if s["support"] == "external"]
    rows, problems = [], []
    for dtype in external:
        spec = TYPE_SPECS[dtype]
        try:
            tpl, path, skip = load_external_input(inputs_dir, dtype)
        except ValueError as exc:
            problems.append(str(exc))
            continue
        if tpl is None:
            if skip:
                problems.append(f"{dtype}: 模板 {dtype}.json 的 {skip} 不受支持"
                                f"（应为 {EXTERNAL_INPUT_SCHEMA}）")
            else:
                problems.append(f"{dtype}: 缺模板 {dtype}.json")
            continue
        problems += template_problems(dtype, tpl)
        cov = template_coverage(tpl, spec)
        if cov["missing_attrs"]:
            problems.append(f"{dtype}: sample 未覆盖契约属性 {cov['missing_attrs']}")
        rows.append({"diagram": dtype, "template": template_rel_path(dtype),
                     "fields": len(tpl.get("fields") or []),
                     "attrs": cov["attrs"], "covered": cov["covered"],
                     "sample_keys": len(data_keys(tpl.get("sample")))})
    stray = []
    if os.path.isdir(inputs_dir):
        for name in sorted(os.listdir(inputs_dir)):
            if not name.endswith(".json"):
                continue
            stem = name[:-5]
            if stem not in TYPE_SPECS or TYPE_SPECS[stem]["support"] != "external":
                stray.append(name)
    if stray:
        problems.append(f"目录内有多余模板（非 external 图型）：{stray}")
    return {"ok": not problems, "dir": inputs_dir, "external_types": len(external),
            "templates": len(rows),
            "attrs_total": sum(r["attrs"] for r in rows),
            "attrs_covered": sum(r["covered"] for r in rows),
            "fields_total": sum(r["fields"] for r in rows),
            "rows": rows, "problems": problems}


# ---------------------------------------------------------------- 输出
def map_one(doc: dict, dtype: str, repo: str | None, baseline: dict | None = None,
            inputs_dir: str | None = None) -> dict:
    spec = TYPE_SPECS[dtype]
    payload = {
        "schema_version": SCHEMA_VERSION,
        "diagram": dtype,
        "cn": spec["cn"],
        "support": spec["support"],
        "evidence_source": spec["source"],
        "data_attributes": spec.get("attrs", []),
        "max_nodes": spec.get("max_nodes"),
        "source_evidence": _evidence_ref(doc),
        "data": None,
        "missing_inputs": spec.get("needs", []),
        "unknowns": [],
    }
    if spec["support"] == "external":
        tpl, tpl_path, skip = load_external_input(inputs_dir, dtype)
        if tpl is None:
            payload["unknowns"] = [{"reason": "needs-evidence-outside-code",
                                    "detail": "该图型的核心输入不在代码证据里，本技能只声明缺口，不生成图形"}]
            payload["external_input"] = {
                "provided": False,
                "template_rel": template_rel_path(dtype),
                "searched_dir": os.path.basename(os.path.abspath(inputs_dir)) if inputs_dir else None,
                "hint": "按例模板补齐 fields 后放到 --inputs 目录，同一次命令即可出图"}
            if skip:
                payload["unknowns"].append(
                    {"reason": "external-input-schema-mismatch",
                     "detail": f"模板 {template_rel_path(dtype)} 的 {skip} 不受支持，"
                               f"请按 {EXTERNAL_INPUT_SCHEMA} 重填后再出图"})
                payload["external_input"]["skipped_reason"] = skip
            return payload
        cov = template_coverage(tpl, spec)
        payload["data"] = tpl["sample"]
        payload["unknowns"] = ([{"reason": "template-attr-gap",
                                 "detail": f"模板 sample 未覆盖契约属性 {cov['missing_attrs']}，"
                                           "渲染前需补齐"}]
                               if cov["missing_attrs"] else [])
        payload["external_input"] = {
            "provided": True,
            "source": "user-supplied-external-input",
            "schema_version": tpl.get("schema_version"),
            "template_rel": template_rel_path(dtype),
            "fields": [f.get("name") for f in (tpl.get("fields") or [])],
            "needs_supplied": list(tpl.get("needs") or []),
            "attrs_covered": cov["covered"],
            "attrs_total": cov["attrs"],
            "note": "data 来自外部输入模板的 sample，不含代码证据断言；图上的代码断言仍须走 capture/check"}
        return payload
    fn = DERIVERS.get(spec.get("deriv") or "")
    if fn is None:
        payload["unknowns"] = [{"reason": "no-deriver", "detail": f"{dtype} 暂无可派生的渲染数据"}]
        return payload
    ctx = {"doc": doc, "facts": graph_facts(doc), "repo": repo, "baseline": baseline}
    got = fn(ctx)
    payload["data"] = got["data"]
    payload["unknowns"] = got["unknowns"]
    if got["data"] is None:
        payload["support"] = "blocked"
    return payload


def matrix_rows() -> list:
    counts = {"derived": 0, "partial": 0, "external": 0}
    rows = []
    for name, spec in TYPE_SPECS.items():
        counts[spec["support"]] += 1
        rows.append((name, spec["cn"], spec["support"], spec["source"],
                     len(spec.get("attrs", [])), spec.get("max_nodes") or "-",
                     "；".join(spec.get("needs", [])) or "-"))
    return rows, counts


def write_matrix_doc(path: str) -> str:
    """把规格表落成 references/diagram-matrix.md，保证文档与代码同源。"""
    rows, counts = matrix_rows()
    lines = [
        "# 54 图型能力矩阵",
        "",
        "diagram-design 的 54 种图型契约与 `live_evidence.py` 证据之间的映射现状。",
        "本文件由 `scripts/diagram_map.py --write-doc` 从规格表生成，**与代码同源**；改代码后重跑生成，不要手改表格。",
        "",
        "## 三档支持度",
        "",
        "| support | 含义 | 数量 |",
        "|---|---|---|",
        f"| `derived` | 完全由 evidence 派生，`diagram_map.py` 直接产出该型所需 `data-*` 块 | {counts['derived']} |",
        f"| `partial` | 主体结构可派生，补齐 `missing_inputs` 后才能合规渲染 | {counts['partial']} |",
        f"| `external` | 核心输入不在代码里（人员、时间、业务语义、协议字段）。默认只声明缺口；按本表最后一列模板补齐外部输入后，`--inputs DIR` 即可出图 | {counts['external']} |",
        "",
        "## external 型怎么出图",
        "",
        "1. 打开该型的模板 `examples/external-inputs/<type>.json`，读 `fields`（每个字段的含义与类型）与 `sample`（可直接出图的最小示例）。",
        "2. 把 `sample` 换成本项目的真实数据，`fields` / `needs` 保持不变，文件仍以图型名命名。",
        "3. `python scripts/diagram_map.py --evidence evidence.json --out out/types --diagram <type> --inputs <你放模板的目录>`。",
        "4. 产物里的 `external_input.provided=true` 表示 data 来自外部输入；`unknowns` 为空才代表该型数据齐全。",
        "5. 不给模板、或用 `--diagram all` 而该型无模板时，仍然只返回 `needs-evidence-outside-code` 缺口，不会静默造图。",
        "",
        "自检全部模板：`python scripts/diagram_map.py --check-inputs`。",
        "",
        "## 全表",
        "",
        "| diagram | 中文 | support | 契约 data-* 属性数 | 节点上限 | 证据来源 | 缺失输入 | 外部输入模板 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, cn, sup, src, na, mx, needs in rows:
        tpl = f"`{template_rel_path(name)}`" if sup == "external" else "-"
        lines.append(f"| `{name}` | {cn} | `{sup}` | {na} | {mx} | {src} | {needs} | {tpl} |")
    lines += [
        "",
        "## 重新生成",
        "",
        "```bash",
        "python scripts/diagram_map.py --write-doc references/diagram-matrix.md",
        "```",
        "",
        f"统计：共 {len(rows)} 型，derived {counts['derived']} / partial {counts['partial']} / external {counts['external']}。",
        "",
    ]
    body = "\n".join(lines)
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="evidence → diagram-design 图型映射")
    ap.add_argument("--evidence")
    ap.add_argument("--out")
    ap.add_argument("--diagram", default="all")
    ap.add_argument("--repo", default=None)
    ap.add_argument("--baseline", default=None, help="旧 evidence.json，供 waterfall 做差")
    ap.add_argument("--inputs", default=None, metavar="DIR",
                    help="外部输入模板目录（按 <图型名>.json 匹配）；命中则用 sample 出图，"
                         "未命中仍只声明缺口")
    ap.add_argument("--check-inputs", nargs="?", const=DEFAULT_INPUTS_DIR, default=None,
                    metavar="DIR", help=f"自检外部输入模板（默认 {EXTERNAL_TEMPLATE_REL}）")
    ap.add_argument("--write-doc", default=None, metavar="PATH",
                    help="把规格表写成 references/diagram-matrix.md 同源文档")
    ap.add_argument("--matrix", action="store_true")
    args = ap.parse_args(argv)

    if args.check_inputs is not None:
        report = check_inputs(args.check_inputs)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1

    if args.write_doc:
        path = write_matrix_doc(args.write_doc)
        print(json.dumps({"ok": True, "doc": path, "types": len(TYPE_SPECS)}, ensure_ascii=False))
        return 0

    if args.matrix or not args.evidence:
        rows, counts = matrix_rows()
        width = max(len(r[0]) for r in rows)
        print(f'{"diagram".ljust(width)}  {"中文".ljust(12)} support   attrs  max  source')
        for name, cn, sup, src, na, mx, needs in rows:
            print(f'{name.ljust(width)}  {cn.ljust(12)} {sup:<9} {na:>5}  {str(mx):>3}  {src}')
        print(f'\ntotal {len(rows)} | derived {counts["derived"]} | partial {counts["partial"]} | external {counts["external"]}')
        if not args.evidence:
            return 0

    doc = load_evidence(args.evidence)
    baseline = load_evidence(args.baseline) if args.baseline else None
    wanted = list(TYPE_SPECS) if args.diagram == "all" else [d.strip() for d in args.diagram.split(",") if d.strip()]
    bad = [d for d in wanted if d not in TYPE_SPECS]
    if bad:
        print(json.dumps({"ok": False, "error": f"unknown diagram type: {bad}"}, ensure_ascii=False))
        return 2
    os.makedirs(args.out, exist_ok=True)
    summary = {}
    for dtype in wanted:
        payload = map_one(doc, dtype, args.repo, baseline, inputs_dir=args.inputs)
        summary[dtype] = {"support": payload["support"],
                          "attrs": len(payload["data_attributes"]),
                          "unknowns": len(payload["unknowns"]),
                          "has_data": payload["data"] is not None,
                          "external_input": (payload.get("external_input") or {}).get("provided", None)}
        with open(os.path.join(args.out, f"{dtype}.json"), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    rows, counts = matrix_rows()
    with open(os.path.join(args.out, "_matrix.json"), "w", encoding="utf-8") as fh:
        json.dump({"schema_version": SCHEMA_VERSION, "total": len(rows), "counts": counts,
                   "types": [{"diagram": r[0], "cn": r[1], "support": r[2], "source": r[3],
                              "attrs": r[4], "max_nodes": r[5], "missing_inputs": r[6]} for r in rows],
                   "generated": summary}, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"ok": True, "out": args.out, "types": len(wanted),
                      "with_data": sum(1 for v in summary.values() if v["has_data"]),
                      "external_input_used": sum(1 for v in summary.values() if v["external_input"]),
                      "counts": counts}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
