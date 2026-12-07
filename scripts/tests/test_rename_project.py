"""rename-project.py 的分类与收尾口径（ADR-0049 W0/D9）。

守的是「改名不是全仓替换」这条结论本身：
  ① 外部库标识（bank-binding）不许本批改——改了就是断链；文案示例（doc-example）
     自 2026-12-05 拍板起放开可改（票 20261205-01），但放行范围不外溢到其他 class；
  ② 派生件里的这一类（bank-binding-projection）同样不许改——它是正本的逐字投影，
     单独改会让派生件与正本不一致，重生成也消不掉；
  ③ 票号不计入命中行数（与 data_face 的 count 口径一致）；
  ④ apply 收尾只清本批真改过的登记，HOLD 类留着，banks 保持 pending（库本体没迁）。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "rename-project.py"


def _fake_scripts(root: Path) -> None:
    """apply 会回调这两个脚本：给最小替身，rc=0，避免测例依赖真仓。"""
    d = root / "scripts"
    d.mkdir(parents=True, exist_ok=True)
    (d / "export-role-registry.py").write_text("print('regened')\n", encoding="utf-8")
    (d / "doctor.py").write_text(
        "import json; print(json.dumps({'problems': []}))\n", encoding="utf-8")


def _make_repo(tmp: Path, face: list[dict], banks: dict | None = None) -> Path:
    root = tmp
    (root / "roles" / "registry" / "profile-registry").mkdir(parents=True, exist_ok=True)
    (root / "manifests").mkdir(parents=True, exist_ok=True)
    (root / "roles" / "memory-bindings.json").write_text(
        json.dumps({"banks": {"kai-vass": "项目库"}, "shared_read": ["kai-mode", "kai-vass"]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "roles" / "registry" / "profile-registry" / "v1.json").write_text(
        json.dumps({"roles": [{"memory": {"shared_read": ["kai-mode", "kai-vass"]}}]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "roles" / "memory-bank-policy.md").write_text(
        "项目库 `kai-mode` / `kai-vass`\n", encoding="utf-8")
    aliases = {
        "schema": "kai-project-aliases/1",
        "canonical": "kai-studio",
        "projects": [{
            "canonical": "kai-studio",
            "legacy": ["kai-vass-v2", "kai-vass"],
            "banks": banks if banks is not None else {
                "kai-vass": {"target": "kai-studio", "state": "pending",
                             "blocked_by": "Hindsight 没启动"}},
            "data_face": face,
        }],
    }
    (root / "manifests" / "project-aliases.json").write_text(
        json.dumps(aliases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _fake_scripts(root)
    return root


def _run(root: Path, *args: str) -> tuple[int, dict]:
    rc = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args],
                        capture_output=True, text=True, encoding="utf-8")
    try:
        data = json.loads(rc.stdout)
    except json.JSONDecodeError:
        data = {"raw": rc.stdout, "stderr": rc.stderr}
    return rc.returncode, data


FULL_FACE = [
    {"file": "roles/memory-bindings.json", "count": 1, "class": "bank-binding"},
    {"file": "roles/registry/profile-registry/v1.json", "count": 1,
     "class": "ticket-prefix+bank-binding-projection"},
    {"file": "roles/memory-bank-policy.md", "count": 1, "class": "doc-example"},
]


HOLD_ONLY_FACE = [
    {"file": "roles/memory-bindings.json", "count": 1, "class": "bank-binding"},
    {"file": "roles/registry/profile-registry/v1.json", "count": 1,
     "class": "ticket-prefix+bank-binding-projection"},
]


def test_bank_binding_held_doc_example_released(tmp_path):
    root = _make_repo(tmp_path, FULL_FACE)
    rc, rep = _run(root)
    assert rc == 0
    actions = {f["file"]: f["action"] for f in rep["files"]}
    assert actions["roles/memory-bindings.json"].startswith("hold")
    # 2026-12-05 拍板：doc-example 放开可改
    assert actions["roles/memory-bank-policy.md"] == "rewrite"


def test_derived_bank_projection_is_held_not_regenerated(tmp_path):
    root = _make_repo(tmp_path, FULL_FACE)
    rc, rep = _run(root)
    reg = next(f for f in rep["files"]
               if f["file"] == "roles/registry/profile-registry/v1.json")
    assert rc == 0
    assert reg["derived"] is True
    # 关键：不能落到「重生成就好」的 skip 上——正本不改，重生成也消不掉
    assert reg["action"].startswith("hold")


def test_hold_only_repo_reports_conclusion_and_touches_nothing(tmp_path):
    root = _make_repo(tmp_path, HOLD_ONLY_FACE)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    rc, rep = _run(root)
    after = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert rc == 0
    assert "无可改项" in rep["conclusion"]
    assert before == after, "dry-run 不许写盘"


def test_plain_project_binding_is_rewritten(tmp_path):
    face = [{"file": "roles/memory-bindings.json", "count": 1, "class": "project-binding"}]
    root = _make_repo(tmp_path, face)
    rc, rep = _run(root)
    item = rep["files"][0]
    assert rc == 0
    assert item["action"] == "rewrite"
    assert not item.get("conclusion")
    # dry-run 不写盘，但文本能被算出新值
    assert (root / "roles" / "memory-bindings.json").read_text(
        encoding="utf-8").find("kai-vass") > 0


def test_tickets_not_counted_as_hit_lines(tmp_path):
    face = [{"file": "roles/memory-bindings.json", "count": 1, "class": "project-binding"}]
    root = _make_repo(tmp_path, face)
    p = root / "roles" / "memory-bindings.json"
    p.write_text('{"a": "kai-vass", "b": "kai-vass#2011 后端切源"}\n', encoding="utf-8")
    rc, rep = _run(root)
    item = rep["files"][0]
    assert rc == 0
    assert item["tickets_kept"] == 1
    assert item["hits_lines"] == 1, "票号行不算命中行"


def test_apply_keeps_hold_entries_and_banks_pending(tmp_path):
    root = _make_repo(tmp_path, FULL_FACE)
    rc, rep = _run(root, "--apply")
    assert rc == 0, rep
    aliases = json.loads((root / "manifests" / "project-aliases.json").read_text(encoding="utf-8"))
    entry = aliases["projects"][0]
    kept = {e["file"] for e in entry["data_face"]}
    assert "roles/memory-bindings.json" in kept
    # doc-example 已放开：改完就该出账，不留登记
    assert "roles/memory-bank-policy.md" not in kept
    assert "kai-vass" not in (root / "roles" / "memory-bank-policy.md").read_text(
        encoding="utf-8")
    bank = entry["banks"]["kai-vass"]
    assert bank["state"] == "pending", "库本体没迁，banks 不许标 done"
    assert bank["source_state"] == "done"
    assert "done_on" not in bank


def test_history_doc_and_fixture_are_exempt_by_path(tmp_path):
    """历史记录与测试夹具按路径口径豁免：不逐行改历史文本，也不进改动清单。"""
    root = _make_repo(tmp_path, FULL_FACE)
    (root / "docs" / "adr").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "adr" / "9999-sample.md").write_text(
        "旧名 kai-vass 出处注记\n", encoding="utf-8")
    (root / "scripts" / "tests").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "tests" / "test_decoupling_gate.py").write_text(
        'LEGACY = "kai-vass"\n', encoding="utf-8")
    rc, rep = _run(root)
    assert rc == 0 and not rep["problems"]
    by_class = rep["remaining"]["by_class"]
    assert by_class["history-doc"]["lines"] == 1
    assert not by_class["history-doc"]["alterable"], "history-doc 是豁免类"
    assert by_class["fixture"]["lines"] == 1
    assert not by_class["fixture"]["alterable"], "fixture 是豁免类"
    assert "docs/adr/9999-sample.md" not in {f["file"] for f in rep["files"]}


def test_case_insensitive_hits_are_classified(tmp_path):
    """大小写不能当遮羞布：大写写法同样算命中，归类口径与解耦扫描面一致。"""
    root = _make_repo(tmp_path, FULL_FACE)
    (root / "roles" / "memory-bank-policy.md").write_text(
        "项目库 `KAI-VASS`\n", encoding="utf-8")
    (root / "docs" / "adr").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "adr" / "9999-upper.md").write_text(
        "历史 KAI-VASS 写法\n", encoding="utf-8")
    rc, rep = _run(root)
    assert rc == 0
    actions = {f["file"]: f["action"] for f in rep["files"]}
    assert actions["roles/memory-bank-policy.md"] == "rewrite", "可改类的大写写法要能改"
    assert rep["remaining"]["by_class"]["history-doc"]["lines"] == 1
