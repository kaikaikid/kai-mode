"""rename-project.py 的分类与收尾口径（ADR-0049 W0/D9）。

守的是「改名不是全仓替换」这条结论本身：
  ① 外部库标识（bank-binding）与文案示例（doc-example）不许本批改——改了就是断链；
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
    (root / "roles" / "registry" / "role-registry").mkdir(parents=True, exist_ok=True)
    (root / "manifests").mkdir(parents=True, exist_ok=True)
    (root / "roles" / "memory-bindings.json").write_text(
        json.dumps({"banks": {"kai-vass": "项目库"}, "shared_read": ["kai-mode", "kai-vass"]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "roles" / "registry" / "role-registry" / "v1.json").write_text(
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
    {"file": "roles/registry/role-registry/v1.json", "count": 1,
     "class": "ticket-prefix+bank-binding-projection"},
    {"file": "roles/memory-bank-policy.md", "count": 1, "class": "doc-example"},
]


def test_bank_binding_and_doc_example_are_held(tmp_path):
    root = _make_repo(tmp_path, FULL_FACE)
    rc, rep = _run(root)
    assert rc == 0
    actions = {f["file"]: f["action"] for f in rep["files"]}
    assert actions["roles/memory-bindings.json"].startswith("hold")
    assert actions["roles/memory-bank-policy.md"].startswith("hold")


def test_derived_bank_projection_is_held_not_regenerated(tmp_path):
    root = _make_repo(tmp_path, FULL_FACE)
    rc, rep = _run(root)
    reg = next(f for f in rep["files"]
               if f["file"] == "roles/registry/role-registry/v1.json")
    assert rc == 0
    assert reg["derived"] is True
    # 关键：不能落到「重生成就好」的 skip 上——正本不改，重生成也消不掉
    assert reg["action"].startswith("hold")


def test_hold_only_repo_reports_conclusion_and_touches_nothing(tmp_path):
    root = _make_repo(tmp_path, FULL_FACE)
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
    assert "roles/memory-bank-policy.md" in kept
    bank = entry["banks"]["kai-vass"]
    assert bank["state"] == "pending", "库本体没迁，banks 不许标 done"
    assert bank["source_state"] == "done"
    assert "done_on" not in bank
