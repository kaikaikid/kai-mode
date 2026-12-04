# -*- coding: utf-8 -*-
"""doctor 项 project-aliases（ADR-0049 D9 项目别名桥）：合规表绿、缺表红、pending 缺阻塞红、
banks 目标解析不到红、data_face 指向缺件红、理由空红、schema 错红。"""
import json

from test_doctor import detail_of, make_repo, run_doctor, status_of

GATE = "project-aliases"


def write_aliases(root, *, schema="kai-project-aliases/1", canonical="new-proj",
                  legacy=("old-proj",), banks=None, face=None, raw=None):
    """往假仓写一份别名表；raw 给定则原样写入（造非法结构用）。"""
    (root / "manifests").mkdir(exist_ok=True)
    if raw is not None:
        payload = raw
    else:
        payload = {"schema": schema, "canonical": canonical,
                   "projects": [{"canonical": canonical, "legacy": list(legacy),
                                 "banks": banks if banks is not None else {},
                                 "data_face": face if face is not None else []}]}
    (root / "manifests" / "project-aliases.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_minimal_alias_table_is_green(tmp_path):
    root = make_repo(tmp_path)
    write_aliases(root)
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "ok", detail_of(data, GATE)
    assert "legacy 名 1 个" in detail_of(data, GATE)


def test_missing_alias_table_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "manifests" / "project-aliases.json").rename(
        root / "manifests" / "project-aliases.json.moved")  # 造「表不在」，不删文件
    rc, data = run_doctor(root)
    assert rc == 1 and status_of(data, GATE) == "fail"
    assert "不存在" in detail_of(data, GATE)


def test_bad_schema_is_red(tmp_path):
    root = make_repo(tmp_path)
    write_aliases(root, schema="kai-project-aliases/0")
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    assert "kai-project-aliases/1" in detail_of(data, GATE)


def test_pending_without_blocked_by_is_red(tmp_path):
    root = make_repo(tmp_path)
    write_aliases(root, banks={"old-proj": {"target": "new-proj", "state": "pending", "blocked_by": "  "}})
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    assert "blocked_by" in detail_of(data, GATE)


def test_bank_target_not_resolvable_is_red(tmp_path):
    root = make_repo(tmp_path)
    write_aliases(root, banks={"old-proj": {"target": "ghost-proj", "state": "done"}})
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    assert "对不上任何 canonical" in detail_of(data, GATE)


def test_face_file_missing_is_red(tmp_path):
    root = make_repo(tmp_path)
    write_aliases(root, face=[{"file": "roles/nowhere.md", "count": 1,
                               "class": "doc-example", "reason": "举例"}])
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    assert "在仓里不存在" in detail_of(data, GATE)


def test_face_without_reason_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "roles").mkdir()
    (root / "roles" / "bindings.json").write_text('{"a": 1}\n', encoding="utf-8")
    write_aliases(root, face=[{"file": "roles/bindings.json", "count": 1,
                               "class": "bank-binding", "reason": ""}])
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    assert "必写理由" in detail_of(data, GATE)


def test_face_count_must_be_positive(tmp_path):
    root = make_repo(tmp_path)
    (root / "roles").mkdir()
    (root / "roles" / "bindings.json").write_text('{"a": 1}\n', encoding="utf-8")
    write_aliases(root, face=[{"file": "roles/bindings.json", "count": 0,
                               "class": "bank-binding", "reason": "库名不是路径"}])
    rc, data = run_doctor(root)
    assert status_of(data, GATE) == "fail"
    assert "正整数" in detail_of(data, GATE)
