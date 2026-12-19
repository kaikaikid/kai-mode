#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""技能面：frontmatter、YAML 形状、skill-spec、command-surface、version-in-readme、skill-tests、install-sync。

判据自 scripts/doctor.py 原样迁入，未改一字。"""

from __future__ import annotations

from .common import *  # noqa: F401,F403

import install_equivalence as _ie  # noqa: E402 — R4: install compare single home


def _bash_covers(allowed: str, biname: str) -> bool:
    """`Bash(<命令>:*)`、更细的 `Bash(<命令>:<子命令>:*)`、`Bash(*)` 与裸 `Bash` 都算覆盖。"""
    for tok in re.findall(r"Bash\(([^)]*)\)", allowed):
        head = tok.split(":")[0].strip().lower()
        if head == biname or head == "*":
            return True
    return re.search(r"(^|[\s,])Bash($|[\s,])", allowed) is not None


def _cmd_binaries(block: str) -> set:
    """一个 bash 块里每条命令的起始二进制名（小写归一）。
    先抹引号与 `$( )`／反引号里的文本（`--jq '{…}'` 的 `select(` 不是命令）、去行内注释、
    跳过 heredoc 正文；`&&`、`;`、带空格的管道分段；`sudo`/`time`/`env` 这类前缀词后移。"""
    found, heredoc = set(), None
    for raw in block.splitlines():
        line = raw.strip()
        if heredoc:
            if line == heredoc:
                heredoc = None
            continue
        if not line or line.startswith("#"):
            continue
        hd = re.search(r"<<-?\s*['\"]?([A-Za-z_]\w*)['\"]?", line)
        if hd:
            heredoc = hd.group(1)
        line = line.lstrip("$").strip()
        line = re.sub(r"'[^']*'", "''", line)
        line = re.sub(r'"[^"]*"', '""', line)
        line = re.sub(r"\$\([^)]*\)", "()", line)
        line = re.sub(r"`[^`]*`", "()", line)
        line = re.sub(r"\s+#\s.*$", "", line)
        for seg in re.split(r"&&|;|\s\|\s", line):
            seg = seg.strip()
            while True:
                m = CMD_LEAD_RE.match(seg)
                if not m:
                    break
                word = m.group(1).lower()
                if word in CMD_PREFIX_WORDS:
                    seg = seg[m.end():].strip()
                    continue
                if word not in CMD_SKIP_WORDS:
                    found.add(word)
                break
    return found


def _frontmatter_yaml_problems(text: str) -> list:
    """frontmatter 的 YAML 形状：未加引号的 `: `、`@`/反引号开头的值。
    只做最常见、能从 markdown 行直接判的拦截；复杂 YAML 解析仍不引依赖。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ["没有 frontmatter"]
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return ["frontmatter 没闭合"]
    bad = []
    for i, line in enumerate(lines[1:end], 2):
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if not val or val.startswith(("'", '"')):
            continue
        if ": " in val:
            bad.append(f"{key} 的未加引号值含 ': '（第 {i} 行）——加引号或把下一键分行")
        if val.startswith(YAML_RESERVED_START):
            bad.append(f"{key} 的未加引号值以 {val[0]!r} 开头（第 {i} 行）——YAML 保留字符，需加引号")
    return bad


def _skill_allowed_tools(text: str) -> str:
    """取 SKILL.md frontmatter 里的 allowed-tools 值（折叠标量的续行也算，不限行数）。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    value, collecting = "", False
    for ln in lines[1:]:
        if ln.strip() == "---":
            break
        if collecting:
            if ln.startswith(("  ", "\t")):
                value += " " + ln.strip()
                continue
            break
        if ln.startswith("allowed-tools:"):
            value = ln.split(":", 1)[1].strip()
            collecting = True
    return value


def chk_command_surface(root: str, ms=None):
    """技能自己声明要跑的命令，工具面没登记 ⇒ 到会硬拦白名单的宿主上就是一步步弹审批、停下来问人。
    `Bash(*)`、`Bash(<命令>:*)`、`Bash(<命令>:<子>:*)` 与裸 `Bash` 都算覆盖；
    不认为该命令由本技能跑的，把它移出 ```bash 块。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"技能清单不可用（01 已报）：{err}"
    bad, scanned, cmds = [], 0, 0
    for entry in sorted((e for e in data.get("skills") or [] if isinstance(e, dict)),
                        key=lambda e: str(e.get("name"))):
        name = str(entry.get("name") or "?")
        md = os.path.join(root, *str(entry.get("path") or "").split("/"), "SKILL.md")
        if not os.path.isfile(md):
            continue
        try:
            with open(md, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as exc:
            bad.append(f"{name}：读不出来 {exc!r}")
            continue
        scanned += 1
        at = _skill_allowed_tools(text)
        fences = CMD_FENCE_RE.findall(text)
        if fences and not at:
            bad.append(f"{name}：有 ```bash 块却没登记 allowed-tools")
        for block in fences:
            for biname in sorted(_cmd_binaries(block)):
                cmds += 1
                if _bash_covers(at, biname):
                    continue
                bad.append(f"{name} 缺 Bash({biname}:*)")
    if bad:
        uniq = sorted(set(bad))
        return "fail", (f"{len(bad)} 条声明要跑的命令不在该技能 allowed-tools 里：" + "；".join(uniq[:8])
                        + (f"（共 {len(uniq)} 处）" if len(uniq) > 8 else "")
                        + "。修法：按上面点名的 Bash(<命令>:*) 补进那个技能的 allowed-tools；"
                          "不该它跑的移出 ```bash 块")
    return "ok", (f"command-surface 扫了 {scanned} 份 SKILL.md 的 ```bash 块，"
                  f"{cmds} 条命令全部在各自 allowed-tools 内（无 bash 块的技能不计）")


def chk_frontmatter(root, ms):
    """03 每条：SKILL.md frontmatter 八字段齐全且顺序固定；name 与目录名、与注册表名三处一致。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    problems = []
    for entry in data.get("skills") or []:
        if not isinstance(entry, dict):
            continue
        rel = str(entry.get("path") or "")
        if not rel:
            continue
        md = os.path.join(root, *rel.split("/"), "SKILL.md")
        if not os.path.isfile(md):
            continue  # 路径缺失归 05 报
        keys, name, ferr = parse_frontmatter(md)
        if ferr:
            problems.append(f"{rel}/SKILL.md：{ferr}")
            continue
        ks = tuple(keys or [])
        # 八字段必须齐全且相对顺序不变；Agent Skills 1.2 的扩展字段
        # （dependencies/allowed-tools/license/compatibility/metadata）允许补充，不判红
        core = tuple(k for k in ks if k in FRONTMATTER_ORDER)
        if core != FRONTMATTER_ORDER:
            missing = [k for k in FRONTMATTER_ORDER if k not in ks]
            problems.append(f"{rel}/SKILL.md：frontmatter 八字段/顺序不对（缺 {missing} 实到 {ks}）")
            continue
        dirname = os.path.basename(rel.replace("\\", "/").rstrip("/"))
        if name != dirname or name != entry.get("name"):
            problems.append(f"{rel}/SKILL.md：name 三处不一致"
                            f"（frontmatter={name!r} 目录={dirname!r} 注册表={entry.get('name')!r}）")
    if problems:
        head = "；".join(problems[:6])
        more = f"（共 {len(problems)} 处）" if len(problems) > 6 else ""
        return "fail", head + more
    return "ok", f"{len(data.get('skills') or [])} 条 frontmatter 八字段齐全、顺序一致、name 三处一致"


def chk_frontmatter_yaml(root: str, ms):
    """已登记 SKILL.md 的 frontmatter YAML 形状（agents/ 人格层已退役，不再扫）。"""
    targets = []
    data, err = registry(root, ms)
    if data is not None:
        for entry in data.get("skills") or []:
            if isinstance(entry, dict) and entry.get("path"):
                p = os.path.join(root, *str(entry["path"]).split("/"), "SKILL.md")
                if os.path.isfile(p):
                    targets.append(p)
    bad, scanned = [], 0
    for p in targets:
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        rel = os.path.relpath(p, root).replace("\\", "/")
        for problem in _frontmatter_yaml_problems(text):
            bad.append(f"{rel}：{problem}")
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", f"{scanned} 份 frontmatter YAML 形状合规（无未加引号的 ': ' / 保留字符开头）"


def chk_install_sync(root, ms):
    """13 装机同步：中央库里的技能拷贝还等于本仓吗？库记住的装机来源是不是本仓？（只读，不写盘）
    这是「本仓为准」从口头约定变成可发现的关键闸：项目仓那份旧脚本若被再跑会把库刷回旧版，
    这项检查当场点名并给修法。库定位不到 ⇒ 跳过（本仓可以脱离宿主单跑）。"""
    if ms is None:
        return "fail", "magpie-sync 读不出来"
    lib = ms.find_library()
    if not lib or not os.path.isdir(lib):
        return "skip", f"中央库定位不到（{getattr(ms, 'LIBRARY_ENV', 'KAI_MAGPIE_LIBRARY')} 未设，~/*/skills/staff 没有指向库的链接）"
    fix = (f"python skills/set-kai-mode-home/scripts/magpie-sync.py apply --root {root} --library {lib}")
    try:
        plan = ms.install_plan(root)
    except SystemExit as exc:
        return "fail", f"magpie-sync 拒绝这份注册表：{exc}"
    profile = ms.marked_profile(lib)
    if profile:
        try:
            plan = ms.install_plan(root, profile)
        except SystemExit as exc:
            return "fail", f"回执档位 {profile} 读不出：{exc}"
    problems = []
    blocked = []
    rules = ms.payload_rules(root)
    # ① 库拷贝 vs 本仓正本：逐文件 SHA-256（payload_files 跳过 tests/ 与缓存产物，
    #    技能自带测试是本仓开发件，不进安装面，也不该出现在库里）
    for name in plan:
        src = ms.family_src(root, name, plan)
        dst = os.path.join(lib, name)
        if not os.path.isdir(src):
            problems.append(f"{name}：注册表指向的正本目录不存在（{src}）")
            continue
        try:
            a = ms.payload_files(src, rules)
        except PermissionError:
            # 环境（安全层/占用）拦读源件：这一条核对不了，如实记账，不判红也不假装通过
            blocked.append(name)
            continue
        if not a:
            # tree_files 用 os.walk，被安全层拦时会静默返回空树 —— 当拦读处理，不当「库内缺件」
            blocked.append(name)
            continue
        if not os.path.isdir(dst):
            # 库里没有这一条。先确认源件**内容**真的读得出来：读不出说明是环境拦读，
            # 这不是「内容不符」，不能当成缺陷让人去修。
            try:
                ms.sha256(next(iter(a.values())))
            except (PermissionError, OSError):
                blocked.append(name)
                continue
            problems.append(f"{name}：库内没有这一条")
            continue
        try:
            b = ms.payload_files(dst, rules)
        except PermissionError:
            blocked.append(name)
            continue
        # R4: copy compare single home (scripts/install_equivalence.py)。
        differing, missing, extra = _ie.compare_file_maps(a, b, _ie.sha256_file_raw)
        for p in differing:
            problems.append(f"{name}/{p}：内容不符")
        for p in missing:
            problems.append(f"{name}/{p}：库内缺件")
        for p in extra:
            problems.append(f"{name}/{p}：库内多出")
    # ② 装机来源标记：库得记得自己是从本仓装的（判据用 magpie-sync 的 marked_root，这里只补人话原因）
    lib_root = ms.library_root(lib)
    marker_path = ms.source_marker_path(lib)
    marked = ms.marked_root(lib_root)
    # 团长拍板另有所指的正本仓时，本仓（分支/工作区 clone）不做安装源核对：
    # 库的来源标记本就不该指向本仓，误判 fail 只会诱导 apply 反向覆盖正本。
    # 用环境变量点名，不在正本里写机器路径；marker 缺失/损坏的 fail 语义不变。
    canonical = os.environ.get("KAI_CANONICAL_INSTALL_ROOT", "").strip()
    if canonical and marked is not None and os.path.normcase(marked) == os.path.normcase(os.path.abspath(canonical)):
        return "skip", (f"库来源按团长拍板指向正本仓（{canonical}），工作区仓不做安装源核对；"
                        f"保留 tools 正本自身全绿语义与 marker 缺失/坏 marker 的 fail")
    if marked is None:
        if not os.path.isfile(marker_path):
            problems.append(f"装机来源没钉死：库根没有 {marker_path}（谁在别的仓目录下跑装机器就会刷回旧版）")
        else:
            problems.append(f"装机来源没钉死：标记读不出用不了（{marker_path} 损坏／schema 不认识／指向的仓不在了）")
    elif os.path.normcase(marked) != os.path.normcase(os.path.abspath(root)):
        problems.append(f"这个库是从 {marked} 装的，不是本仓")
    # ③ 库内不得残留开发件（tests/、缓存）：apply 会清，这里量盘上现状
    for name in plan:
        d = os.path.join(lib, name)
        if not os.path.isdir(d):
            continue
        for base, dnames, fnames in os.walk(d):
            for x in list(dnames):
                if x in rules.get("exclude_dirs", ()):
                    rel = os.path.relpath(os.path.join(base, x), d).replace(os.sep, "/")
                    problems.append(f"{name}/{rel}：库内残留开发件")
                    dnames.remove(x)
            for f in fnames:
                if f.endswith(tuple(rules.get("exclude_suffixes") or ())):
                    rel = os.path.relpath(os.path.join(base, f), d).replace(os.sep, "/")
                    problems.append(f"{name}/{rel}：库内残留开发件")
    if problems:
        head = "；".join(problems[:6])
        more = f"（共 {len(problems)} 处）" if len(problems) > 6 else ""
        return "fail", f"{head}{more}。修法：{fix}"
    if blocked:
        tail = f"其余 {len(plan) - len(blocked)} 个逐字相同"
        return "skip", (f"{len(blocked)} 个技能源件被环境拦读、核对不了（{'、'.join(blocked)}）；{tail}。"
                        f"安全层放行后复跑本项")
    return "ok", (f"{len(plan)} 个技能拷贝与本仓逐字相同；档位={profile or 'full'}；"
                  f"装机来源＝本仓（{root}）")


def chk_skill_spec(root, ms):
    """16 技能格式对齐规范 1.2：version(semver) / description(≤1024) / SKILL.md(<500 行) / name 与目录名一致。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    bad, nonkebab, scanned = [], [], 0
    for e in data.get("skills") or []:
        if not isinstance(e, dict):
            continue
        d = os.path.join(root, e.get("path", ""))
        p = os.path.join(d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        nm = e.get("name", "?")
        lines = text.splitlines()
        if len(lines) > SPEC_MAX_LINES:
            bad.append(f"{nm}：SKILL.md {len(lines)} 行 > {SPEC_MAX_LINES}（细则应拆进 references/）")
        fm = {}
        if lines and lines[0].strip() == "---":
            for line in lines[1:]:
                if line.strip() == "---":
                    break
                m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
                if m:
                    fm[m.group(1)] = m.group(2).strip()
        if not fm:
            bad.append(f"{nm}：没有 frontmatter")
            continue
        ver = fm.get("version", "")
        if not SEMVER_RE.match(ver):
            bad.append(f"{nm}：version 不是 semver（{ver or '缺'}）")
        m = re.search(r"description: >?\n((?:  .*\n)+)", text)
        desc = " ".join(x.strip() for x in m.group(1).splitlines()) if m else fm.get("description", "")
        if not desc:
            bad.append(f"{nm}：description 为空")
        elif len(desc) > SPEC_MAX_DESC:
            bad.append(f"{nm}：description {len(desc)} 字符 > {SPEC_MAX_DESC}")
        if fm.get("name", "") != os.path.basename(d):
            bad.append(f"{nm}：frontmatter name 与目录名不一致")
        if not KEBAB_RE.match(fm.get("name", "")):
            nonkebab.append(fm.get("name", ""))
    tail = f"；非 kebab-case 名 {len(nonkebab)} 个（中文口令是有意偏离，不判红）" if nonkebab else ""
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", f"{scanned} 份 SKILL.md 对齐规范 1.2（version/description/行数/name）{tail}"


# 长跑分段口径（ADR-0049 待办：--with-tests 三段串跑约 11 分 30 秒，超单次上限）。
# scope: all=技能自带 + 仓级；skills=只技能自带；repo=只仓级（scripts/tests、engine/tests）。
TESTS_SCOPES = ("all", "skills", "repo")
TESTS_SCOPE = "all"


def set_tests_scope(scope: str) -> None:
    """由 scripts/doctor.py --tests 注入；非法值退回 all，不抛。"""
    global TESTS_SCOPE
    TESTS_SCOPE = scope if scope in TESTS_SCOPES else "all"


def _pick_python_with_pytest():
    """挑一个真能 `import pytest` 的解释器，供 --with-tests 跑仓级回归网。

    门禁诚实（D-02）：doctor 自己常被宿主运行时（如 Marvis 自带 python311）拉起，那里没有
    pytest；直接 sys.executable 跑 `-m pytest` 会得到「No module named pytest」，
    于是测试一项没跑，却被记成红——假红和假绿一样是假账。

    选取顺序：环境变量 KAI_MODE_PYTHON → 当前解释器 → PATH 上的 python3/python →
    Windows 常见安装位（LocalAppData/Program Files 的 Python3*，高版本优先）。
    都不行则退回当前解释器，让仓级测试如实报红，绝不静默跳过。
    """
    seen, cands = set(), []

    def _add(p):
        if p and os.path.isfile(p) and os.path.normcase(p) not in seen:
            seen.add(os.path.normcase(p))
            cands.append(p)

    _add(os.environ.get("KAI_MODE_PYTHON"))
    _add(sys.executable)
    for name in ("python3", "python"):
        _add(shutil.which(name))
    if os.name == "nt":
        import glob

        la = os.environ.get("LOCALAPPDATA") or ""
        pats = []
        if la:
            pats.append(os.path.join(la, "Programs", "Python", "Python3*", "python.exe"))
        pf = os.environ.get("ProgramFiles") or r"C:\Program Files"
        pats.append(os.path.join(pf, "Python3*", "python.exe"))
        for pat in pats:
            for hit in sorted(glob.glob(pat), reverse=True):
                _add(hit)
    for exe in cands:
        try:
            p = subprocess.run([exe, "-c", "import pytest"], capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            continue
        if p.returncode == 0:
            return exe
    return sys.executable


def chk_skill_tests(root, ms):
    """12 --with-tests：跑各技能自带测试 + 仓级 `scripts/tests`、`engine/tests`。
    有 pytest 用 pytest；技能测试在没有 pytest 时退化到标准库 unittest；
    仓级测试是 doctor 自己的回归网，pytest 不可用即如实报红，不静默跳过。"""
    scope = TESTS_SCOPE
    skills_dir = os.path.join(root, "skills")
    targets = []
    seen = set()
    # 新布局：按清单里每个技能的路径找自带测试；老布局：skills/<名> 平铺
    if scope != "repo":
        data, _ = registry(root, ms)
        skill_dirs = []
        for entry in (data or {}).get("skills") or []:
            rel = str((entry or {}).get("path") or "")
            if rel:
                skill_dirs.append((str(entry.get("name") or rel), os.path.join(root, *rel.split("/"))))
        if os.path.isdir(skills_dir):
            for name in sorted(os.listdir(skills_dir)):
                skill_dirs.append((name, os.path.join(skills_dir, name)))
        for name, skill_dir in skill_dirs:
            for sub in ("scripts/tests", "tests"):
                d = os.path.join(skill_dir, *sub.split("/"))
                if os.path.isdir(d) and d not in seen:
                    seen.add(d)
                    targets.append((name, d))
    repo_tests_dirs = [] if scope == "skills" else [
        os.path.join(root, "scripts", "tests"), os.path.join(root, "engine", "tests")]
    repo_tests_dirs = [d for d in repo_tests_dirs if os.path.isdir(d)]
    has_repo_tests = bool(repo_tests_dirs)
    if not targets and not has_repo_tests:
        return "skip", f"没有技能自带的测试目录，也没有仓级测试目录（scope={scope}）"

    # Windows 上没有 symlink 权限时，pytest 建 <TMP>/pytest-of-<user>/pytest-current
    # 会抛 WinError 5，测试根本没跑起来却被记成红。显式给 --basetemp 就不建那条软链，
    # 临时目录也能落在短路径上（长路径同样会 WinError 5）。
    import tempfile as _tempfile
    import uuid as _uuid

    # 所有 basetemp 收在一个父目录下，跑完统一清掉，不在 %TEMP% 留一堆 pytest 残留。
    _tmpbase = _tempfile.mkdtemp(prefix="kai-doctor-pytest-")

    def _run(args):
        # 每跑一次单独给一个 basetemp：复用同一个目录时，pytest 要在开头清空它，
        # 前一轮留下的只读/占用文件会让本轮所有用例在 fixture 阶段集体 ERROR。
        # 只生成路径名、不预建目录：pytest 拿到已存在的 --basetemp 时，其 getbasetemp()
        # 在部分版本上走 mkdir(exist_ok=False)，会抛 FileExistsError [WinError 183]，
        # 整批用例在 setup 阶段集体 ERROR——门禁假红的直接成因。
        if "-m" in args and "pytest" in args and "--basetemp" not in args:
            args = list(args) + ["--basetemp", os.path.join(
                _tmpbase, "t-" + _uuid.uuid4().hex[:12])]
        return subprocess.run([_py] + args, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", cwd=root)

    def _finish(status, message):
        shutil.rmtree(_tmpbase, ignore_errors=True)
        return status, message

    # 门禁诚实（D-02）：doctor 自身可能跑在没装 pytest 的嵌入式运行时上（如 Marvis 自带
    # python311）。此时直接拿 sys.executable 跑 `-m pytest`，测试根本没跑却被记成红/绿，
    # 两种都是假账。先挑一个真能 import pytest 的解释器，挑不到才退回 sys.executable。
    _py = _pick_python_with_pytest()
    _py_note = "" if os.path.normcase(_py) == os.path.normcase(sys.executable) else \
        f"；解释器 {os.path.basename(os.path.dirname(_py)) or _py}"

    bad, mode = [], ""
    for name, d in targets:
        p = _run(["-m", "pytest", d, "-q", "-p", "no:cacheprovider"])
        if p.returncode != 0 and "No module named pytest" in (p.stderr or ""):
            mode = "unittest"
            p = _run(["-m", "unittest", "discover", "-s", d])
        elif p.returncode == 0:
            mode = mode or "pytest"
        if p.returncode != 0:
            tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-1:] or [""]
            bad.append(f"{name}：{tail[0][:120]}")
    if has_repo_tests:
        for repo_tests in repo_tests_dirs:
            label = "仓级 " + os.path.relpath(repo_tests, root).replace(os.sep, "/")
            p = _run(["-m", "pytest", repo_tests, "-q", "-p", "no:cacheprovider"])
            if p.returncode != 0 and "No module named pytest" in (p.stderr or ""):
                bad.append(f"{label}：pytest 不可用，未跑")
            elif p.returncode != 0:
                tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-1:] or [""]
                bad.append(f"{label}：{tail[0][:120]}")
            else:
                mode = mode or "pytest"
    if bad:
        return _finish("fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else ""))
    parts = []
    if targets:
        parts.append(f"{len(targets)} 个技能测试目录")
    for d in repo_tests_dirs:
        parts.append("仓级 " + os.path.relpath(d, root).replace(os.sep, "/"))
    label = " ＋ ".join(parts) if parts else "无目标"
    return _finish("ok", f"{label} 全绿（跑法 {mode or 'pytest'}；scope={scope}{_py_note}）")


def chk_version_readme(root, ms):
    """11 VERSION 的版本串要出现在 README.md 里（两处版本口径必须一致）。"""
    vf, rf = os.path.join(root, "VERSION"), os.path.join(root, "README.md")
    if not os.path.isfile(vf):
        return "fail", f"没有 VERSION 文件：{vf}"
    with open(vf, encoding="utf-8") as f:
        ver = f.read().strip()
    if not os.path.isfile(rf):
        return "fail", f"没有 README.md：{rf}"
    with open(rf, encoding="utf-8") as f:
        text = f.read()
    if ver not in text:
        return "fail", f"VERSION={ver} 没出现在 README.md（两处版本口径不一致）"
    return "ok", f"VERSION={ver} 出现在 README.md"


def _library_skill_names(ms):
    """中央库当前登记的技能名集合；读不到返回 None（不猜、不当空集）。"""
    if ms is None:
        return None
    try:
        lib = ms.find_library()
    except Exception:
        return None
    if not lib or not os.path.isdir(lib):
        return None
    names = set()
    for base in (lib, os.path.join(os.path.dirname(lib), "data", "library", "skills")):
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            if os.path.isfile(os.path.join(base, name, "SKILL.md")):
                names.add(name)
    return names or None


def chk_fork_drift(root, ms):
    """45 收编漂移：收编件 source.md 四件齐、清单对齐、本仓与中央库不并存（ADR-0068 D6）。

    零副本判据（ADR-0050 D1）已反转：本仓出现上游同名件不再违规，缺 source.md 才违规。
    旧仓没有 `forked` 清单时仍 skip，不替未宣告契约的仓编判据。
    """
    man = os.path.join(root, "manifests", "method-upstream.json")
    doc = os.path.join(root, "docs", "method-pointers.md")
    # 清单不在 ⇒ 旧仓/不适用仓 skip（与 package-layout 同例）；清单在而指针表缺 ⇒ 契约破损必红。
    if not os.path.isfile(man):
        return "skip", "没有 manifests/method-upstream.json（旧仓不适用）"
    if not os.path.isfile(doc):
        return "fail", "缺件：docs/method-pointers.md（方法指针表存在清单但无指针表）"
    try:
        with open(man, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return "fail", f"manifests/method-upstream.json 读不出来：{exc!r}"
    forked = cfg.get("forked")
    if not isinstance(forked, list) or not forked:
        return "skip", "manifests/method-upstream.json 没有 forked 清单（未宣告收编契约的仓不适用）"
    cats = cfg.get("categories") or {}
    allnames = {n for v in cats.values() for n in (v or [])}
    try:
        with open(doc, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as exc:
        return "fail", f"docs/method-pointers.md 读不出来：{exc!r}"

    bad = []
    # 1 清单自洽：forked 只能是上游清单里的件，且不得含「有而不引入」
    fork_names = []
    for item in forked:
        name = item.get("name") if isinstance(item, dict) else item
        if not isinstance(name, str) or not name:
            bad.append("forked 清单有条目不是件名字符串")
            continue
        fork_names.append(name)
        if allnames and name not in allnames:
            bad.append(f"forked 里的 `{name}` 不在上游清单 categories 里（清单漂移）")
        if name in (cfg.get("not_adopted") or {}):
            bad.append(f"`{name}` 已登记不引入，却出现在 forked 里（自相矛盾）")
    # 2 收编件在表里有登记位
    miss = [n for n in fork_names if "`%s`" % n not in text]
    if miss:
        bad.append(f"docs/method-pointers.md 漏登记收编件 {len(miss)} 项：{', '.join(miss[:4])}")
    # 3 有而不引入的件不得静默消失
    for n in (cfg.get("not_adopted") or {}):
        if "`%s`" % n not in text:
            bad.append(f"`{n}` 属「有而不引入」，清单表未登记")
    # 4 已落盘的收编件必须留 source.md 四件
    on_disk = set()
    for base in [root] + [os.path.join(root, d) for d in os.listdir(root)
                          if os.path.isdir(os.path.join(root, d))]:
        sk = os.path.join(base, "skills")
        if not os.path.isdir(sk):
            continue
        for name in os.listdir(sk):
            if os.path.isfile(os.path.join(sk, name, "SKILL.md")):
                on_disk.add(name)
    landed = [n for n in fork_names if n in on_disk]
    for name in landed:
        src = os.path.join(root, "skills", name, "references", "source.md")
        if not os.path.isfile(src):
            bad.append(f"收编件 `{name}` 已落盘但缺 skills/{name}/references/source.md")
            continue
        try:
            with open(src, encoding="utf-8") as f:
                body = f.read()
        except (OSError, UnicodeDecodeError) as exc:
            bad.append(f"`{name}` 的 source.md 读不出来：{exc!r}")
            continue
        lacks = [k for k, pat in (("repo", r"repo"), ("commit", r"commit"), ("hash", r"hash"),
                                   ("差异表", r"差异"), ("对账命令", r"对账"))
                 if not re.search(pat, body, re.I)]
        if lacks:
            bad.append(f"`{name}` 的 source.md 缺四件：{', '.join(lacks)}")
    # 5 ADR-0073：已落盘收编件必须注册进中央库，且条目须为本仓版
    # （source.repo=kaikaikid/kai-mode）；上游原版条目（来源非本仓）判红，
    # 须先走 magpie.exe library skill rm 撤原版，再由 magpie-sync 注册本仓版。
    lib_entries = None
    if ms is not None:
        try:
            libdir = ms.find_library()
            reg_fn = getattr(ms, "registry_path", None)
            reg_path = reg_fn(libdir) if (libdir and callable(reg_fn)) else None
            if reg_path and os.path.isfile(reg_path):
                with open(reg_path, encoding="utf-8") as f:
                    libdata = json.load(f)
                lib_entries = {s.get("name"): s for s in (libdata.get("skills") or [])
                               if isinstance(s, dict)}
        except Exception:
            lib_entries = None
    if lib_entries is None:
        lib_note = "中央库注册档读不到，收编件注册面未核"
    else:
        missing = [n for n in landed if n not in lib_entries]
        wrong = []
        for n in landed:
            entry = lib_entries.get(n)
            if entry:
                src = entry.get("source") or {}
                if not isinstance(src, dict) or src.get("repo") != "kaikaikid/kai-mode":
                    wrong.append(n)
        if missing:
            bad.append(f"收编件未注册进中央库（须由 magpie-sync 注册本仓版）：{', '.join(missing[:5])}")
        if wrong:
            bad.append(f"中央库同名条目不是本仓版（须先撤上游原版、再注册本仓版）：{', '.join(wrong[:5])}")
        lib_note = (f"中央库注册档已核：收编件 {len(landed) - len(missing) - len(wrong)} 件为本仓版")

    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", (f"收编清单 {len(fork_names)} 项：已落盘 {len(landed)} 项（source.md 四件齐）、"
                  f"待落盘 {len(fork_names) - len(landed)} 项；不引入 "
                  f"{len(cfg.get('not_adopted') or {})} 项；{lib_note}")

def chk_host_root_links(root: str, ms):
    """宿主根入口形态：~/.claude/skills 必须全是软链，防漂移回实体拷贝。

    装机的入口是双轨：宿主根只放指向中央库／本仓的软链，技能正文不留拷贝
    （见 docs/method-pointers.md 第七节）。手工 `cp -r`、解压覆盖或某个工具自己
    落一份，会把某一项变成实体目录——技能照跑，但它从此与正本脱钩，下次 sync
    又盖回去，中间这段没人报红。判据只卡形态（实体 0／断链 0），不卡数量：
    技能增减是正常变化，形态漂移才是事故。非开发机（没装宿主）判 skip。
    """
    home = os.environ.get("KAI_DOCTOR_FAKE_HOME") or os.path.expanduser("~")
    host = os.path.join(home, ".claude", "skills")
    if not os.path.isdir(host):
        return "skip", "没有 ~/.claude/skills（本机没装宿主，形态判据不适用）"
    total = links = solid = broken = 0
    solid_names, broken_names = [], []
    for name in sorted(os.listdir(host)):
        p = os.path.join(host, name)
        total += 1
        if os.path.islink(p):
            links += 1
            if not os.path.exists(p):
                broken += 1
                broken_names.append(name)
        else:
            solid += 1
            solid_names.append(name)
    if total == 0:
        return "skip", "~/.claude/skills 是空目录（还没 sync 过）"
    if solid or broken:
        parts = []
        if solid:
            parts.append(f"实体 {solid} 项（{'、'.join(solid_names[:5])}）")
        if broken:
            parts.append(f"断链 {broken} 项（{'、'.join(broken_names[:5])}）")
        return "fail", ("宿主根入口形态漂移：" + "；".join(parts)
                        + "。修法：删掉实体项后重跑 `magpie-sync apply --root <本仓>`，入口应全是软链")
    return "ok", f"宿主根 {total} 项＝软链 {links}／实体 0／断链 0（{host}）"


def _keep_fit_module(root):
    """按路径加载 keep_fit_audit.py：判据只有一份实现，这里只 import 不复制。"""
    import importlib.util
    from pathlib import Path

    # keep-fit 插件 2026-12-11 退役，判据脚本归档进 .retired；但棘轮仍是防新增重复的硬约束
    # （docs/jobs.md「keep-fit-weekly 做的事」），判据只有一份实现，继续按归档路径加载，不复制正文。
    candidates = [
        os.path.join(root, "keepfit", "skills", "keep-fit", "scripts", "keep_fit_audit.py"),
        os.path.join(root, "skills", ".retired", "keepfit-20261211-插件退役",
                     "skills", "keep-fit", "scripts", "keep_fit_audit.py"),
    ]
    script = next((p for p in candidates if os.path.isfile(p)), None)
    if script is None:
        return None, None
    spec = importlib.util.spec_from_file_location("keep_fit_audit_doctor", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, Path(root)


def _allow_limit(entry):
    """allow 条目的处数上限：count 优先，兼容老底账的 occurrences。

    取不到合法正整数就返回 None —— 由调用方判红，不许当作「不限制」放行。
    """
    if not isinstance(entry, dict):
        return None
    for key in ("count", "occurrences"):
        if key not in entry or entry[key] is None:
            continue
        value = entry[key]
        if isinstance(value, bool):
            return None
        if isinstance(value, float):
            if not value.is_integer():      # 2.5 处不是合法处数，不许被 int() 截成 2
                return None
            value = int(value)
        elif isinstance(value, str):
            text = value.strip()
            # 只认 ASCII 数字：`"2.5"`／`"2e3"`／`"-2"` 不认；
            # `"²".isdigit()` 为真但 `int("²")` 会抛 ValueError，必须一并挡在门外。
            if not text.isascii() or not text.isdigit():
                return None
            try:
                value = int(text)
            except ValueError:      # 超长数字串（CPython 3.11+ 超 4300 位）只抛错，不认
                return None
        elif not isinstance(value, int):
            return None
        return value if value >= 1 else None
    return None


def _frontmatter_lines(mod, data):
    """该文件 frontmatter 区（首行 --- 到闭合 ---）的 1-based 行号集合。

    version／approved／approved_by 这类字段每个技能都有一份，技能数涨它就涨，
    属结构性必增，不是散文抄写扩散 —— 不进棘轮计数，交给 W6 白名单管删除。
    """
    decode = getattr(mod, "_decode", None)
    if not callable(decode) or data is None:
        return set()
    try:
        lines = decode(data).splitlines()
    except Exception:      # 解不出来就当没有 frontmatter：宁可少排除，不可错排除
        return set()
    if not lines or lines[0].strip() != "---":
        return set()
    for index in range(1, len(lines)):
        if lines[index].strip() in ("---", "..."):
            return set(range(1, index + 2))
    return set()


def chk_keep_fit_ratchet(root, ms):
    """散文棘轮：基线外不得新增重复，基线内不得扩散（keep-fit 方案 §6.2）。

    三类问题一次报全，不许先报一种逼人跑第二轮：
    ① 基线内已冻结指纹处数上涨（现处数 > allow 的 count／occurrences）；
    ② 基线外出现新重复指纹（同指纹 ≥2 处）；
    ③ allow 条目取不到合法处数上限（双缺／null／0／布尔／小数），判红不判绿 ——
       坏条目要是被容错成「不限制」，棘轮等于没有。
    基线里冻结的是处数，不是「可以随便再抄」；但 frontmatter 的 version／approved／
    approved_by 这类 W6 结构行不进计数 —— 每个技能必有一份，技能数涨它就涨，
    不是散文扩散，删除由白名单管，棘轮只管抄写扩散。
    """
    baseline_path = os.path.join(root, "manifests", "keep-fit-baseline.json")
    try:
        mod, root_path = _keep_fit_module(root)
    except Exception as exc:  # 脚本语法/依赖坏掉：记红，不吞
        return "fail", f"keep_fit_audit.py 加载失败：{exc!r}"
    if mod is None:
        return "skip", "没有 keepfit 插件（旧仓不适用）"
    if not os.path.isfile(baseline_path):
        return "fail", "缺件：manifests/keep-fit-baseline.json（棘轮无基线可对，先冻结一次基线）"
    try:
        with open(baseline_path, encoding="utf-8") as f:
            baseline = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return "fail", f"manifests/keep-fit-baseline.json 读不出来：{exc!r}"
    if baseline.get("schema") != "kai-mode-keep-fit-baseline/1":
        return "fail", (f"基线 schema 不认识：{baseline.get('schema')!r}"
                        "（应为 kai-mode-keep-fit-baseline/1）")
    allow = baseline.get("allow")
    if not isinstance(allow, dict) or not allow:
        return "fail", "基线的 allow 不是非空对象（指纹 → {path,line,occurrences}）"

    try:
        scope = mod._scope_paths(root_path, "install")
        files, blobs = mod._collect(root_path, scope)
        laid = mod._rules_for(root_path, files, blobs)
    except Exception as exc:
        return "fail", f"keep-fit 体检跑不完：{exc!r}"
    # W6 结构行先剔再判：frontmatter 的 version／approved／approved_by 每加一个技能就
    # 多一份，刷基线只是把 37 改成 42，下轮加技能再红 —— 治不了本，只能排除。
    fm_cache = {}

    def _structural(rule):
        rel = rule["path"]
        if rel not in fm_cache:
            fm_cache[rel] = _frontmatter_lines(mod, blobs.get(rel))
        return rule["line"] in fm_cache[rel]

    rules = [rule for rule in laid if not _structural(rule)]
    structural = len(laid) - len(rules)
    rules = mod._mark_duplicates(rules)
    try:
        current_fp = mod._tool_fingerprint(root_path)
    except Exception:  # 指纹取不到不影响判据结论，最多是少一条「基线过期」提示
        current_fp = ""

    seen = {}
    for rule in rules:
        item = seen.setdefault(rule["fingerprint"], {"count": 0, "first": rule})
        item["count"] += 1
    dup = {fp for fp, item in seen.items() if item["count"] >= 2}
    fresh = sorted(dup - set(allow))
    shrunk = sorted(set(allow) - dup)
    # 坏 allow 条目要全量查，不能只看「还在重复名单里」的那些：
    # 处数已掉到 1 的坏条目一样无从比对，留着就是给下一次扩散开后门。
    undecidable, limits = [], {}
    for fp, entry in allow.items():
        limit = _allow_limit(entry)
        if limit is None:
            undecidable.append(fp)          # 坏条目不能当作「不限制」静默放过
        else:
            limits[fp] = limit
    grown = [(fp, limits[fp], seen[fp]["count"]) for fp in sorted(dup & set(allow))
             if fp in limits and seen[fp]["count"] > limits[fp]]

    # 三类问题一次报全：否则两类并存时要跑两轮才收敛
    problems, hints = [], []
    if undecidable:
        names = "、".join(f"`{fp[:16]}`" for fp in undecidable[:5])
        more = f"；共 {len(undecidable)} 条" if len(undecidable) > 5 else ""
        problems.append(f"基线 allow 里 {len(undecidable)} 条指纹没有可用的处数上限"
                        f"（{names}{more}）——count／occurrences 双缺、为 null 或值非正整数，"
                        "判据无从比对，等于给扩散留后门")
        hints.append("allow 每条指纹补 count（正整数处数），或重新冻结基线")
    if grown:
        parts = []
        for fp, limit, now_count in grown[:5]:
            rule = seen[fp]["first"]
            parts.append(f"`{rule['path']}:{rule['line']}` 基线 {limit} 处 → 现 {now_count} 处"
                         f"（{rule['text'][:60]}）")
        more = f"；共 {len(grown)} 条" if len(grown) > 5 else ""
        problems.append("已冻结的重复指纹又扩散了：" + "；".join(parts) + more)
    if fresh:
        parts = []
        for fp in fresh[:5]:
            rule = seen[fp]["first"]
            parts.append(f"`{rule['path']}:{rule['line']}` ×{seen[fp]['count']}"
                         f"（{rule['text'][:60]}）")
        more = f"；共 {len(fresh)} 条" if len(fresh) > 5 else ""
        problems.append("基线外新增重复指纹：" + "；".join(parts) + more)
    if problems:
        if grown or fresh:
            hints.append("把新增处合并回正本留指针，或经人审签字后按新底账重新冻结基线")
        return "fail", ("；".join(problems) + "。基线冻结的是处数，不是「可以随便再抄」；"
                        "修法：" + "；".join(dict.fromkeys(hints)))

    note = ""
    if shrunk:
        note = f"；基线可收缩 {len(shrunk)} 条（已消失的指纹应从 allow 删掉，否则棘轮会越放越松）"
    drift = ""
    if current_fp and baseline.get("tool_fingerprint") and current_fp != baseline["tool_fingerprint"]:
        drift = "；判据脚本已变（tool_fingerprint 与基线不一致），基线需重新冻结"
    return "ok", (f"安装面 {len(files)} 件／规则 {len(rules)} 条／重复指纹 {len(dup)} 条"
                  f"（基线内 {len(dup & set(allow))}，基线外 0）"
                  f"；结构行 {structural} 条按 W6 排除（frontmatter，不进棘轮）"
                  + note + drift)
