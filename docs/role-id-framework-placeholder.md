# kai-mode 人物卡 ID 映射层（2026-11-28）

> 状态：映射层已落地，主键迁移待二阶段。`role_id` 以 Notion 当前冒险团角色卡元数据为准；不是职能模板，不锁 `class_id`。能力由角色掌握，领域只作边界/准入。
> **本页是 2026-11-28 的映射层留档**：人名列与状态以 `adapters/role-person-ids.json` 为唯一正本，本页不另记状态、不承担现行口径。

## 当前常驻角色 ID（当前七席，可依团长决议增员）

- 机器可读唯一入口：`adapters/role-person-ids.json`。
- 本层只登记 `person_role_id ↔ class_id ↔ OpenBot agent id ↔ 状态`，不写入固定席位数。
- 旧 `coordinator` / `researcher` / `architect` / `engineer` / `designer` / `writer` / `reviewer` 只作兼容读，不再作为现行人物身份键。
- 新增成员按映射层追加条目，不改框架核心。

### 名册留档与状态映射（状态正本＝`adapters/role-person-ids.json`）

| 人物 | kai-mode role_id | OpenBot agent id | 正本状态（`adapters/role-person-ids.json`） |
|---|---|---|---|
| 艾莲·乔（鲨鱼妹） | `ellen_joe` | `agent-1232d150-e32b-40d1-8263-30f612424b99` | active（默认入口＋顶层路由，OpenBot 面） |
| 马超 | `machao` | 无（Marvis 宿主面，不投影 CLI 宿主） | pending（默认入口＋顶层路由，Marvis 面） |
| 康娜 | `kona`（现行兼容 `coordinator`） | `agent-4fb58dfe-b359-4c77-9e3c-b82786a2bde4` | active（队长：工程与主线项目） |
| 莱恩·逐星 | `reinhardt` | `agent-8a75b2f8-f31b-452c-b41d-eddb00747bef` | active（队长：Kai-mode） |
| 岸边露伴 | `koichi_araki` | `agent-45b5f8fa-3152-4cdb-843f-0a94ad49a0f3` | active（队长：创作域） |
| 琼恩·雪诺 | `snow` | `agent-ac584b7e-fd1c-4eff-abb5-8c430ad35e7a` | retired（下线待岗，活由临时工按能力包承接） |
| 拉希奥 | `wrathion` | `agent-423534bc-90b7-41d5-85f6-ed4f9cf36e23` | retired（下线待岗） |
| 诺兹多姆 | `nordrassil` | `agent-30bc9422-4107-4038-ba14-c68b7ffbee23` | retired（下线待岗） |
| 可莉 | `kuri` | `agent-8eb5fdea-bd45-4ffe-bde1-ac369733b6a7` | retired（原 engineer 席位） |
| 提里奥·弗丁 | `tirion` | 无 | retired（席位 vacant，沿用新名布莱恩·铜须） |

> 旧草稿中的 `reinhardt_starfall`、`snow_watcher` 等命名不再作为权威；本页与 OpenBot 本机团队名册（不属本仓路径） 同步。

## 说明

- `role_id` 是人物卡 ID，回答“是谁”。
- 不再锁 `class_id`；角色可掌握多项能力，领域只作边界/准入。
- 机器可读层已落地；`roles/canon`、`roles/persona`、`roles/skins` 的主键随 v8 一并退役（目录已移入隔离区），
  人物身份键唯一写点是 `adapters/role-person-ids.json`，`registry` 侧改为 `roles/registry/profile-registry/v1.json`。
- 渲染口已支持 `person_role_id` 别名；`kona → coordinator` 显式兼容可用，其余新 `role_id` 仍需先补 `compatibility_role_id` 或完成主键迁移。
