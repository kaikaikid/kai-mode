# 把原生 Viewer 接进页面

Viewer 是自成一体的 document：自带样式表、自带脚本、自己管主题与导出。接进宿主页面
有两条路，一条保交互，一条只保首屏。**先选路，再动手**，别在两者之间来回改。

## 一、先量尺寸（每次接入前都量，别凭上次的印象）

拿到 Viewer HTML 后先数这四个数，量完再决定路线：

| 指标 | 本仓实测（`structure.html`） | 判读 |
|---|---|---|
| 整件体积 | 974 181 B | > 300 KB 就不适合逐条改 CSS |
| `<style>` 块 | 4 块（95 / 253 / 3.3 / 3.9 KB） | 含内嵌字体，逐块前缀化代价高 |
| `<script>` 块 | 5 块（1.1 / 21.6 / 2.0 / 24.4 / 488 KB） | 主体逻辑在最后一块，无法拆 |
| `document.getElementById` | 118 次 | >0 就判 Shadow DOM 出局 |
| `document.documentElement` | 40+ 次 | 主题、present、导出状态全挂在这 |
| 元素 id | 211 个（含 `btn-theme` 这类通用名） | 直连宿主页面会撞 id |
| 全局规则 | `:root`、`*{}`、`body{}` 齐备 | 直连会污染整站 |

## 二、两条路

### A 路：保全部交互 —— iframe + `srcdoc`

把 Viewer 原封不动放回它自己的 document 里，宿主只负责摆放。

```html
<iframe class="wb-viewer" title="结构快照交互视图"
        srcdoc="（Viewer 全文，见下方注入法）"></iframe>
```

体积大时不要写进属性，改用懒加载注入：Viewer 全文先存一段 JSON 串，切到该页时再赋
`iframe.srcdoc`。赋值是同步的，无网络请求，仍属单文件交付。

**为什么只能跨 document**：Viewer 的主题切换、present 模式、导出、滚动跟随全部以
`document.documentElement` 为挂载点，还自带 `MutationObserver` 监听该节点上的
`data-embed` / `data-present`。宿主页面只有一个 `<html>`，塞进 `<section>` 或 Shadow
Root 都会让这 40+ 处引用指向宿主根节点——Shadow Root 更是直接让 118 处
`getElementById` 全部落空（Shadow 内部 id 不进 document 索引）。这不是样式问题，
是作用域问题，改样式改不回来。

**三条界面约束靠外层壳保证，不靠 Viewer**：

- 锁左侧导航：侧栏在宿主 DOM 里，iframe 只占内容区，天然不受影响。
- 不跳页：iframe 内一切跳转都发生在框内，宿主 URL 不动。
- 不开新窗：Viewer 自带的导出与分享走 Blob 下载，不触发 `window.open`；如后续版本
  出现，在 iframe 上加 `sandbox` 去掉 `allow-popups` 即可。

**允许的 iframe 只有这一种**：`srcdoc` 自包含、无 `src`、无外链 artifact 地址。禁止
出现指向 `/a/<id>/` 的 iframe——那是套壳，不是内嵌；页与页之间仍然只换 DOM。

### B 路：只要首屏 —— 抽静态 SVG

放弃交互，只把矢量图取出来内联进宿主页。适合放在概览页、邮件、打印稿。

必须做且一步不能少的四件事（漏一件就是页面崩）：

1. 剥掉 `<?xml?>` 与 `<!DOCTYPE>`；
2. 删掉固定的 `width` / `height`，只留 `viewBox`，否则缩放失真；
3. 给 `<svg>` 补 `data-theme="dark"`，否则 `[data-theme="dark"]` 下的配色全部丢失；
4. 把 Viewer `:root` 上的 CSS 变量重挂到 `svg[data-node-ui]` 作用域，不能留在 `:root`
   污染宿主。

做完还有一串正则补丁要对齐（图例文案、图例组 y、viewBox 高度）。**这条路每补一处都在
给自己攒下一次崩**，只建议用于一次性静态导出，不要当作页面主路径。

## 三、选路判据

| 场景 | 选路 |
|---|---|
| 工作台／中控台里的常驻页 | A 路 |
| 要能缩放、切主题、导出图片 | A 路 |
| 概览页一张图、不求交互 | B 路 |
| 交付物要能离线打印 | B 路 |
| 宿主不允许 iframe（有硬性洁癖门禁） | 先改门禁，别改 Viewer |

## 四、接入后必验五项

1. 首屏不塌：切到该页，SVG／画布高度正常，无横向滚动条。
2. 主题可切：点主题按钮，配色整块切换（证明 `data-theme` 挂在 Viewer 自己的根上）。
3. 缩放不糊：滚轮缩放后文字与连线清晰（证明矢量未被位图截断）。
4. 导航不动：在 Viewer 里跳转／切换视图，宿主侧栏选中态与 URL 都不变。
5. 不新窗：导出、分享、外部链接点击，当前窗口页数不增加。

五项里有任何一项不通过，回退到另一条路，不要在中间状态打补丁。
