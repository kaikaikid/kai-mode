import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
spec = importlib.util.spec_from_file_location(
    "scan_long_running",
    os.path.join(os.path.dirname(__file__), "..", "scripts", "scan_long_running.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)


def test_minimal_repo_reports_missing(tmp_path):
    root = str(tmp_path)
    _write(root, "AGENTS.md", "# 规矩\n")
    rows = {r["item"]: r["status"] for r in mod.scan(root)}
    assert rows["1 项目说明"] == "已检出"
    assert rows["8 CI"] == "未检出"
    assert rows["7 Stop 钩子"] == "未检出"
    assert rows["5 云端环境"] == "不适用"


def test_configured_repo_reports_present(tmp_path):
    root = str(tmp_path)
    _write(root, "CLAUDE.md", "# 入口\n")
    _write(root, ".claude/settings.json", json.dumps({  # canon:allow-host 测试夹具铺宿主配置面
        "permissions": {"defaultMode": "auto", "deny": ["Bash(git push:*)"]},
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "true"}]}],
                  "PreToolUse": [{"matcher": "Bash", "hooks": []}]},
        "sandbox": {"enabled": True},
    }))
    _write(root, ".github/workflows/ci.yml", "name: ci\n")
    _write(root, "scripts/doctor.py", "print(1)\n")
    rows = {r["item"]: r["status"] for r in mod.scan(root)}
    assert rows["2 自动模式"] == "已检出"
    assert rows["3 拒绝规则"] == "已检出"
    assert rows["4 沙箱"] == "已检出"
    assert rows["6 验收检查"] == "已检出"
    assert rows["7 Stop 钩子"] == "已检出"
    assert rows["8 CI"] == "已检出"
    assert rows["10 Projects"] == "已检出"
