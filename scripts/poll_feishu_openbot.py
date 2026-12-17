#!/usr/bin/env python3
"""飞书进线改道：读团长与 bot 的单聊新消息，逐条转发给 OpenBot 可莉。

由 OpenBot routine「飞书取任务(kai-mode)」每 3 分钟一轮调用（2026-12-17 自 autoloop cron 迁来，见 docs/design/2026-12-17-autoloop瘦身迁移与set-auto-loop方案.md；OpenBot routine 间隔下限 3 分钟，原 cron 为 2 分钟）。
只读飞书、只发 OpenBot routine 运行请求、不调模型、不写中台事件、不产生回执块。

改道要点（团长 2026-11-19 拍板）：
  · 不再发 kai.task 事件，也不再输出 autoloop 回执块；
  · 每条新消息 POST 一次 OpenBot routine，由可莉接单并显式回飞书；
  · 成功才记 seen_ids；有失败不推进 last_time，下轮重读重试。

水位线：state-openbot.json 记 last_time 与 seen_ids，和旧 poll_feishu.py 的
state.json 完全隔离。首次运行只记起点、不补发历史；--since "YYYY-MM-DD HH:MM"
可手动补一段。退出码永远 0（cron 任务不因单轮失败把调度器打红）。
"""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

# 私聊 chat_id 可配置：KAI_FEISHU_CHAT_ID 优先，默认是当前 bot（app cli_ab83082268f89cc7）的私聊。
# 2026-12-17 实测：团长与该 bot 的 p2p 私聊即 oc_95b707…，bot 在群、能读能发；
# 旧默认 oc_3a8643… 是「可莉」桥（app cli_aa17130…）的私聊，当前 bot 不在该 chat（230002）。
CHAT_ID = os.environ.get("KAI_FEISHU_CHAT_ID", "oc_95b707f4dcda05b38aa060dcfac29dfc")
# 只接团长本人：open_id 按 app 分域，当前 bot 下团长是 ou_5b307863…（2026-12-17 聊天记录实测，
# 12-03 起即有往来）；旧值 ou_4128a08c… 是上一 app（cli_aa17130…）下的团长编号，已弃用。
OWNER = os.environ.get("KAI_FEISHU_OWNER", "ou_5b3078632a9bf8ec09847003aa30a07b")
REPO_ROOT = Path(__file__).resolve().parent.parent
STATE = Path(os.environ.get("KAI_FEISHU_STATE") or (REPO_ROOT / ".coding" / "feishu-poller" / "state-openbot.json"))
MAX_LOOKBACK = timedelta(hours=24)                 # 停机再久也不回放超过一天
MAX_PAGES = 3
FMT = "%Y-%m-%d %H:%M"

AUTOMATION_DIR = Path(r"C:\Users\Administrator\AppData\Roaming\OpenBot\automation")
AGENT_ID = "agent-8eb5fdea-bd45-4ffe-bde1-ac369733b6a7"
ROUTINE_ID = "e87d63d8-5831-472c-9c27-f2e452b87bef"
POST_TIMEOUT = 20


def lark(*args: str) -> dict:
    """调 lark-cli（.cmd shim），返回解析后的 JSON；ok=false 抛错。"""
    proc = subprocess.run(
        ["cmd", "/c", "lark-cli", *args],
        capture_output=True, timeout=90,
    )
    out = proc.stdout.decode("utf-8", errors="replace").strip()
    try:
        data = json.loads(out)
    except Exception:
        raise RuntimeError(f"lark-cli 输出不是 JSON（exit {proc.returncode}）：{out[:200]}")
    if data.get("ok") is False or data.get("error"):
        raise RuntimeError(json.dumps(data.get("error") or data, ensure_ascii=False)[:300])
    return data


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(
        json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def read_automation_url() -> str:
    return (AUTOMATION_DIR / "url").read_text(encoding="utf-8").strip().rstrip("/")


def read_automation_token() -> str:
    # 只在内存里用；不打印、不写日志、不落 state。
    return (AUTOMATION_DIR / "token").read_text(encoding="utf-8").strip()


def routine_url(base_url: str) -> str:
    return f"{base_url}/v1/agents/{AGENT_ID}/routines/{ROUTINE_ID}/run"


def post_payload(url: str, token: str, payload: dict) -> str | None:
    """转发一条；成功返回 None，失败返回短错误摘要（不含 token）。"""
    body = json.dumps({"payload": json.dumps(payload, ensure_ascii=False)}, ensure_ascii=False)
    req = urllib.request.Request(
        url,
        data=body.encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=POST_TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            code = resp.status
    except urllib.error.HTTPError as exc:
        return f"HTTP {exc.code} {exc.reason}"
    except Exception as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"
    if not (200 <= code < 300):
        return f"HTTP {code}"
    try:
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        return "返回不是 JSON"
    if isinstance(data, dict) and data.get("error"):
        summary = json.dumps(data["error"], ensure_ascii=False)
        return f"OpenBot 返回 error：{summary[:200]}"
    return None


def pick_messages(data: dict, start: datetime, now: datetime, seen: set[str]) -> list:
    items = (data.get("data") or {}).get("messages") or []
    picked = []
    for m in items:
        if m.get("deleted"):
            continue
        sender = m.get("sender") or {}
        if sender.get("sender_type") != "user" or sender.get("id") != OWNER:
            continue
        if m.get("msg_type") != "text":
            continue
        text = re.sub(r"@_user_\d+\s*", "", (m.get("content") or "")).strip()
        if not text:
            continue
        try:
            when = datetime.strptime(m.get("create_time", ""), FMT)
        except ValueError:
            continue
        mid = m.get("message_id") or ""
        if when < start or when > now or mid in seen:
            continue
        picked.append((when, mid, text))
    picked.sort(key=lambda x: x[0])
    return picked


def main() -> int:
    now = datetime.now().replace(second=0, microsecond=0)
    seen = set(load_state().get("seen_ids") or [])
    state = load_state()

    dry_run = "--dry-run" in sys.argv
    since_arg = None
    if "--since" in sys.argv:
        idx = sys.argv.index("--since")
        if idx + 1 < len(sys.argv):
            since_arg = sys.argv[idx + 1]

    try:
        if since_arg:
            start = datetime.strptime(since_arg, FMT)
        elif state.get("last_time"):
            start = datetime.strptime(state["last_time"], FMT) - timedelta(minutes=1)
        else:
            if dry_run:
                print("初始化：from now（dry-run 不改 state）")
                return 0
            state["last_time"] = now.strftime(FMT)
            state["seen_ids"] = []
            save_state(state)
            print("初始化：从现在开始，历史消息不补发（要补可用 --since \"YYYY-MM-DD HH:MM\"）")
            return 0
    except ValueError:
        print(f"没跑成：时间格式应为 \"{FMT}\"，比如 2026-11-19 12:30")
        return 0
    if start < now - MAX_LOOKBACK:
        start = now - MAX_LOOKBACK

    try:
        base_url = read_automation_url()
        url = routine_url(base_url)
    except Exception as exc:  # noqa: BLE001
        print(f"转发失败：读 OpenBot 地址失败：{exc}")
        return 0
    try:
        token = read_automation_token()
    except Exception as exc:  # noqa: BLE001
        print(f"转发失败：读 OpenBot token 失败：{exc}")
        return 0

    if dry_run:
        print(f"POST {url}")
        print(f"dry-run：窗口 {start.strftime(FMT)} → {now.strftime(FMT)}")

    try:
        data = lark(
            "im", "+chat-messages-list",
            "--chat-id", CHAT_ID, "--as", "bot",
            "--page-size", "50", "--order", "desc",
            "--page-all", "--page-limit", str(MAX_PAGES),
            "--format", "json",
        )
    except Exception as e:
        print(f"没跑成：读飞书失败：{e}")
        return 0

    picked = pick_messages(data, start, now, seen)
    if not picked:
        print("没有新任务")
        if not dry_run:
            state["last_time"] = now.strftime(FMT)
            state["seen_ids"] = list(seen)[-500:]
            save_state(state)
        return 0

    failures = 0
    forwarded = 0
    for when, mid, text in picked:
        payload = {
            "source": "feishu",
            "message_id": mid,
            "time": when.strftime(FMT),
            "text": text,
        }
        if dry_run:
            print(json.dumps(payload, ensure_ascii=False))
            continue
        error = post_payload(url, token, payload)
        if error:
            failures += 1
            print(f"转发失败：{mid} {error}")
            continue
        forwarded += 1
        seen.add(mid)

    if dry_run:
        print(f"dry-run：将转发 {len(picked)} 条（未发请求、未改 state）")
        return 0

    if failures:
        # 成功的那几条仍要记 seen；last_time 保持原值，下轮从旧水位重读并重试失败项。
        if seen or state.get("last_time"):
            state["seen_ids"] = list(seen)[-500:]
            save_state(state)
        print(f"转发 {forwarded} 条到 OpenBot，失败 {failures} 条（水位线不推进，下轮重试）")
        return 0

    state["last_time"] = now.strftime(FMT)
    state["seen_ids"] = list(seen)[-500:]
    save_state(state)
    print(f"转发 {forwarded} 条到 OpenBot")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
