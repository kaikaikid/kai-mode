# 输出渲染器接口（生成模式）

> 契约唯一家：`roles/output-contract.md`。本文件只定义「生成」模式所需的渲染器接口与降级规则，
> 不定义输出结构、不绑定具体渲染器。宿主细节住适配层；OpenUI 只作一个示例。
> 强约束：渲染器未声明 `language`／`components`／`static_fallback`／`version` 时，生成模式不得启用；宿主只能追加差异，不得另立契约。

## 1. 什么时候进入生成模式

动态布局、多组件组合、复杂数据仪表盘、流式增量渲染。轻量形态够用时一律轻量；生成模式不是默认。

## 2. 渲染器能力声明

宿主或插件注册渲染器时声明：

| 字段 | 必填 | 说明 |
|---|---|---|
| `name` | 是 | 渲染器标识，仅用于日志与选择 |
| `language` | 是 | 生成语言／格式（例如 OpenUI Lang、HTML/SVG） |
| `components` | 是 | 允许的组件白名单；空列表＝只允许纯文本／静态 HTML |
| `static_fallback` | 是 | 无法交互时的静态降级产物（HTML／SVG／图片） |
| `streaming` | 否 | 是否支持增量渲染 |
| `version` | 是 | 接口版本；不兼容版本按缺件登记 |

## 3. 选择与降级

- 契约层只传「形态需求」（布局／组件／数据／流式），不传渲染器名。
- 宿主选第一个能力满足的渲染器；没有满足的，降级 `static_fallback`，再不行降级轻量形态。
- 降级必须保留证据槽与红线；不得为了渲染删证据。

## 4. 示例（非规范）

- OpenUI 本地渲染器：外部仓 ../openui/，MCP `openui-local` 注册在 Magpie，OpenBot 经 `magpie-hub` 取用；
  语言 OpenUI Lang，组件白名单由渲染器声明，静态降级为 HTML。它只是一个实现，契约不依赖它。
- OpenBot 看板 MCP：`openui-local.render_program` 渲染看板页；宿主细节见 `adapters/openbot.md`。

## 5. 安全边界

- 渲染器不得引入未声明的网络请求、脚本或外链；静态降级不得包含敏感数据。
- 生成模式的产物仍按 `card-output` 选型；证据槽必填。
