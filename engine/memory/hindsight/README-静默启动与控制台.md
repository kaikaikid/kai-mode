---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_356d8e12f23411f1837252540072b1e8
    ReservedCode1: KqVHGuIy7WXRDSvtUI4fwqZ3vWIaMlIFe1Rs7RC2pe4TnXHK8o3w0EabGdvvCJq77RiMgmc+2iQWqx8VouwE3hDr91O7DhDDQuVnTEbCCIqVD4PmW2lg3zZRwaggjLRrg+IyGFMcP3U/i1hK98k7IgAngRhZUo+oLNPdr+yFX+c+lAeKsSRWdHw5c0E=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_356d8e12f23411f1837252540072b1e8
    ReservedCode2: KqVHGuIy7WXRDSvtUI4fwqZ3vWIaMlIFe1Rs7RC2pe4TnXHK8o3w0EabGdvvCJq77RiMgmc+2iQWqx8VouwE3hDr91O7DhDDQuVnTEbCCIqVD4PmW2lg3zZRwaggjLRrg+IyGFMcP3U/i1hK98k7IgAngRhZUo+oLNPdr+yFX+c+lAeKsSRWdHw5c0E=
---

# kai-mode 记忆服务 · 静默启动与轻量控制台

## 日常使用

| 想做什么 | 双击 |
| --- | --- |
| 启动整套记忆服务（无黑窗） | `启动记忆服务.vbs` |
| 停止整套记忆服务（无黑窗） | `停止记忆服务.vbs` |
| 看状态 / 管模型 | 浏览器打开 <http://127.0.0.1:8891> |

两个 `.vbs` 用 `powershell -WindowStyle Hidden` 调 `start-memory.ps1`，全程无控制台窗口。
嵌入代理与控制台由 `pythonw.exe`（GUI 子系统，不分配控制台）拉起；API 与审阅 UI 由
`Start-Process -WindowStyle Hidden` 隐藏启动。日志统一写到
`D:\kaikaikid\data\kai-mode\memory\logs`。

## 端口

| 端口 | 服务 | 进程 |
| --- | --- | --- |
| 8899 | llama.cpp 嵌入后端（GGUF, CUDA） | `llama-server.exe` |
| 8890 | 嵌入代理（OpenAI 兼容, 512 维） | `pythonw.exe llama_embed_proxy.py` |
| 8888 | Hindsight API | `start-memory.ps1` 隐藏启动 |
| 8889 | 记忆审阅 UI（原版） | `start-memory.ps1` 隐藏启动 |
| 8891 | **轻量控制台（本页）** | `pythonw.exe memory_console.py` |

调用链：`8888` → `8890/v1/embeddings` → `8899`。8899 挂掉时 8890 返回 503，不会静默出零向量。

## 控制台接口与写动作令牌

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 控制台页面（服务端把写动作令牌注入进页面） |
| GET | `/api/status` | 服务 / 模型 / 空闲策略状态 |
| GET | `/api/models` | 模型清单与当前生效项 |
| GET | `/api/banks` | 代理 `8888 /v1/default/banks`，返回 bank 条数给「记忆条目」卡片 |
| POST | `/api/action` | 写动作（启停、切模型）：**必须带 `X-Kai-Token`** |

写动作令牌只从本机文件读，**不进仓**：

- 默认路径 `%LOCALAPPDATA%\kai-mode\console-token.txt`，首次启动自动生成 32 字节随机串，权限尽量收到 600；
- 可用 `KAI_CONSOLE_TOKEN_FILE` 改路径、`KAI_CONSOLE_TOKEN` 临时覆盖；
- 令牌由 8891 在响应本页 HTML 时注入 `var TOKEN=…`，页面自动带 `X-Kai-Token`，同源页操作无感；
- 令牌读不到 → `POST /api/action` 一律 503，不存在「无令牌即放行」的分支；
- HTML 响应只反射本机同源 Origin，sandbox iframe（`Origin: null`）读不到页面，也就拿不到令牌；
- 由此 magpie 上的静态中控台 artifact 是**只读**的：能看状态，停不了服务、切不了模型；要写动作请开 <http://127.0.0.1:8891>。

**8890 是全库唯一嵌入入口**，任何调用方不得直连 8899。512 维由代理按 MRL 截前 512 维并 L2 归一化，
对外声明模型名 `eg2-512`（后端 GGUF 原生输出 768 维）；维度不足直接 400，不出半条向量。
判据正本：[`docs/adr/0056-embed-backend-and-media-ingest.md`](../../../docs/adr/0056-embed-backend-and-media-ingest.md)。

## 多模态入参

`input` 统一归一为 content 块数组：字符串自动包成单个 `text` 段，旧式字符串数组向后兼容（同样视为 `text`），
对象原样保留，其他类型 400。语义前缀**只注入 `type=="text"` 段**，纯媒体段原样透传。

| 模态 | 写法 | 状态 |
| --- | --- | --- |
| 文本 | `{"type":"text","text":"…"}` | 已验证 |
| 图像 | `{"type":"image_url","image_url":{"url":…}}` | 已验证 |
| 音频 | `{"type":"input_audio", …}` | 已验证；`audio_url`／`audio` 一律 400 |
| 视频 | 不承诺原生块，统一抽帧转 `image_url` | 后端无独立 video 编码器 |

## 媒体入库

走 hindsight 公开接口，不写 pg0 窄路：建库 `PUT /v1/default/banks/{bank}`（`POST` 建库回 405 是既定行为），
入库 `POST …/memories` 的 `items[].content` 直接收 `text`／`image`／`file` 块。媒体以附件留存，
由 retain 侧转写为文本事实后再经 8890 嵌入落库。

```powershell
python memory_media_retain.py --bank <id> [--create-bank] [--dry-run] `
       [--text "…"] [--image <path>] [--audio <path>] [--video <path> --frames 4]
```

`--bank` 必填；`--video` 按 `--frames` 抽帧（默认 4）转图像块；`--dry-run` 只回块清单不动库。

## 计算面归属

8899 的推理由仓外 `D:\kaikaikid\tools\llama.cpp\llama-server.exe` 承担（CUDA 构建 `b13043-6606b17dd`，
**非 git 仓**，约 8,674 MB），按 tools/ 区一级目录登记在
[`docs/projects-index.md`](../../../docs/projects-index.md)，机器读入口 `python scripts/list-projects.py`。
启动参数正本在目录内 `start-embed.bat`：

```
-m models\embeddinggemma-2-Q8_0.gguf --mmproj models\mmproj-embeddinggemma-2-Q8_0.gguf
--embeddings --pooling mean --embd-normalize 2 -b 2048 -ub 2048 -c 4096 -ngl 99
--host 127.0.0.1 --port 8899
```

改参数须同步 ADR-0056；升级按目录级替换，替换后重跑三模态冒烟。

## 控制台能做什么

- **服务**：五个端口的在线状态、PID，每 3 秒自动刷新
- **GPU**：型号、显存占用、利用率（`nvidia-smi`）
- **嵌入式模型**：当前加载的 GGUF、运行时解释器路径、日志目录
- **模型清单**：`models\*.gguf` 全部列出，标注 嵌入 / 对话 / 投影器，一键切换嵌入模型（自动重启 8899 + 8890）
- 按钮：启动 / 重启 / 停止嵌入栈，启动 / 停止记忆服务

单文件、零第三方依赖（只用 Python 标准库 `http.server`），页面内嵌，不引用任何 CDN。
仅监听 `127.0.0.1`。

## 解释器

嵌入代理必须跑在**系统默认 Python** 上，不能走 PATH：

```
C:\Users\Administrator\AppData\Local\Programs\Python\Python312\pythonw.exe
```

PATH 里的 `python` 指向 Marvis runtime（`...\MarvisAgent\...\runtime\python311`），
而 `hindsight-venv` 只用于 Hindsight API 本体。`start-memory.ps1` 里的
`Resolve-EmbedPy` 按 环境变量 → 常见安装路径 顺序解析，找不到就报错，不会静默回退。

改解释器位置：设环境变量 `KAI_EMBED_PYTHON`。

## 状态自检

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File start-memory.ps1 -Status
```

## 回滚

`eg2_embedding_server.py`（torch + sentence-transformers）保留为回滚路径，已标 DEPRECATED 2026-12-07。
改回旧链路只需在 `start-memory.ps1` 的 `[1/4]` 段换回 venv python 启动该脚本。
*（内容由AI生成，仅供参考）*
