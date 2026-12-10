---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_a28f914bf47d11f195f5525400f8a581
    ReservedCode1: oZhH0Zj43RzlvcHRsqUP/LuBwp7q+Osq54+eqH9ALKD+layj2PFWjiYzhlaKYARe+nzqqxu30IOOGqxkV9mwzz30fp1WUKli+mySh8FAh3MZOk7HpEcNOM12GSHPxYAsnE6UwU2ATckBkJMa0KeY6EJzFzTXTlFtrZdRyCtjiPUMXMrO81QEpCL6GuY=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_a28f914bf47d11f195f5525400f8a581
    ReservedCode2: oZhH0Zj43RzlvcHRsqUP/LuBwp7q+Osq54+eqH9ALKD+layj2PFWjiYzhlaKYARe+nzqqxu30IOOGqxkV9mwzz30fp1WUKli+mySh8FAh3MZOk7HpEcNOM12GSHPxYAsnE6UwU2ATckBkJMa0KeY6EJzFzTXTlFtrZdRyCtjiPUMXMrO81QEpCL6GuY=
---

# 0056 嵌入后端外置与媒体入库：llama.cpp 计算面、8890 唯一入口、附件走原生 content 块

## Status

**accepted** —— 2026-12-10（改造与实测当日收口）。

本 ADR 把此前只活在会话记忆与本机脚本注释里的嵌入链路，升格为本仓的机械判据：**谁算、从哪进、怎么留**。
它不改代码逻辑，钉的是「以后谁动这条链路必须遵守的四条边界」，以及「llama.cpp 这份非 git 目录凭什么算 kai-mode 的受管资产」。

**accepted 依据（2026-12-10 实测）**

| 项 | 读数 | 钉住的东西 |
|---|---|---|
| 三端在线 | 8899 `llama-server.exe` pid 71300／8890 `llama_embed_proxy.py` pid 75448／8888 Hindsight API 均 LISTENING | 调用链 `8888 → 8890/v1/embeddings → 8899` 是真跑通的，不是配置推演 |
| 多模态四种入参 | text／image／audio／混排在 8890 上全部 `200`，`dim=512`，`L2=1.0000` | 归一化与截断对媒体段同样生效，不只对纯文本 |
| 非法类型 | `audio_url`／`audio` → `400`，文案 `input must be a string, an object with a content array, or an array of those` | 入参口径收窄到白名单，错用当场报，不静默降维 |
| 媒体入库闭环 | `memory_media_retain.py` 烟测 `retain 200`、`input_tokens=4022`、`documents=1`；临时库 `DELETE deleted_count=6` | 「附件 → 事实 → 嵌入 → 落库」是一条真路径，不是设计图 |
| 登记可机读 | `docs/projects-index.md` tools 表第 26 行 llama.cpp；`python scripts/list-projects.py --area tools` 可列出 | 外部目录进仓有唯一登记口径，不靠口头交接 |

## Context

嵌入计算此前由本仓 `engine/memory/hindsight/eg2_embedding_server.py` 承担（torch + sentence-transformers）。
该文件已于 2026-12-07 标 DEPRECATED，改由本机 llama.cpp 的 `llama-server.exe` 承载 GGUF 推理。
迁移带来了三个此前没有的问题：

1. **计算面跑到了仓外**。`D:\kaikaikid\tools\llama.cpp` 不属本仓 git 历史，却是链路必需件；不登记就成了「删掉没人知道该不该删、升级没人知道升了什么」的盲区。
2. **维度与归一化谁负责**说不清。模型原生输出 768 维，下游 Hindsight 库按 512 维建，若每个调用方各自截断，向量空间必然漂移。
3. **多模态入参没有契约**。hindsight 侧接受 `text`／`image`／`file` 内容块，模型侧要的是 `image_url`／`input_audio`，中间这层转换原先只写在代码里，换个实现就会被改坏。

## Decision

### D1 计算面外置：本地 llama.cpp 承担推理，本仓不编译模型运行时

嵌入推理由 `D:\kaikaikid\tools\llama.cpp\llama-server.exe` 承担，作为 8899 后端。
该目录性质按 ADR-0016 D1 归 **tools/ 区一级目录**：**非 git 仓**，含 CUDA 构建 `b13043-6606b17dd`，总大小约 8,674 MB。
启动件为目录内 `start-embed.bat`，参数口径（改动须同步本 ADR）：

```
llama-server.exe -m "models\embeddinggemma-2-Q8_0.gguf"
  --mmproj "models\mmproj-embeddinggemma-2-Q8_0.gguf"
  --embeddings --pooling mean --embd-normalize 2
  -b 2048 -ub 2048 -c 4096 -ngl 99
  --host 127.0.0.1 --port 8899
```

必需件三份：`embeddinggemma-2-Q8_0.gguf`（309,855,456 B，嵌入本体）、`mmproj-embeddinggemma-2-Q8_0.gguf`（554,821,056 B，视觉＋音频投影器）、
`gemma-4-12b-it-qat-q4_0.gguf`（6,975,879,296 B，对话模型，走 `start-chat.bat` 的 8080，与嵌入链路无耦合）。
`-b`／`-ub` 提至 2048 是针对多模态批次（图像 patch、音频 mel 帧一次塞满）的吞吐修正；`-ngl 99` 全量上卡。

升级口径：**目录级替换，不入 git**，替换后必须重跑 `_activity` 探活与三模态冒烟，读数回填本 ADR 验证节。
登记口径：`docs/projects-index.md` tools 表一行；机器读正本 `python scripts/list-projects.py`，
不另建 `map.json`（ADR-0038 已退役该路径）。

### D2 唯一入口：8890 是全库唯一嵌入入口，任何调用方不得直连 8899

`engine/memory/hindsight/llama_embed_proxy.py`（OpenAI 兼容，监听 8890）是**唯一**对外的嵌入入口。
下游（`hindsight-api`、fts、MCP、控制台、临时脚本）一律打 `http://127.0.0.1:8890/v1/embeddings`，禁止把 8899 写进第二处配置。

代理承担三件本仓职责，均**不外包给调用方**：

- **维度**：模型输出 768 维，代理按 MRL 截前 512 维，对外声明 `SERVED_MODEL="eg2-512"`。
- **归一化**：截断后 L2 归一化，`L2=1.0000`；维度不足直接 `400`，不出半条向量。
- **后端映射**：请求里的对外模型名映射为 `BACKEND_MODEL`（默认 `embeddinggemma-2-Q8_0.gguf`）。

失败语义：8899 不可用时 8890 返回 `503`（可由控制台唤醒后重试），**绝不静默返回零向量**——
零向量会让相似度全塌成 0，检索看起来「有结果」，实际全是垃圾。

### D3 多模态入参归一：按 content 块收口，前缀只注入文本段

`input` 统一归一为 wrapped content 数组，规则固定四条：

1. 字符串 → 自动包成单个 `text` 段；
2. 旧式字符串数组 → 向后兼容，同样视为 `text` 段；
3. 对象（含 `content` 数组）→ 原样保留；其他类型 → `400`；
4. 语义前缀只注入 `type=="text"` 段，**纯媒体段原样透传**（给图像加文本前缀会污染视觉塔输入）。

对外发往 8899 的 payload 恒为 `{"model": BACKEND_MODEL, "input": items}` 的数组形态，不再分单条／批量两条代码路径。

模态口径：

| 模态 | 入参写法 | 状态 |
|---|---|---|
| 文本 | `{"type":"text","text":"…"}` | 已验证 |
| 图像 | `{"type":"image_url","image_url":{"url":…}}` | 已验证（后端 modalities `vision:true`，视觉塔 image 224／patch 16） |
| 音频 | `{"type":"input_audio", …}` | 已验证（音频塔 mel 128／proj 512）。**`audio_url`／`audio` 一律 400** |
| 视频 | 不作为原生块承诺；统一抽帧转 `image_url` | **已判死**（2026-12-10 复测）：后端无视频解码路径，真实 mp4 一律后端 `500 Failed to load image or audio file` |

### D4 媒体入库：走 hindsight 原生 content 块，不写 pg0 向量窄路

媒体入库的**唯一路径**是 hindsight 的公开接口，不另开直连库的捷径：

- 建库：`PUT /v1/default/banks/{bank_id}`（**`POST` 建库返回 `405` 是既定行为，不要改接口**）；
- 入库：`POST /v1/default/banks/{bank_id}/memories`，`items[].content` 直接接受 `text`／`image`／`file` 内容块；
- 删除：`DELETE …/memories`，回 `deleted_count`。

媒体以附件留存在库内，由 retain 侧转写为文本事实，再经 8890 嵌入落库。
因此**不存在**也不需要「直连 pg0 写向量」的窄路——那条路绕过了转写与归属，属于 ADR-0010 越权。

落地工具：`engine/memory/hindsight/memory_media_retain.py`。

```
python memory_media_retain.py --bank <id> [--create-bank] [--dry-run]
       [--text …] [--image <path>] [--audio <path>] [--video <path> --frames 4]
```

`--bank` 必填；`--video` 按 `--frames` 抽帧（默认 4）转图像块；`--dry-run` 只回块清单不动库。

### D5 控制台与唤醒不改归属

8891 轻量控制台（`memory_console.py`）持有嵌入侵入式开关与模型切换，属本仓资产；
但**控制台自身不在自己的开关列表里**（关掉自己就没法再开回来）。
`llama_embed_proxy.py` 的唤醒为 single-flight：N 个请求撞到休眠后端时只有一个去驱动控制台，其余在同一事件上阻塞，
避免起两个 `llama-server`。控制台自身 8891 的启停仍走 `.vbs`／`start-memory.ps1`。

## Consequences

- 嵌入链路的四个事实（qd 谁算／从哪进／怎么截／媒体怎么留）各自只有一处正本，改一处就够，不会出现「代码改了文档没改，下一轮照着文档回滚」。
- 仓外目录进受管资产清单后，`llama.cpp` 的占用（约 8.5 GB）与版本号在项目索引里可查，磁盘清理与升级有据。
- 代价：`start-embed.bat` 的参数成为事实上的接口契约，改批次参数必须回写本 ADR；这是有意为之的摩擦。
- 代价：代理对纯媒体段不做前缀注入，若将来引入需要文本引导的跨模态检索，需在 `8890` 增加显式字段，**不得**偷偷改「前缀只注入 text」这条。

## Alternatives

| 方案 | 否决理由 |
|---|---|
| 保留 `eg2_embedding_server.py`（torch）作主力 | 显存与启动成本高，且已验证 llama.cpp 路径四模态通、512 维一致；旧脚本仅留作回滚路径（README 已标 DEPRECATED，回滚点写在启动脚本 `[1/4]` 段） |
| 各调用方自行截断 768→512 | 维度与归一化一旦分散，向量空间必漂移，检索分数不可比 |
| 媒体入库直连 pg0 写向量 | 绕过附件转写与库归属，属越权；且 hindsight 公开接口已原生支持内容块，没有性能理由 |
| 把 llama.cpp 纳入本仓 git | 3 个 GGUF 合计约 7.8 GB，入库违背 ADR-0013（安装载荷不带开发史）与本仓体积纪律 |

## 验证

2026-12-10 实测（改后）：

- 端口：8899 pid 71300、8890 pid 75448、8888／8891 均 LISTENING；8899 `/props` 回 `modalities={vision:true,video:true,audio:true}`、`n_ctx=4096`。
- 嵌入：text／image／audio／混排四类请求在 8890 上全部 `200`，`dim=512`，`L2=1.0000`；非法类型 `400` 且文案如上。
- 媒体入库：`memory_media_retain.py` 烟测 `retain 200`／`input_tokens=4022`／`documents=1`；临时库清理 `DELETE deleted_count=6`。
- 登记：`docs/projects-index.md` tools 表第 26 行；`python scripts/list-projects.py --area tools` 列出该行。
- 回滚路径：`eg2_embedding_server.py` 保留在仓内，启动脚本 `[1/4]` 段为唯一切换点。

## 补测结论（2026-12-10 第二轮，三条未确认项全部落地）

首轮 accepted 时留了三条未确认项，当日补测完毕，结论如下。**三条都由「未确认」变成了机械判据**，后续改动按此验收。

### C1 原生视频：判死，不是「待验」

样本：`imageio-ffmpeg 0.8.2` 内置 ffmpeg 9.0.2 合成真实 H.264 mp4（128×128、8 帧、`yuv420p`、2,151 B；系统 `C:\ffmpeg6.0\bin\ffmpeg.exe` 在本机崩溃 `rc=3221225477`／`0xC0000005`，不可用，改用 pip 内置二进制）。以 `data:video/mp4;base64,…` 三种写法打两跳：

| 请求 | 结果 |
|---|---|
| 8890 `video_url` 块（文本+视频） | `502`，透传后端 `500 Failed to load image or audio file` |
| 8890 纯 `video_url` 块 | `502`，同上 |
| 8899 直连 `video_url` 块 | `500`，同上（确认不是代理转坏的） |
| 对照：同一视频第 0 帧 PNG 走 `image_url` | `200`，直连 `dim=768`、`L2=1.0000` |

**结论**：`modalities.video=true` 只是后端能力位，`llama-server` 侧无视频解码器（错误文案与坏图片完全一致）。视频**永久走抽帧转 `image_url`**，`memory_media_retain.py --video --frames` 是唯一路径，不再尝试原生块。

**遗留动作（本轮未改代码）**：8890 当前把 `video_url` 原样透传，用户看到的是 `502`（语义像「后端挂了」）；按 D3 白名单口径，`video_url` 应与其他非法类型一致直接 `400`，文案指回「视频请抽帧」。属代理入参校验改动，留待下轮。

### C2 `-ub 2048` 满载压测：瓶颈是 token 物理批，不是显存

显存基线 `2,915 MiB`／`16,380 MiB`（RTX 4060 Ti，含 8899 预分配）。六档多模态并发，全程采样 `nvidia-smi`：

| 档 | 图/请求 | 并发 | 结果 | 墙钟 | 显存峰值 |
|---|---|---|---|---|---|
| T1 | 4 | 1 | `200` | 0.27 s | 2,915 MiB（+0） |
| T2 | 8 | 1 | `200` | 0.32 s | 3,043 MiB（+122） |
| T3 | 16 | 1 | `200` | 0.63 s | 3,181 MiB（+138） |
| T4 | 8 | 2 | `200`×2 | 0.47 s | 3,181 MiB（+0） |
| T5 | 8 | 4 | `200`×4 | 0.83 s | 3,177 MiB（+0） |
| T6 | 16 | 4 | `200`×4 | 1.03 s | 3,183 MiB（+0） |

**显存峰值 3,183 MiB，即总量 19.4%，运行期增量 ≤138 MiB，余 13.2 GB。压到 4 并发仍零增长——显存不是约束，永远不会 OOM。**

真正的硬边界在 physical batch。单请求图片数扫描：

| 图数 | 后端 token | 结果 |
|---|---|---|
| 24 | 2,008 | `200` |
| 26 | 2,174 | `500 input (2174 tokens) is too large to process. increase the physical batch size` |
| 40 | 3,336 | `500`，同文案 |

**结论**：224×224 图约 **83.4 token／张**（14×14 patch 加开销），`-ub 2048` 下单请求媒体 token 上限 2048，折合约 **24 张 224px 图**；越界是**整请求 500**，不是截断、不是降级。由此 D1 里 `-b/-ub 2048` 的性质从「吞吐修正」升级为**硬上限契约**：`memory_media_retain.py` 批量入库、多帧抽图、MCP 附件批处理，都必须保证单请求媒体 token ≤2048（约 24 张 224px 图／约 2 分钟音频），超出须在调用侧分批，不得靠调大 `-ub` 掩盖（调大即抬高预分配显存）。

### C3 改造前后纯文本向量：语义等价，但不逐位可复现

旧路径 `eg2_embedding_server.py`（torch + sentence-transformers，权重 `embeddinggemma-2`）对上 `eg2-512` 现网，8 条纯文本样本，逐个比 md5 与几何：

- 形状 `(8,512)`、`L2=1.000000` 两侧一致；
- **逐位 md5 一致 0/8**；
- `cosine 0.99895 ~ 0.99987`，`max|Δ| 2.4e-3 ~ 6.3e-3`；
- 后端确定性复核：同一条文本连打三次，md5 三次完全相同 → 差异来自实现（Q8_0 量化 + mean pooling 数值路径），**不是随机抖动**。

**结论**：向量空间等价（cosine ≥0.9989），但**不可逐位复现**。据此定两条纪律：
① 跨后端迁移的验收只能用 cosine／检索命中率，**不得**用 md5 或 `np.array_equal` 判等价；
② 需要严格复现的场景（回归基线、向量库快照比对）必须锁定后端版本与 `start-embed.bat` 参数，换构建即视为换向量空间，须整库重嵌入。
*（内容由AI生成，仅供参考）*
