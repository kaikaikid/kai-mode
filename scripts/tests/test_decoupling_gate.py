# -*- coding: utf-8 -*-
"""doctor 第 14 项 decoupling-gate（解耦门）：残留必红、白名单不报、模板 slug 必红、干净仓绿。"""

import json

from test_doctor import detail_of, make_repo, run_doctor, status_of

GATE = "decoupling-gate"


def write_aliases(root, *, legacy=("kai-vass",), face=None, canonical="kai-studio"):
    """把别名表写成指定形态；face 给定时作为 data_face 登记项。"""
    payload = {
        "schema": "kai-project-aliases/1",
        "canonical": canonical,
        "projects": [{"canonical": canonical, "legacy": list(legacy),
                      "banks": {}, "data_face": face or []}],
    }
    (root / "manifests").mkdir(exist_ok=True)
    (root / "manifests" / "project-aliases.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_residue_file_turns_gate_red_and_lists_position(tmp_path):
    """①假文件带硬路径残留 ⇒ 门红，且按「文件:行号:模式」点名、给修法。"""
    root = make_repo(tmp_path)
    (root / "core" / "skills" / "alpha").mkdir(parents=True)
    (root / "core" / "skills" / "alpha" / "notes.md").write_text(
        "第一行干净。\n读取 .ai/router.md 的登记面，主树在 kai-vass。\n", encoding="utf-8")
    # legacy 名来自别名表（ADR-0049 D9），且没在 data_face 登记 ⇒ 红点要逐处点名到行。
    # 断言里的 core/skills/alpha/notes.md 是上面在 tmp_path 临时仓里铺的夹具路径，
    # 不是本仓真实目录（本仓正本只住 skills/），这里验的是「点名格式」不是「目录存在」。
    write_aliases(root)
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, GATE) == "fail"
    detail = detail_of(data, GATE)
    assert "core/skills/alpha/notes.md:2:.ai/router" in detail
    assert "core/skills/alpha/notes.md:2:kai-vass" in detail
    assert "修法" in detail and "kai-mode.project.json" in detail  # 指到配置实例


def test_whitelist_dirs_do_not_report(tmp_path):
    """②白名单目录里的残留不报：插件技能内层的 _superseded/ 归档不算正本。"""
    root = make_repo(tmp_path)
    write_aliases(root)
    sup = root / "core" / "skills" / "alpha" / "_superseded"
    sup.mkdir(parents=True)
    (sup / "old.md").write_text("旧稿残留 kai-vass 主树。\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "ok"
    assert rc == 0


def test_schema3_template_reviving_tiers_is_red(tmp_path):
    """③a schema 4 模板把六档字段写回来 ⇒ 红，文案点名已退役（ADR-0008 D3）。"""
    root = make_repo(tmp_path)
    tpl = {
        "schema": 4,
        "models": {
            "agents": {"worker": {"model": None}},
            "tiers": ["R", "C", "P", "V", "G", "W"],
            "default": "C",
            "roles": {"code": {"tier": "C"}},
        },
    }
    (root / "templates").mkdir()
    (root / "templates" / "kai-mode.project.json").write_text(
        json.dumps(tpl, ensure_ascii=False), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, GATE) == "fail"
    detail = detail_of(data, GATE)
    assert "models.tiers 已退役" in detail and "ADR-0008" in detail
    assert "models.default 已退役" in detail and "models.roles 已退役" in detail


def test_schema3_template_with_model_name_is_red(tmp_path):
    """③b 模板把模型写死（非 null）⇒ 红：框架不写死模型，值归用户实例。"""
    root = make_repo(tmp_path)
    tpl = {"schema": 4, "models": {"agents": {"worker": {"model": "group/tier-code-xhigh"}}}}
    (root / "templates").mkdir()
    (root / "templates" / "kai-mode.project.json").write_text(
        json.dumps(tpl, ensure_ascii=False), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, GATE) == "fail"
    detail = detail_of(data, GATE)
    assert "只许 null" in detail and "group/" in detail


def test_schema3_template_metadata_junk_key_is_red(tmp_path):
    """③c agents.<人格> 里塞回 tier/spawn 之类 ⇒ 红（只许 model）。"""
    root = make_repo(tmp_path)
    tpl = {"schema": 4, "models": {"agents": {"worker": {"model": None, "tier": "C"}}}}
    (root / "templates").mkdir()
    (root / "templates" / "kai-mode.project.json").write_text(
        json.dumps(tpl, ensure_ascii=False), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, GATE) == "fail"
    assert "多余键 tier" in detail_of(data, GATE)


def test_clean_repo_gate_is_green(tmp_path):
    """④干净仓 ⇒ 门绿，整仓也绿。"""
    root = make_repo(tmp_path)
    (root / "core").mkdir()
    rc, data = run_doctor(root)
    assert data["ok"] is True
    assert rc == 0
    assert status_of(data, GATE) == "ok"
    assert "0 命中" in detail_of(data, GATE)


def test_template_config_path_values_are_not_flagged(tmp_path):
    """配置模板本体是项目差异层载体：audit_dir 的 .ai/scope 采样值是硬路径的合法新家（ADR-0004 D2），不报。"""
    root = make_repo(tmp_path)
    (root / "templates").mkdir()
    (root / "templates" / "kai-mode.project.json").write_text(json.dumps({
        "schema": 4,
        "paths": {"audit_dir": ".ai/scope/audit"},
        "models": {"agents": {"worker": {"model": None}}},
    }, ensure_ascii=False), encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "ok"
    assert rc == 0


def test_template_schema2_skips_models_subcheck(tmp_path):
    """schema 2 兼容期模板：models 子检查不适用（不红），其余五种模式照扫。"""
    root = make_repo(tmp_path)
    (root / "templates").mkdir()
    (root / "templates" / "kai-mode.project.json").write_text(
        json.dumps({"schema": 2, "day_tables": ".ai/day-tables"}, ensure_ascii=False), encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "ok"
    assert "schema=2" in detail_of(data, GATE)


def test_legacy_name_in_unregistered_file_is_red(tmp_path):
    """⑤别名桥：legacy 名命中一份没登记在 data_face 的文件 ⇒ 红，点名该文件。"""
    root = make_repo(tmp_path)
    write_aliases(root)
    (root / "core").mkdir(exist_ok=True)
    (root / "core" / "stray.md").write_text("主树 kai-vass 的旧口径。\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    detail = detail_of(data, GATE)
    assert "core/stray.md" in detail
    assert "未登记" in detail


def test_registered_legacy_hits_pass(tmp_path):
    """⑥登记齐、条数对得上 ⇒ 绿：豁免有出处，不是哑豁免。"""
    root = make_repo(tmp_path)
    (root / "core").mkdir(exist_ok=True)
    (root / "core" / "bindings.json").write_text('{"bank": "kai-vass"}\n', encoding="utf-8")
    write_aliases(root, face=[{"file": "core/bindings.json", "count": 1,
                               "class": "bank-binding", "reason": "外部库名，改字面量等于断链"}])
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "ok", detail_of(data, GATE)
    assert "逐条对上" in detail_of(data, GATE)


def test_zombie_exemption_is_red(tmp_path):
    """⑦登记了却一处都没命中（僵尸豁免）⇒ 红：豁免表会腐，腐了就成掩盖。"""
    root = make_repo(tmp_path)
    (root / "core").mkdir(exist_ok=True)
    (root / "core" / "bindings.json").write_text('{"bank": "kai-mode"}\n', encoding="utf-8")
    write_aliases(root, face=[{"file": "core/bindings.json", "count": 3,
                               "class": "bank-binding", "reason": "已不存在的命中"}])
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    assert "僵尸豁免" in detail_of(data, GATE)


def test_alias_table_absent_leaves_gate_on_static_scan(tmp_path):
    """⑧表整个不在：解耦门只做静态扫描并在读数里注明「由 project-aliases 判据兜」，不自己判红。"""
    root = make_repo(tmp_path)
    (root / "core" / "skills" / "alpha").mkdir(parents=True)  # 有扫描面才不是 skip
    (root / "manifests" / "project-aliases.json").rename(
        root / "manifests" / "project-aliases.json.moved")
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "ok"
    assert "project-aliases 判据兜" in detail_of(data, GATE)
    assert status_of(data, "project-aliases") == "fail"

def test_ticket_prefix_alone_is_exempt(tmp_path):
    """⑨只留票号（旧名#数字）⇒ 绿：票号是既成事实不可重编，属结构自证豁免，不靠 data_face 挂着。"""
    root = make_repo(tmp_path)
    (root / "core").mkdir(exist_ok=True)
    (root / "core" / "board.md").write_text(
        "- kai-vass#2011 后端切源\n- kai-vass#2012 只读桥\n", encoding="utf-8")
    write_aliases(root)  # 刻意不给 data_face 登记
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "ok", detail_of(data, GATE)
    assert "0 处" in detail_of(data, GATE) or "legacy 名 0 处" in detail_of(data, GATE)


def test_ticket_exempt_but_plain_name_still_red(tmp_path):
    """⑩同一行票号放过、非票号的旧名照红：豁免只认 `旧名#数字`，不许拿票号当挡箭牌偷留旧名。"""
    root = make_repo(tmp_path)
    (root / "core").mkdir(exist_ok=True)
    (root / "core" / "board.md").write_text(
        "- kai-vass#2011 票号（放过）\n- 主树还在 kai-vass（该改）\n", encoding="utf-8")
    write_aliases(root)
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    detail = detail_of(data, GATE)
    assert "core/board.md:2:kai-vass" in detail
    assert "core/board.md:1:kai-vass" not in detail
