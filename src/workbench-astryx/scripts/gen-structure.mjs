// 真源 -> src/data/structure-data.json
// 从正本抽取结构页需要、但 registry/pages 里没有的“活数据”：
//   - apps/skills/cast-route/references/members.json（跨模型派活域、成员）
//   - adapters/profiles.json（在岗角色与授权技能）
//   - adapters/role-person-ids.json（角色、入口、职责字段）
//   - manifests/capability-registry.json（已登记到域的技能）
//   - skills/<name>/SKILL.md（frontmatter 的 description/version/updated，活证据文案）
//   - roles/scenes/*.md、roles/presets/*.json、roles/role-instructions/、roles/*.md 契约
//   - manifests/package-layout.json（打包边界）、engine/coding/（fleet 常量与命令面）
//   - roles/memory-bank-policy.md（记忆四层表）、关键源文件台账（内容指纹 sha1 前 8 位，E1 起不含 mtime）
// 不改任何正本，不写模型名，不引入密钥；源内容相同则字节相同，刷新守护不空发版。
import {existsSync, readFileSync, readdirSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, '..');
const kaiMode = resolve(project, '..', '..');

const readJson = (rel) => JSON.parse(readFileSync(join(kaiMode, rel), 'utf8'));

const members = readJson('apps/skills/cast-route/references/members.json');
const profiles = readJson('adapters/profiles.json');
const roleIds = readJson('adapters/role-person-ids.json');
const capability = readJson('manifests/capability-registry.json');

const domains = Object.fromEntries(
  Object.entries(members.domains ?? {}).map(([name, value]) => [
    name,
    {why: value.why ?? '', scenes: value.scenes ?? [], members: value.members ?? []},
  ]),
);

const activeProfiles = (profiles.profiles ?? [])
  .filter((profile) => profile.status === 'active')
  .map((profile) => ({
    profileId: profile.profile_id,
    role: profile.role,
    tier: profile.tier ?? '',
    entry: profile.entry?.kind ?? '',
    skills: profile.skills ?? [],
  }));

const roles = (roleIds.entries ?? [])
  .filter((entry) => entry.status === 'active')
  .map((entry) => ({
    id: entry.person_role_id,
    name: entry.display_name ?? entry.person_role_id,
    defaultEntry: !!entry.default_entry,
    topRouter: !!entry.top_router,
    projectLead: entry.project_lead ?? '',
    status: entry.status,
  }));

const skillDomains = {};
for (const cap of capability.capabilities ?? []) {
  if (cap.kind !== 'skill' || !cap.domain) continue;
  (skillDomains[cap.domain] ??= []).push(cap.id.replace(/^skill\./, ''));
}
for (const key of Object.keys(skillDomains)) skillDomains[key].sort();

// 活证据文案：只取 frontmatter 字段与源文件摘要，不复制正文，不解释正本。
function frontmatterField(text, key) {
  const lines = text.split(/\r?\n/);
  if (lines[0]?.trim() !== '---') return '';
  const end = lines.indexOf('---', 1);
  if (end < 0) return '';
  const block = lines.slice(1, end);
  const index = block.findIndex((line) => new RegExp(`^${key}:`).test(line));
  if (index < 0) return '';
  let value = block[index].replace(new RegExp(`^${key}:\\s*`), '').trim();
  if (!value || value === '>' || value === '|') {
    value = block
      .slice(index + 1)
      .filter((line) => /^\s+/.test(line) || !line.trim())
      .map((line) => line.trim())
      .join(' ')
      .trim();
  }
  return value.replace(/^['"]|['"]$/g, '');
}

function parseDescription(text) {
  const raw = frontmatterField(text, 'description').replace(/\s+/g, ' ').trim();
  const lead = raw.split('触发（')[0].split('触发:')[0].split('触发：')[0].trim();
  const triggerMatch = raw.match(/触发(?:（酒馆）|（通用）|（行业）)?[：:]\s*(.+?)(?=(?:不做)[：:]|$)/);
  const notMatch = raw.match(/不做[：:]\s*(.+)$/);
  return {
    lead: lead || raw,
    triggers: triggerMatch ? triggerMatch[1].split(/[；;]/).map((s) => s.trim()).filter(Boolean) : [],
    not: notMatch ? notMatch[1].split(/[；;，,]/).map((s) => s.trim()).filter(Boolean) : [],
  };
}

// 活证据只留现役技能：四件域壳（warrior／druid／hunter／paladin）已退役进 skills/.retired/，
// 其步骤继任者是 gold 的 playbooks（feature／design／ops／audit），壳本身不再作活证据源。
const evidenceSkills = ['priest', 'gold', 'staff'];
const evidence = {};
for (const name of evidenceSkills) {
  const rel = `skills/${name}/SKILL.md`;
  const path = join(kaiMode, rel);
  const text = readFileSync(path, 'utf8');
  const parsed = parseDescription(text);
  evidence[name] = {
    path: rel,
    version: frontmatterField(text, 'version'),
    updated: frontmatterField(text, 'updated'),
    sha256: createHash('sha256').update(text).digest('hex'),
    ...parsed,
  };
}

const listNames = (rel, keep) => {
  try {
    return readdirSync(join(kaiMode, rel), {withFileTypes: true})
      .filter((entry) => keep(entry))
      .map((entry) => entry.name)
      .sort();
  } catch {
    return [];
  }
};

const sha1_8 = (rel) => {
  try {
    return createHash('sha1').update(readFileSync(join(kaiMode, rel))).digest('hex').slice(0, 8);
  } catch {
    return '—';
  }
};

// A1 场景全量：roles/scenes/*.md（排除 *.task.md 任务书模板）
const scenesFull = listNames('roles/scenes', (e) => e.isFile() && e.name.endsWith('.md') && !e.name.includes('.task.'))
  .map((file) => {
    const text = readFileSync(join(kaiMode, 'roles/scenes', file), 'utf8');
    const preferRaw = frontmatterField(text, 'prefer').replace(/^\[|\]$/g, '');
    return {
      name: frontmatterField(text, 'name') || file.replace(/\.md$/, ''),
      display: frontmatterField(text, 'display'),
      seq: Number(frontmatterField(text, 'seq')) || 999,
      call: frontmatterField(text, 'call'),
      when: frontmatterField(text, 'when'),
      prefer: preferRaw ? preferRaw.split(',').map((s) => s.trim()).filter(Boolean) : [],
      task: frontmatterField(text, 'task'),
      after: frontmatterField(text, 'after'),
      absorbs: frontmatterField(text, 'absorbs'),
      isDefault: frontmatterField(text, 'default') === 'true',
    };
  })
  .sort((a, b) => a.seq - b.seq);

// A2/A3 角色层与团队层：核心协议、角色指令、共享契约（roles/*.md）、输出覆盖层
const protocolFiles = listNames('core/protocol', (e) => e.isFile())
  .map((name) => {
    const text = readFileSync(join(kaiMode, 'core/protocol', name), 'utf8');
    return {name, chars: text.length, sha1: sha1_8(`core/protocol/${name}`)};
  });
const roleLayer = {
  protocolFiles,
  roleInstructions: listNames('roles/role-instructions', (e) => e.isFile() && e.name.endsWith('.md')),
  contracts: listNames('roles', (e) => e.isFile() && e.name.endsWith('.md') && e.name !== 'README.md'),
  overrides: listNames('roles/output-override', (e) => e.isFile() && e.name.endsWith('.output.md')).map((name) => name.replace(/\.output\.md$/, '')),
};

// A4 dispatch preset 全字段（roles/presets/*.json）
const presets = listNames('roles/presets', (e) => e.isFile() && e.name.endsWith('.json'))
  .map((file) => {
    try {
      const p = JSON.parse(readFileSync(join(kaiMode, 'roles/presets', file), 'utf8'));
      return {
        name: p.name ?? file.replace(/\.json$/, ''),
        description: p.description ?? '',
        mode: p.mode ?? '',
        roles: (p.roles ?? []).join('、'),
        lead: p.lead ?? '',
        tier: p.tier ?? '',
        budget: p.budget ? `${p.budget.max_tokens ?? '?'} tokens · ${p.budget.max_minutes ?? '?'} 分钟` : '',
        permissions: (p.permissions ?? []).join('/'),
        posture: p.posture ?? '',
        holder: p.holder ?? '',
        expires: p.expires_at ?? '',
        target: p.target?.project_id ?? '',
        skills: (p.equipment?.skills ?? []).join('、'),
      };
    } catch {
      return {name: file, description: '（解析失败）', mode: '', roles: '', lead: '', tier: '', budget: '', permissions: '', posture: '', holder: '', expires: '', target: '', skills: ''};
    }
  })
  .sort((a, b) => a.name.localeCompare(b.name));

// A5 打包边界与宿主适配
let packageLayout = {repoOnly: [], scaffoldKeys: [], hostPayloadKeys: [], adapters: []};
try {
  const layout = readJson('manifests/package-layout.json');
  packageLayout = {
    repoOnly: (layout.repo_only ?? []).map((item) => (typeof item === 'string' ? item : item?.path ?? JSON.stringify(item))),
    scaffoldKeys: Object.keys(layout.project_scaffold ?? {}),
    hostPayloadKeys: Object.keys(layout.host_payload ?? {}),
    adapters: listNames('adapters', (e) => e.isDirectory()),
  };
} catch {
  // 缺清单时页面该段显示为空，不让生成失败
}

// A6 fleet 内核常量与命令面（口径与旧生成器 build_kai_mode_map.py 一致）
const FLEET_CONSTANTS = [
  ['TERMINAL_PHASES', 'run 终态'], ['ACTIVE_PHASES', 'run 进行态'],
  ['SESSION_MODES', '会话模式'], ['PER_RUN_SESSIONS', '每 run 会话数'],
  ['FLEET_MAX_SHIPS', 'ship 上限'], ['FLEET_MAX_CREW', 'crew 上限'],
  ['TASK_TERMINAL', 'task 终态'], ['TASK_INFLIGHT', 'task 在途'],
  ['BRANCH_PREFIX', '分支前缀'], ['SCHEMA_VERSION', 'run schema'],
  ['TASK_SCHEMA_VERSION', 'task schema'], ['TASK_MAX_WORKERS', 'task 并发上限'],
];
const fleetCore = (() => {
  const dir = 'engine/coding';
  const files = listNames(dir, (e) => e.isFile() && e.name.endsWith('.py'));
  const consts = FLEET_CONSTANTS.map(([key, label]) => {
    for (const file of files) {
      const lines = readFileSync(join(kaiMode, dir, file), 'utf8').split(/\r?\n/);
      const index = lines.findIndex((line) => new RegExp(`^\\s*${key}\\s*=`).test(line));
      if (index >= 0) {
        return {key, label, value: lines[index].split('=')[1].split('#')[0].trim(), src: `${dir}/${file}:${index + 1}`};
      }
    }
    return {key, label, value: '未读取到', src: '—'};
  });
  let subcommands = [];
  try {
    const cli = readFileSync(join(kaiMode, dir, 'cli.py'), 'utf8');
    const found = [
      ...[...cli.matchAll(/add_parser\("([^"]+)"/g)].map((m) => m[1]),
      ...[...cli.matchAll(/_add_rush_parser\([^,]+,\s*"([^"]+)"/g)].map((m) => m[1]),
    ];
    subcommands = [...new Set(found)];
  } catch {
    // cli 缺失时命令面为空
  }
  return {consts, subcommands};
})();

// A7 记忆四层表（roles/memory-bank-policy.md 第一张四列表）
const memoryLayers = (() => {
  try {
    const text = readFileSync(join(kaiMode, 'roles/memory-bank-policy.md'), 'utf8');
    const clean = (cell) => cell.replace(/\*\*/g, '').replace(/`/g, '').trim();
    return text.split(/\r?\n/)
      .filter((line) => line.startsWith('|'))
      .map((line) => line.split('|').slice(1, -1).map(clean))
      .filter((cells) => cells.length >= 4 && ['团队层', '项目层', '人物仓库层', '用户层'].includes(cells[0]))
      .map(([layer, bank, include, exclude]) => ({layer, bank, include, exclude}));
  } catch {
    return [];
  }
})();

// A8 源文件台账（E1/#150 起只留内容指纹 sha1 前 8 位，去掉 mtime——touch 不改变指纹）；
// 旧页浏览器端逐文件校验在统一页改为构建期台账 + 提交对齐行双口径（沙箱读不到本机文件，不做假校验按钮）。
const LEDGER_FILES = [
  'registry.json', 'ui/pages.json',
  'manifests/install-profiles.json', 'manifests/capability-registry.json', 'manifests/package-layout.json',
  'adapters/profiles.json', 'adapters/role-person-ids.json',
  'apps/skills/cast-route/references/members.json',
  ...evidenceSkills.map((name) => `skills/${name}/SKILL.md`),
  'roles/memory-bank-policy.md', 'scripts/downstream-sync.py',
];
const sourceLedger = LEDGER_FILES.filter((rel) => existsSync(join(kaiMode, rel))).map((rel) => ({
  path: rel,
  sha1: sha1_8(rel),
}));

function readAlignment() {
  // 提交对齐状态是本机运行物（logs/ 不入仓）；读不到就给 null，页面显示「暂无记录」。
  // E1（#150）：明确标为本机项——只取 head/digest/red/checks（内容项），不取 at 时间戳：
  // 同一 head 重跑对齐只变 at、内容没变，不该让构建产物字节跟着变。
  try {
    const state = JSON.parse(readFileSync(join(kaiMode, 'logs', 'sync-alignment.json'), 'utf8'));
    return {
      head: state.head ?? '',
      digest: state.digest ?? '',
      red: state.red ?? 0,
      checks: (state.checks ?? []).map((c) => ({name: c.name, status: c.status, detail: c.detail ?? ''})),
    };
  } catch {
    return null;
  }
}

const data = {
  source: 'apps/skills/cast-route/references/members.json',
  observedAt: members.observed_at ?? '',
  installed: members.installed ?? [],
  domains,
  profiles: activeProfiles,
  roles,
  skillDomains,
  evidence,
  alignment: readAlignment(),
  scenesFull,
  roleLayer,
  presets,
  packageLayout,
  fleetCore,
  memoryLayers,
  sourceLedger,
};

writeFileSync(join(project, 'src', 'data', 'structure-data.json'), JSON.stringify(data, null, 2) + '\n', 'utf8');
console.log(
  `gen-structure: domains=${Object.keys(domains).length} installed=${data.installed.length} profiles=${activeProfiles.length} roles=${roles.length} evidence=${Object.keys(evidence).length}`,
);
