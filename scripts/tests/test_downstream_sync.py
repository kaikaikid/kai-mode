#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提交级下游同步的护栏（团长指令 2026-12-08：每次提交都通过钩子＋脚本同步全部下游）。

钉四件事：
① 不阻塞：任何一步失败，同步脚本退出码仍是 0，且后面的步骤照跑。
② 不递归：带 KAI_SYNC_NO_SYNC=1 的提交不再触发第二次同步；空提交不同步。
③ 钩子源随仓版本化且安装器幂等：装两次结果相同，别家的钩子不覆盖只备份。
④ 下游清单只有一个家（scripts/downstream-sync.py 的 steps/ARGS），钩子只转调脚本。
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "scripts"


def load(filename: str):
    spec = importlib.util.spec_from_file_location(filename.replace(".", "_"), SCRIPTS / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.setdefault("KAI_SYNC_NO_SYNC", "1")
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)


def fake_repo(tmp_path: Path) -> Path:
    r = tmp_path / "proj"
    r.mkdir()
    git("init", "-q", cwd=r)
    git("config", "user.email", "t@example.com", cwd=r)
    git("config", "user.name", "t", cwd=r)
    (r / "a.txt").write_text("base\n", encoding="utf-8")
    git("add", "a.txt", cwd=r)
    git("commit", "-qm", "base", cwd=r)
    return r


def quiet(ds, tmp_path: Path, monkeypatch, root: Path | None = None) -> Path:
    log = tmp_path / "logs" / "downstream-sync.log"
    monkeypatch.setattr(ds, "ROOT", str(root or tmp_path))
    monkeypatch.setattr(ds, "LOG", str(log))
    monkeypatch.setattr(ds, "ALIGN_STATE", str(tmp_path / "logs" / "sync-alignment.json"))
    monkeypatch.delenv(ds.NO_SYNC_ENV, raising=False)
    monkeypatch.delenv(ds.SKIP_ENV, raising=False)
    return log


# ── ① 不阻塞 ────────────────────────────────────────────────────────────────
def test_main_returns_zero_even_when_every_step_fails(tmp_path, monkeypatch):
    ds = load("downstream-sync.py")
    log = quiet(ds, tmp_path, monkeypatch)
    names = ["a", "b", "c", "d"]
    monkeypatch.setattr(ds, "steps", lambda: [(n, str(tmp_path / "nope" / f"{n}.py")) for n in names])
    monkeypatch.setattr(ds, "ARGS", {n: [] for n in names})
    assert ds.main() == 0
    text = log.read_text(encoding="utf-8")
    assert text.count(" SKIP missing ") == 4, text
    assert "red=4" in text, text


def test_a_failing_step_does_not_stop_the_steps_after_it(tmp_path, monkeypatch):
    """第 2 步真失败（下游脚本自己抛异常退出），第 3、4 步照跑。
    不替换 run：要验的正是真 run 里「失败不外抛、不中断」这层保护。"""
    ds = load("downstream-sync.py")
    log = quiet(ds, tmp_path, monkeypatch)
    names = ["gen-host-manifests", "magpie-sync", "build-skills-zh", "render-openbot"]
    for n in names:
        body = "raise SystemExit(3)\n" if n == "magpie-sync" else "print('ok')\n"
        (tmp_path / f"{n}.py").write_text(body, encoding="utf-8")
    monkeypatch.setattr(ds, "steps", lambda: [(n, str(tmp_path / f"{n}.py")) for n in names])
    monkeypatch.setattr(ds, "ARGS", {n: [] for n in names})
    monkeypatch.setattr(ds, "run", _git_only(ds.run, "a.txt"))
    assert ds.main() == 0
    text = log.read_text(encoding="utf-8")
    assert "magpie-sync rc=3" in text, f"第 2 步的失败要如实记下来：{text}"
    assert "gen-host-manifests rc=0" in text, text
    assert "build-skills-zh rc=0" in text, text
    assert "render-openbot rc=0" in text, text
    assert "red=1" in text, text


def _git_only(real_run, diff_out):
    """git 查询走假结果（临时目录不是 git 仓），其余步骤用真 run。"""
    def run(name, cmd, cwd=None):
        if name == "git":
            return 0, diff_out if "diff-tree" in cmd else "abc1234"
        return real_run(name, cmd, cwd)
    return run


def test_a_failing_git_query_still_syncs(tmp_path, monkeypatch):
    """查不出「本次提交改了什么」时按「有改动」处理，宁可多同步一次。"""
    ds = load("downstream-sync.py")
    quiet(ds, tmp_path, monkeypatch)
    monkeypatch.setattr(ds, "run", lambda name, cmd, cwd=None: (128, ""))
    assert ds.tracked_changed() is True


def test_skipped_step_is_recorded(tmp_path, monkeypatch):
    ds = load("downstream-sync.py")
    log = quiet(ds, tmp_path, monkeypatch)
    monkeypatch.setenv(ds.SKIP_ENV, "magpie-sync")
    monkeypatch.setattr(ds, "run", lambda name, cmd, cwd=None: (0, "ok"))
    monkeypatch.setattr(ds, "steps", lambda: [("magpie-sync", str(tmp_path / "m.py")),
                                               ("render-openbot", str(tmp_path / "r.py"))])
    (tmp_path / "m.py").write_text("", encoding="utf-8")
    (tmp_path / "r.py").write_text("", encoding="utf-8")
    assert ds.main() == 0
    text = log.read_text(encoding="utf-8")
    assert "magpie-sync SKIP (KAI_SYNC_SKIP)" in text, text
    assert "render-openbot rc=0" in text, text


# ── ② 不递归 ────────────────────────────────────────────────────────────────
def test_no_sync_env_skips_the_run(tmp_path, monkeypatch):
    ds = load("downstream-sync.py")
    log = quiet(ds, tmp_path, monkeypatch)
    monkeypatch.setenv(ds.NO_SYNC_ENV, "1")
    ran = []
    monkeypatch.setattr(ds, "run", lambda name, cmd, cwd=None: (ran.append(name), (0, ""))[1])
    assert ds.main() == 0
    assert ran == [], f"带标记的提交不该有任何子进程（含 git 查询）：{ran}"
    assert f"{ds.NO_SYNC_ENV}=1" in log.read_text(encoding="utf-8")


def test_empty_commit_does_not_sync(tmp_path, monkeypatch):
    ds = load("downstream-sync.py")
    r = fake_repo(tmp_path)
    log = quiet(ds, tmp_path, monkeypatch, root=r)
    git("commit", "-q", "--allow-empty", "-m", "empty", cwd=r)
    real_run = ds.run
    ran = []

    def spy(name, cmd, cwd=None):
        ran.append(name)
        return real_run(name, cmd, cwd=r and str(r) or cwd)

    monkeypatch.setattr(ds, "run", spy)
    assert ds.main() == 0
    assert "magpie-sync" not in ran and "render-openbot" not in ran, ran
    assert "empty commit" in log.read_text(encoding="utf-8")


def test_tracked_change_is_detected(tmp_path, monkeypatch):
    ds = load("downstream-sync.py")
    r = fake_repo(tmp_path)
    quiet(ds, tmp_path, monkeypatch, root=r)
    (r / "a.txt").write_text("changed\n", encoding="utf-8")
    git("add", "a.txt", cwd=r)
    git("commit", "-qm", "change", cwd=r)
    assert ds.tracked_changed() is True


# ── ③ 钩子源与安装器 ────────────────────────────────────────────────────────
def test_hook_sources_only_delegate_to_the_script():
    for name in ("post-commit", "post-merge"):
        text = (SCRIPTS / "hooks" / name).read_text(encoding="utf-8")
        assert "scripts/downstream-sync.py" in text, name
        assert "magpie-sync" not in text, f"{name} 里写了下游逻辑，应只转调脚本"
        assert text.rstrip().endswith("exit 0"), f"{name} 末尾必须 exit 0（不阻塞 git）"


def installer(tmp_path, monkeypatch):
    ih = load("install-hooks.py")
    r = fake_repo(tmp_path)
    monkeypatch.setattr(ih, "ROOT", str(r))
    monkeypatch.setattr(ih, "SRC", str(SCRIPTS / "hooks"))
    return ih, r


def test_installer_is_idempotent_and_reports(tmp_path, monkeypatch):
    ih, r = installer(tmp_path, monkeypatch)
    assert ih.main(["--check"]) == 1, "未安装时 --check 应退出 1"
    assert ih.main([]) == 0
    first = {n: (Path(ih.hooks_dir()) / n).read_bytes() for n in ih.HOOKS}
    assert ih.main(["--check"]) == 0, "装齐后 --check 应退出 0"
    assert ih.main([]) == 0, "重复安装应成功"
    second = {n: (Path(ih.hooks_dir()) / n).read_bytes() for n in ih.HOOKS}
    assert first == second, "重复安装改动了钩子内容"
    (Path(ih.hooks_dir()) / "post-commit").unlink()
    assert ih.main(["--check"]) == 1, "少一枚钩子 --check 必须报红"


def test_installer_never_overwrites_a_foreign_hook(tmp_path, monkeypatch):
    ih, r = installer(tmp_path, monkeypatch)
    hooks = Path(ih.hooks_dir())
    (hooks / "post-commit").write_text("#!/bin/sh\necho foreign\n", encoding="utf-8")
    before = (hooks / "post-commit").read_bytes()
    assert ih.main([]) == 0
    backup = hooks / "post-commit.pre-kai-mode"
    assert backup.exists(), "别家的钩子应先备份"
    assert backup.read_bytes() == before
    assert ih.is_ours(str(hooks / "post-commit"))


def test_installer_follows_core_hooks_path(tmp_path, monkeypatch):
    ih, r = installer(tmp_path, monkeypatch)
    (r / "myhooks").mkdir()
    git("config", "core.hooksPath", "myhooks", cwd=r)
    assert Path(ih.hooks_dir()) == (r / "myhooks").resolve()
    assert ih.main([]) == 0
    assert (r / "myhooks" / "post-commit").exists(), "没装到 core.hooksPath"
    assert not (r / ".git" / "hooks" / "post-commit").exists(), "不该写进 .git/hooks"


# ── ④ 清单只有一个家 ────────────────────────────────────────────────────────
def test_downstream_list_has_one_home():
    ds = load("downstream-sync.py")
    names = [n for n, _ in ds.steps()]
    assert names == ["gen-host-manifests", "magpie-sync", "build-skills-zh", "render-openbot"], names
    assert set(ds.ARGS) == set(names), "ARGS 与 steps 的名字必须一一对应"
    assert not (SCRIPTS / "post-merge-sync.py").exists(), "旧脚本应已并入 downstream-sync.py（一个家）"


def test_installed_hooks_are_lf_even_if_source_has_crlf(tmp_path, monkeypatch):
    """钩子首行是 #!/bin/sh：装出来的文件必须没有 CR，否则 sh 认不出 shebang，钩子静默不跑。"""
    ih = load("install-hooks.py")
    r = fake_repo(tmp_path)
    src = tmp_path / "src-hooks"
    src.mkdir()
    for n in ih.HOOKS:
        (src / n).write_bytes(b"#!/bin/sh\r\necho hi\r\n")
    monkeypatch.setattr(ih, "ROOT", str(r))
    monkeypatch.setattr(ih, "SRC", str(src))
    assert ih.main([]) == 0
    for n in ih.HOOKS:
        data = (Path(ih.hooks_dir()) / n).read_bytes()
        assert b"\r" not in data, f"{n} 装出来带了 CR"


# ── ⑤ 哈希对齐 ──────────────────────────────────────────────────────────────
def fake_kai_root(tmp_path: Path) -> Path:
    """最小 kai-mode 根：只放对齐指纹需要的真源文件。"""
    r = tmp_path / "kai"
    r.mkdir()
    for rel in ("registry.json", "ui/pages.json"):
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}\n", encoding="utf-8")
    for name in ("warrior", "druid"):
        p = r / "skills" / name / "SKILL.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"# {name}\n", encoding="utf-8")
    return r


def test_canonical_digest_stable_then_changes_with_source(tmp_path):
    ds = load("downstream-sync.py")
    r = fake_kai_root(tmp_path)
    first = ds.canonical_digest(str(r))
    assert first == ds.canonical_digest(str(r)), "同样真源必须算出同样指纹"
    assert len(first) == 64
    (r / "registry.json").write_text('{"skills": []}\n', encoding="utf-8")
    assert ds.canonical_digest(str(r)) != first, "真源一变指纹必须变（这就是对齐判据）"


def test_align_flags_stale_magpie_receipt_and_writes_state(tmp_path, monkeypatch):
    ds = load("downstream-sync.py")
    r = fake_kai_root(tmp_path)
    quiet(ds, tmp_path, monkeypatch, root=r)
    magpie = tmp_path / "magpie"
    receipt_dir = magpie / "data" / "library"
    receipt_dir.mkdir(parents=True)
    (receipt_dir / ".kai-mode-source.json").write_text(
        '{"source_commit": "deadbeef", "root": "x", "skills": 45}\n', encoding="utf-8")
    monkeypatch.setattr(ds, "MAGPIE_ROOT", str(magpie))
    checks, red = ds.align_checks("abc123")
    by_name = {c["name"]: c for c in checks}
    assert by_name["magpie-receipt"]["status"] == "fail", checks
    assert red >= 1, checks  # 假根里 OpenBot 源文件缺失也会红，计数随环境走
    ds.write_align_state("abc1234", "abc123", "post-commit", checks, red)
    state_path = tmp_path / "logs" / "sync-alignment.json"
    assert state_path.exists(), "对齐状态必须落盘"
    import json as _json
    state = _json.loads(state_path.read_text(encoding="utf-8"))
    assert state["digest"] == ds.canonical_digest(str(r))
    assert state["red"] == red


def test_align_host_faces_flags_stale_copies_and_accepts_clean(tmp_path, monkeypatch):
    """落点面：中文副本正文不一致就红；纯软链宿主与 rc=2 的非漂移提示不误伤。"""
    ds = load("downstream-sync.py")
    table = """
## 四个消费端

| 消费端 | 副本 | 旧软链 | 正文一致 |
|---|---|---|---|
| .workbuddy | 125/125 | 0 | 125/125 |
| .claude | 0/125 | 125 | 0/0 |
| .codex | 125/125 | 0 | 123/125 |
| .cursor | 125/125 | 0 | 125/125 |

## 结论

⚠️ 发现 3 处需要关注：手册可能过期、对照表孤儿等（rc=2 非漂移）
"""
    clean = table.replace("| .codex | 125/125 | 0 | 123/125 |", "| .codex | 125/125 | 0 | 125/125 |")
    monkeypatch.setattr(ds, "MAGPIE_ROOT", str(tmp_path / "magpie"))
    (tmp_path / "magpie").mkdir(exist_ok=True)
    (tmp_path / "magpie" / "scripts").mkdir(exist_ok=True)
    script = tmp_path / "magpie" / "scripts" / "build-skills-zh.py"
    script.write_text("", encoding="utf-8")
    import subprocess as _sp

    class _Done:
        returncode = 2
        stdout = ""
        stderr = ""

    calls = iter([_Done(), _Done()])
    reports = iter([table, clean])

    def fake_run(cmd, **kwargs):
        out = calls.__next__()
        out.stdout = reports.__next__()
        return out

    monkeypatch.setattr(ds.subprocess, "run", fake_run)
    status, detail = ds._align_host_faces()
    assert status == "fail" and ".codex" in detail and "123/125" in detail, (status, detail)
    status, detail = ds._align_host_faces()
    assert status == "ok" and "3 家" in detail, (status, detail)


def test_align_skips_non_kai_root_without_red(tmp_path, monkeypatch):
    ds = load("downstream-sync.py")
    quiet(ds, tmp_path, monkeypatch)  # ROOT=tmp_path，无 registry.json
    checks, red = ds.align_checks("abc123")
    assert red == 0, checks  # 假根只跳过，不许把测试仓的红记到真状态上


def test_doctor_sync_alignment_ok_then_stale(tmp_path):
    """doctor sync-alignment：状态在＝对齐；真源再变＝判红并给修法。"""
    import json as _json
    sys_path = REPO / "scripts"
    import sys as _sys
    if str(sys_path) not in _sys.path:
        _sys.path.insert(0, str(sys_path))
    from doctorlib.checks_hooks import chk_sync_alignment
    ds = load("downstream-sync.py")
    r = fake_kai_root(tmp_path)
    # 假根的 downstream-sync 模块从真仓加载（函数按 root 参数算），路径布局要对齐
    (r / "scripts").mkdir(parents=True)
    (r / "scripts" / "downstream-sync.py").write_bytes((SCRIPTS / "downstream-sync.py").read_bytes())
    logs = r / "logs"
    logs.mkdir()
    state = {"head": "abc1234", "digest": ds.canonical_digest(str(r)),
             "checks": [{"name": "magpie-receipt", "status": "ok", "detail": "x"}], "red": 0}
    (logs / "sync-alignment.json").write_text(_json.dumps(state), encoding="utf-8")
    status, _detail = chk_sync_alignment(str(r))
    assert status == "ok", _detail
    (r / "registry.json").write_text('{"changed": true}\n', encoding="utf-8")
    status, detail = chk_sync_alignment(str(r))
    assert status == "fail" and "downstream-sync.py" in detail, detail
    (logs / "sync-alignment.json").unlink()
    status, _detail = chk_sync_alignment(str(r))
    assert status == "skip", _detail  # 没状态文件的新机跳过，不判红

