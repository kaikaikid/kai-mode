#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""记忆媒体入库脚本：把本地文本 / 图片 / 音频（视频抽帧）一次 retain 进 hindsight 库。

为什么存在
----------
hindsight-api 的 retain 入口原生接受多模态内容块（text / image / file），媒体语义由
retain 侧 LLM 转写成文本事实后再经 8890 代理嵌入落库，所以媒体不需要另开一条写库窄路。
缺的只是一个把「本地文件 → 内容块 → 入库」做掉的命令行封装，本脚本即该封装。

链路
----
本脚本 → hindsight-api :8888 （retain / 建库） → llama_embed_proxy :8890 （唯一嵌入入口）
        → llama-server :8899 （embeddinggemma-2 + mmproj 双塔）

用法
----
    python memory_media_retain.py --bank kai-mode --text "打卡机换了新的门铃提示音"
    python memory_media_retain.py --bank kai-mode --image D:/shot.png --text "白底红色方块"
    python memory_media_retain.py --bank kai-mode --audio C:/Windows/Media/ding.wav
    python memory_media_retain.py --bank scratch --create-bank --image a.png --audio b.wav
    python memory_media_retain.py --bank kai-mode --video clip.mp4 --frames 4

约束
----
- 音频块必须走 input_audio 语义之外的上层 file 块（hindsight 侧 FileContentBlock），
  不要试图给 8890 传 audio_url，后端不支持。
- 视频需合法 mp4；本机 ffmpeg 若崩溃则先用 ffprobe/mpv 转码，或改为「抽帧 → --image」。
- 不写系统临时目录；抽帧落到 %TEMP% 下本脚本自建的子目录并在结束后清理。
"""

from __future__ import annotations

import argparse
import base64
import math
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid

HINDSIGHT = os.environ.get("HINDSIGHT_URL", "http://127.0.0.1:8888")
TIMEOUT = float(os.environ.get("MEMORY_RETAIN_TIMEOUT", "600"))

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
AUDIO_EXT = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".opus"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


def _http(url: str, method: str = "GET", body=None, timeout: float = TIMEOUT):
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:1200]
    except Exception as e:  # noqa: BLE001 网络层任何异常都按失败回报，不静默
        return -1, repr(e)


def _b64(path: str) -> tuple[str, str]:
    ext = os.path.splitext(path)[1].lower()
    media = mimetypes.guess_type(path)[0] or {
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
        ".flac": "audio/flac",
        ".webm": "video/webm",
    }.get(ext, "application/octet-stream")
    with open(path, "rb") as f:
        return media, base64.b64encode(f.read()).decode("ascii")


def text_block(text: str) -> dict:
    return {"type": "text", "text": text}


def image_block(path: str) -> dict:
    media, data = _b64(path)
    return {"type": "image", "source": {"type": "base64", "media_type": media, "data": data}}


def file_block(path: str) -> dict:
    """音频/其它二进制按文件块提交；hindsight 侧会按 media_type 走对应解码。"""
    media, data = _b64(path)
    return {
        "type": "file",
        "source": {"type": "base64", "media_type": media, "data": data},
        "filename": os.path.basename(path),
    }


def _video_duration(path: str) -> float:
    """视频时长（秒）；ffprobe 缺失或读不到时返回 0，调用方退回 1 秒步长。"""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return 0.0
    try:
        r = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True, timeout=60)
        return float((r.stdout or "").strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0.0


def video_frames(path: str, count: int, workdir: str) -> list[str]:
    """抽帧成图片；本机 ffmpeg 对本项目视频不可用时抛错，交由调用方改用 --image。

    帧位按全时段均匀分布，与 llama_embed_proxy 的 uniform-v2 同一口径：以 1 秒 1 帧为
    基准，视频长于目标帧数时把步长放宽到 时长/帧数，尾段因此也被覆盖。旧实现用
    eq(n,i*30) 取帧，既硬编码 30fps，又只覆盖开头 count 秒。
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("未找到 ffmpeg，无法抽帧；请改用 --image 传已抽好的帧")
    target = max(1, count)
    dur = _video_duration(path)
    if dur > 0:
        step = max(1.0, dur / target)
        n = min(target, max(1, int(math.ceil(dur / step))))
    else:
        step, n = 1.0, target
    out = []
    for i in range(n):
        dst = os.path.join(workdir, "frame_%02d.jpg" % i)
        # -ss 放在 -i 之前是关键帧快速定位，抽缩略图够用，比全片 select 解码快得多。
        cmd = [ffmpeg, "-nostdin", "-loglevel", "error", "-y",
               "-ss", "%.3f" % (i * step), "-i", path, "-frames:v", "1", dst]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode != 0 or not os.path.exists(dst):
            raise RuntimeError("抽帧失败（%s）：%s" % (path, (r.stderr or "").strip()[:300]))
        out.append(dst)
    return out


def ensure_bank(bank: str) -> tuple[bool, str]:
    """库不存在时新建（PUT 是创建语义，GET 只列不建）。"""
    st, body = _http("%s/v1/default/banks/%s" % (HINDSIGHT, bank), "GET", timeout=60)
    if st == 200:
        return True, "已存在"
    st, body = _http("%s/v1/default/banks/%s" % (HINDSIGHT, bank), "PUT", {"name": bank}, timeout=60)
    return (st == 200, "创建 -> %s %s" % (st, str(body)[:200]))


def build_content(args) -> tuple[list[dict], list[str]]:
    blocks: list[dict] = []
    notes: list[str] = []

    if args.text:
        blocks.append(text_block(args.text))

    for p in args.image or []:
        if not os.path.isfile(p):
            raise SystemExit("图片不存在：%s" % p)
        if os.path.splitext(p)[1].lower() not in IMAGE_EXT:
            notes.append("警告：%s 扩展名不在图像白名单，仍按 image 提交" % p)
        blocks.append(image_block(p))

    for p in args.audio or []:
        if not os.path.isfile(p):
            raise SystemExit("音频不存在：%s" % p)
        if os.path.splitext(p)[1].lower() not in AUDIO_EXT:
            notes.append("警告：%s 扩展名不在音频白名单，仍按 file 提交" % p)
        blocks.append(file_block(p))

    for p in args.video or []:
        if not os.path.isfile(p):
            raise SystemExit("视频不存在：%s" % p)
        work = tempfile.mkdtemp(prefix="memory-media-")
        try:
            frames = video_frames(p, args.frames, work)
            for f in frames:
                with open(f, "rb") as fh:
                    media = "image/jpeg"
                    blocks.append({"type": "image", "source": {
                        "type": "base64", "media_type": media,
                        "data": base64.b64encode(fh.read()).decode("ascii")}})
            notes.append("视频 %s 已抽 %d 帧（全时段均匀）转图像块" % (
                os.path.basename(p), len(frames)))
        finally:
            shutil.rmtree(work, ignore_errors=True)

    if not blocks:
        raise SystemExit("没有可提交的内容：至少给 --text / --image / --audio / --video 之一")
    return blocks, notes


def main() -> int:
    ap = argparse.ArgumentParser(description="把本地文本/图片/音频/视频入库到 hindsight 记忆库")
    ap.add_argument("--bank", required=True, help="目标 bank_id，如 kai-mode")
    ap.add_argument("--text", default="", help="随媒体一起提交的说明文本（建议至少一句）")
    ap.add_argument("--image", action="append", help="图片路径，可重复")
    ap.add_argument("--audio", action="append", help="音频路径，可重复")
    ap.add_argument("--video", action="append", help="视频路径，可重复；会按 --frames 抽帧")
    ap.add_argument("--frames", type=int, default=4, help="每个视频抽帧数，默认 4（全时段均匀取样）")
    ap.add_argument("--context", default="", help="入库上下文/来源标注")
    ap.add_argument("--create-bank", action="store_true", help="库不存在时新建")
    ap.add_argument("--dry-run", action="store_true", help="只打印将提交的块类型与大小，不写库")
    args = ap.parse_args()

    blocks, notes = build_content(args)
    for n in notes:
        print(n)

    summary = []
    for b in blocks:
        if b["type"] == "text":
            summary.append("text(%d chars)" % len(b["text"]))
        else:
            summary.append("%s(%s, %d B b64)" % (b["type"], b["source"]["media_type"], len(b["source"]["data"])))
    print("内容块：", " + ".join(summary))

    if args.dry_run:
        print("dry-run，未写库")
        return 0

    if args.create_bank:
        ok, msg = ensure_bank(args.bank)
        print("建库检查：", msg)
        if not ok:
            return 2

    item = {"content": blocks}
    if args.context:
        item["context"] = args.context
    payload = {"items": [item], "request_id": "media-%s" % uuid.uuid4().hex[:12]}

    st, body = _http("%s/v1/default/banks/%s/memories" % (HINDSIGHT, args.bank), "POST", payload)
    print("retain ->", st)
    print(json.dumps(body, ensure_ascii=False, indent=2)[:1500] if isinstance(body, (dict, list)) else str(body)[:1500])
    return 0 if st == 200 else 3


if __name__ == "__main__":
    sys.exit(main())
