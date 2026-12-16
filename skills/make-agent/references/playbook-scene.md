---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_baa6daaaf5f411f1b65e52540072b1e8
    ReservedCode1: V9VRrQWezvuX70u/45Rwg+hHSvitNCZTLmCgsOPGWt33ACPqNt663TJp7snFs2qVZ9CGUp1VJ1QHQ2ocBa+vgrdqBFO2C3iKDMYO4iFyONXcyreH/+FfGvwl8Lu+GT6byUZLstBIzLnsjdBRxK/R0S/TN242rz/B9xQOXnUdVsqpH7uO9lblXBBzB1w=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_baa6daaaf5f411f1b65e52540072b1e8
    ReservedCode2: V9VRrQWezvuX70u/45Rwg+hHSvitNCZTLmCgsOPGWt33ACPqNt663TJp7snFs2qVZ9CGUp1VJ1QHQ2ocBa+vgrdqBFO2C3iKDMYO4iFyONXcyreH/+FfGvwl8Lu+GT6byUZLstBIzLnsjdBRxK/R0S/TN242rz/B9xQOXnUdVsqpH7uO9lblXBBzB1w=
---

# 设计场景：只写「这一趟走哪条路」

> 一条 playbook 对一层。场景层产出 = 一张路由卡：调哪个域、偏好哪些能力、吃掉哪个旧模板。

## 产出物清单

| # | 产出 | 落点 | 上限 |
|---|---|---|---|
| 1 | 场景卡（元数据） | `roles/scenes/<scene>.md` | 十键齐，正文 ≤20 行 |
| 2 | 场景正文卡（仅当有读取者） | `roles/scenes/<scene>.task.md` | 无 frontmatter，只写怎么干；没有读取者的不建 |
| 3 | 注册表 `scene` 字段回填 | `manifests/capability-registry.json` | 与卡名一致 |

> 一卡两件、一个语义一个家：`.md` 说这一趟走哪条路（元数据，给路由读），`.task.md` 说怎么干（正文，进提示词）。
> 正文不塞进 `.md`，是因为十键卡的正文上限 20 行，装不下判词口径与回执字段。
> 正文卡只在确有读取者的场景才建，建了没人读就是幽灵文本，比缺卡更难查。

## 十键（顺序固定，首键必须是 `seq`）

| 键 | 取值 | 判据 |
|---|---|---|
| `seq` | int 1–7 | 全仓唯一；**首键**；写 `no` 会被 YAML 1.1 判成布尔 `False` |
| `name` | 与文件名同 stem | `ask` / `plan` / `work` / `design` / `ops` / `govern` / `review` |
| `display` | 二字中文 | 询问／规划／施工／设计／运维／治理／审查 |
| `default` | 布尔 | 全仓只有 `ask` 为 `true` |
| `call` | 接手者 | 域壳（`warrior` / `druid` / `hunter` / `paladin`）之一；不分域的入口场景填入口/能力名，现例：`ask`→`gold`、`plan`→`staff` |
| `when` | 一句触发条件 | 写「什么情况下走这条」，不写「怎么干」 |
| `prefer` | 数组 | 每项都能在登记册查到：本仓技能查 `registry.json`，按名调用的上游件查 `manifests/method-upstream.json`（两处并集）；顺序即优先级 |
| `task` | 一句 | 产出什么 ＋ 不产出什么，同句写全 |
| `after` | 一句 | 东西交回谁、下一步归谁 |
| `absorbs` | 一个旧模板名（职责） | 一个职责只被一张卡吃掉 |

## 写法三条

1. `when` 判的是入口：不动文件→ask，出稿→design，落码→work，盘点→govern，巡检→ops，判词→review。
2. `prefer` 里放的是能力名，不是域内细则；细则不在这层出现。
3. `absorbs` 只收旧职业模板，不许借它复活职业层。 <!-- canon:allow-retired -->

## 验收命令

```text
python -c "import glob,yaml;EXP={'seq','name','display','default','call','when','prefer','task','after','absorbs'};fs=[f for f in glob.glob('roles/scenes/*.md') if not f.endswith('.task.md')];bad=[];[bad.append((f,yaml.safe_load(open(f,encoding='utf-8').read().split('---')[1]))) for f in fs if set(yaml.safe_load(open(f,encoding='utf-8').read().split('---')[1]))!=EXP];print('FAIL',bad) if bad else print('PASS 键集一致')"
python scripts/check-registry.py
```

期望：七份键集都等于上表十键、`seq` 为 int 且取 1–7、无布尔键；`check-registry.py` rc=0。

`check-registry.py` 六项不校验 `prefer`（它只管能力登记册自身）；`prefer` 的合法名按上表并集核对：`registry.json` 的本仓技能 ∪ `manifests/method-upstream.json` 的按名调用上游件，已接的专用 MCP 名（如 `open-code-review`）直接写。

## 三条常见填错

- **首键写 `no`**：YAML 1.1 解析成 `False: 1`，字符串键读不到，等于整卡失效。
- **`call` 写成偏好能力**：`call` 是这趟交给谁接手（域壳或入口能力，现例 `ask`→`gold`、`plan`→`staff`）；具体偏好放 `prefer`。
- **多个 `default: true` 或 `absorbs` 重叠**：默认场景只能一个，一个职责只能被一张卡吃掉。
*（内容由AI生成，仅供参考）*
