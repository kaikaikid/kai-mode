#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交接文档分类：handoff-slots。

判据自 scripts/doctor.py 原样迁入，未改一字。"""

from __future__ import annotations

from .common import *  # noqa: F401,F403


# frontmatter 六字段：机器正本，缺任一即判红（票 #35 / T4）。
# 只对「交接文档层」生效；60-board 卡片是另一套 schema（id/state/role/created_at，
# 由 scripts/handoff-board.py 管），90-archive 按 README §5 保留原件不再改，两者不在此口径内。
REQUIRED_FM = ("slot", "type", "date", "owner_role", "persona", "target_model_tier")


def _fm_fields(path):
    """读文件头 frontmatter 的 key→value（只取顶层 `key:`，剥掉行内 # 注释）。没有则 None。"""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines or lines[0].strip() != "---":
        return None
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = re.split(r"\s+#", m.group(2), maxsplit=1)[0].strip().strip('"').strip("'")
    return out


def _handoff_files(root):
    """handoff/ 下受检的 .md（规范本体 README.md 与 templates/ 不参与命名检查）。"""
    hd = os.path.join(root, "handoff")
    out = []
    for base, _dirs, files in os.walk(hd):
        rel_dir = os.path.relpath(base, root).replace("\\", "/")
        if rel_dir.split("/")[1:2] == ["templates"]:
            continue
        for fn in files:
            if not fn.endswith(".md"):
                continue
            rel = f"{rel_dir}/{fn}"
            if fn == "README.md":
                continue  # 规范本体与槽级协议（如 60-board/README.md）不参与命名检查
            out.append((rel, os.path.join(base, fn)))
    return sorted(out)


def chk_handoff(root, ms):
    """15 交接文档分类：八槽齐全 / 两级路径 / 命名 / frontmatter 一致 / 类型词对槽 / inbox 不滞留 / 仓根无散落。"""
    hd = os.path.join(root, "handoff")
    if not os.path.isdir(hd):
        return "fail", "没有 handoff/（交接文档唯一落点，规范见 handoff/README.md）"
    bad, warns = [], []
    for slot in HANDOFF_SLOTS:
        if not os.path.isdir(os.path.join(hd, slot)):
            bad.append(f"缺槽位 handoff/{slot}/")
    for name in sorted(os.listdir(hd)):
        if os.path.isdir(os.path.join(hd, name)) and name not in HANDOFF_SLOTS and name != "templates":
            bad.append(f"handoff/ 下非法子目录 {name}/（只许八槽 + templates）")
    if not os.path.isfile(os.path.join(hd, "README.md")):
        bad.append("handoff/README.md 缺失（分类规范入口）")

    today = dt.date.today()
    files = _handoff_files(root)
    for rel, path in files:
        fn = os.path.basename(path)
        parts = rel.split("/")
        # 两级：handoff/<槽>/<YYYY-MM 或状态>/<文件>（看板归档多一层月份）
        slot, sub = (parts[1], parts[2]) if len(parts) >= 3 else ("", "")
        if slot == "60-board" and sub == HANDOFF_ARCHIVE:
            if len(parts) == 4:
                continue  # 月度生命周期索引（handoff-board.py archive 生成），豁免
            if len(parts) != 5 or not HANDOFF_MONTH_RE.match(parts[3]):
                bad.append(f"{rel}：看板归档应为 60-board/archive/YYYY-MM/")
        elif len(parts) != 4:
            bad.append(f"{rel}：必须落在两级目录（handoff/<槽>/<YYYY-MM|状态>/）")
            continue
        m = HANDOFF_NAME_RE.match(fn)
        if not m:
            bad.append(f"{rel}：命名不合 YYYY-MM-DD-<slug>-<类型>.md")
            continue
        try:
            filedate = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            bad.append(f"{rel}：文件名日期不合法")
            continue
        if slot == "60-board" and sub != HANDOFF_ARCHIVE:
            if sub not in HANDOFF_BOARD_STATES:
                bad.append(f"{rel}：看板子目录只许 {'/'.join(HANDOFF_BOARD_STATES)}")
        elif slot != "60-board":  # 看板不按月分，按状态分
            mm = HANDOFF_MONTH_RE.match(sub)
            if not mm:
                bad.append(f"{rel}：二级目录应是 YYYY-MM，实际 {sub}/")
            elif sub != f"{m.group(1)}-{m.group(2)}":
                bad.append(f"{rel}：文件名年月 {m.group(1)}-{m.group(2)} 与所在目录 {sub}/ 不符")
        if slot == "00-inbox" and (today - filedate).days > INBOX_TTL_DAYS:
            # 提示不判红：滞留天数随日期自己变，判红会把「停机前必须绿」变成跨天时间弹（体检 L8）
            warns.append(f"{rel} 收件箱滞留 {(today - filedate).days} 天（>{INBOX_TTL_DAYS} 天该归位）")

        # 交接件生命周期（14 天）：交接层是工作区不是档案库，到期该进 90-archive/ 或提炼进 docs/。
        # 看板 done 与归档区已收口，不再计龄；inbox 另有 7 天口径，不重复计。
        # 提示不判红，理由同 inbox（体检 L8）。
        if slot not in ("00-inbox", "90-archive"):
            settled = slot == "60-board" and sub in ("done", HANDOFF_ARCHIVE)
            if not settled:
                age = (today - filedate).days
                if age >= HANDOFF_TTL_DAYS:
                    warns.append(f"{rel} 已存 {age} 天（生命周期 {HANDOFF_TTL_DAYS} 天已满，该进 90-archive/ 或提炼进 docs/）")
                elif age >= HANDOFF_TTL_DAYS - HANDOFF_TTL_WARN_DAYS:
                    warns.append(f"{rel} 剩 {HANDOFF_TTL_DAYS - age} 天到期（生命周期 {HANDOFF_TTL_DAYS} 天）")

        # 归档区保留原件：类型词与 frontmatter 的 slot 都按原槽留痕，只校验命名与年月。
        if slot == "90-archive":
            continue

        # 看板卡片是数据层另一套 schema（id/state/role/created_at），由 handoff-board.py 生成与消费，
        # 不套交接文档的六字段口径——把卡片改成六字段会让看板读写同时失真。
        if slot == "60-board":
            continue

        tword = fn[:-3].rsplit("-", 1)[-1].lower()
        want = HANDOFF_TYPE2SLOT.get(tword)
        if want is None:
            bad.append(f"{rel}：类型词 {tword} 未在 handoff/README.md 登记")
        elif want != slot:
            bad.append(f"{rel}：类型词 {tword} 该落 {want}/，现在在 {slot}/")

        # frontmatter 是 AI 识别用途的机器正本：slot/type 必须与落位一致
        fm = _fm_fields(path)
        if fm is None:
            bad.append(f"{rel}：缺 frontmatter（slot/type 是机器认用途的正本，见 templates/）")
        else:
            # 六字段缺任一即判红。历史坑：首行是 `---`、块里却只有导出工具塞的 AIGC 元信息时，
            # 旧逻辑只比对「有值的字段」，等于让一个空壳块通过——机器正本形同虚设。
            missing = [k for k in REQUIRED_FM if not (fm.get(k) or "").strip()]
            if missing:
                bad.append(
                    f"{rel}：frontmatter 缺字段 {', '.join(missing)}"
                    f"（六字段齐全才算机器正本，见 handoff/README.md §3）"
                )
            if fm.get("slot") and fm["slot"] != slot:
                bad.append(f"{rel}：frontmatter slot={fm['slot']} 与实际槽 {slot}/ 不符")
            if fm.get("type") and fm["type"].lower() != tword:
                bad.append(f"{rel}：frontmatter type={fm['type']} 与文件名类型词 {tword} 不符")

        try:
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        fence = False
        for i, line in enumerate(lines, 1):
            if line.lstrip().startswith("```"):
                fence = not fence
                continue
            if fence or ALLOW_MARK in line or EXAMPLE_RE.search(line):
                continue
            for rx, kind in MACHINE_RE:
                hit = rx.search(line)
                if hit and not (kind == "drive" and line.startswith("\\\\", hit.end())
                                and line[hit.end() + 2:].strip()[:1] in ("", '"', "'", ")")):
                    bad.append(f"{rel}:{i}：机器绝对路径（应写相对仓根）")
                    break

    for fn in sorted(os.listdir(root)):
        if fn.endswith(".md") and fn not in ROOT_MD_ALLOWED:
            bad.append(f"仓根散落文档 {fn}（应进 handoff/ 对应槽）")

    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    tail = ("；提示：" + "；".join(warns[:3])) if warns else ""
    return "ok", f"handoff/ 八槽齐全，{len(files)} 份文档两级路径·命名·frontmatter 均合规{tail}"


def chk_board_reconcile(root, ms):
    """看板票卡对账（#103 接入）：GitHub issue 与本地看板卡必须一致。

    对账逻辑只有一份实现，住 skills/handoff/scripts/handoff-board.py 的
    cmd_reconcile（本项只导入它跑并读计数，不复制判据）。未挂 GitHub 的仓、
    无看板目录、本地零卡（卡片是 gitignore 的本机件，干净 checkout 不带卡）、
    gh 不可达/未登录时 skip——离线 doctor 不因网络或缺本机件判红。
    判红口径：issue 有卡无、卡有 issue 无、状态不一致任一非零；
    未开票 open/claimed 卡只登记计数，不在此判红扩围。"""
    import importlib.util
    import types as _types

    script = None
    for cand in (os.path.join(root, "skills", "handoff", "scripts", "handoff-board.py"),
                 os.path.join(root, "scripts", "handoff-board.py")):
        if os.path.isfile(cand):
            script = cand
            break
    board_dir = os.path.join(root, "handoff", "60-board")
    if script is None or not os.path.isdir(board_dir):
        return "skip", "无看板脚本/看板目录（handoff/60-board），票卡对账不适用"
    try:
        spec = importlib.util.spec_from_file_location("kai_handoff_board_doctor", script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as exc:
        return "skip", f"看板脚本读不出（{exc!r}），票卡对账未核"
    mod.ROOT = root
    mod.BOARD = board_dir
    try:
        repo = mod._sync_repo(root)
    except Exception:
        repo = None
    if not repo:
        return "skip", "未挂 GitHub（issue.platform=none 或无 GitHub 仓）：只用本地看板，无需远端票对账"
    try:
        out = mod.cmd_reconcile(_types.SimpleNamespace(limit=0))
    except Exception as exc:
        return "skip", f"gh 不可达/未登录（{exc!r}），远端票卡对账未核"
    counts = {}
    for key, pat in (("missing", r"issue 有卡无：(\d+) 张"),
                     ("orphan", r"卡有 issue 无：(\d+) 张"),
                     ("mismatch", r"状态不一致：(\d+) 张"),
                     ("unticketed", r"未开票的本地卡（ticket=-，open/claimed）：(\d+) 张")):
        m = re.search(pat, out)
        counts[key] = int(m.group(1)) if m else -1
    if counts["missing"] < 0 or counts["orphan"] < 0 or counts["mismatch"] < 0:
        return "skip", f"对账输出形状不认识（{out.splitlines()[:1]}），票卡对账未核"
    m_cards = re.search(r"本地卡片 (\d+) 张", out)
    if m_cards and int(m_cards.group(1)) == 0:
        return "skip", "本地看板零卡（卡片为本机忽略件，干净 checkout 不带卡）：票卡对账不适用"
    if counts["missing"] or counts["orphan"] or counts["mismatch"]:
        return "fail", (f"票卡不一致：issue有卡无 {counts['missing']} 张、卡有issue无 {counts['orphan']} 张、"
                        f"状态不一致 {counts['mismatch']} 张。修法：python skills/handoff/scripts/handoff-board.py reconcile --limit 20 看明细后补卡/开票/对齐")
    return "ok", (f"票卡一致（repo={repo}）：issue有卡无 0、卡有issue无 0、状态不一致 0；"
                  f"未开票 open/claimed {counts['unticketed']} 张只登记不判红")
