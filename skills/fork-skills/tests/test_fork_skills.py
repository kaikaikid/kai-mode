import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
CHECK = SKILL_DIR / "scripts" / "check-skill.py"
FORK_CHECK = SKILL_DIR / "scripts" / "fork_registry_check.py"
DRIFT_CHECK = SKILL_DIR / "scripts" / "check_upstream_drift.py"


def run(script, *args):
    return subprocess.run([sys.executable, str(script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def _fixture_repo(tmp: Path) -> Path:
    """最小假仓：source.md 四件齐 + 四处登记齐，供 fork 登记校验的正例。"""
    skill = tmp / "skills" / "demo-fork"
    (skill / "references").mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: demo-fork\n---\n", encoding="utf-8")
    (skill / "references" / "source.md").write_text(
        "# 源技能指针\n\n| 上游 repo+路径 | mattpocock/skills skills/productivity/demo |\n"
        "| 基线 commit | 1fffdf0c54d934d4cde43044cdf7477ec5284dfd |\n"
        "| 基线 hash | 8ff635bf4b371d9dc663738bcc936e9e145aff913295e04064828db77d788ae2 |\n"
        "## 差异表\n上游与本仓无差异。\n"
        "## 对账命令\n`python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill demo-fork`\n",
        encoding="utf-8",
    )
    (tmp / "registry.json").write_text(
        json.dumps({"skills": [{"name": "demo-fork"}]}, ensure_ascii=False), encoding="utf-8")
    cap_dir = tmp / "manifests"
    cap_dir.mkdir(exist_ok=True)
    (cap_dir / "capability-registry.json").write_text(
        json.dumps({"capabilities": [{"id": "skill.demo-fork", "path": "skills/demo-fork/SKILL.md"}]},
                   ensure_ascii=False), encoding="utf-8")
    docs = tmp / "docs"
    gov = docs / "governance" / "registry"
    gov.mkdir(parents=True)
    (gov / "skills.json").write_text(json.dumps([{"id": "demo-fork"}], ensure_ascii=False), encoding="utf-8")
    (docs / "method-pointers.md").write_text(
        "# 方法指针\n\n## 五、本仓自有件\n\n| `demo-fork` | 演示件 |\n", encoding="utf-8")
    return tmp


class ForkSkillCases(unittest.TestCase):
    def test_check_skill_green_on_real_repo(self):
        p = run(CHECK, SKILL_DIR)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("红 0", p.stdout)

    def test_fork_registry_check_positive_and_negative(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _fixture_repo(Path(td))
            p = run(FORK_CHECK, "--repo", repo, "--skill", "demo-fork")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("11/11 PASS", p.stdout)
            bad = run(FORK_CHECK, "--repo", repo, "--skill", "definitely-not-a-fork")
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertIn("[RED]", bad.stdout)

    def test_drift_report_read_baseline_and_never_writes(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _fixture_repo(Path(td))
            source = repo / "skills" / "demo-fork" / "references" / "source.md"
            before_tree = {p.relative_to(repo): p.read_bytes() for p in repo.rglob("*") if p.is_file()}
            p = run(DRIFT_CHECK, "--repo", repo, "--skill", "demo-fork", "--report-only")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("基线", p.stdout)
            self.assertTrue("建议选项卡" in p.stdout or "基线缺失" in p.stdout)
            self.assertIn("并入上游改动", p.stdout)
            self.assertEqual({p.relative_to(repo): p.read_bytes() for p in repo.rglob("*") if p.is_file()}, before_tree)
            source.write_text("# 源技能指针\n缺基线\n", encoding="utf-8")
            q = run(DRIFT_CHECK, "--repo", repo, "--skill", "demo-fork", "--report-only")
            self.assertEqual(q.returncode, 1)
            self.assertIn("基线缺失，无法对账", q.stdout)


if __name__ == "__main__":
    unittest.main()
