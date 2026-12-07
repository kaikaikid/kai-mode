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
