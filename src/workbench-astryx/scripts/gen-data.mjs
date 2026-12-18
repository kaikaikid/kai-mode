#!/usr/bin/env node
// 真源 -> src/data/generated.ts
// 读 ../../registry.json（技能/插件/档位）与 ../../ui/pages.json（导航/挂载入口），
// 生成页面只许引用这里的常量，不许手写数字。
import {existsSync, readFileSync, writeFileSync, mkdirSync, statSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, '..');
const kaiMode = resolve(project, '..', '..');

const registry = JSON.parse(readFileSync(join(kaiMode, 'registry.json'), 'utf8'));
const pages = JSON.parse(readFileSync(join(kaiMode, 'ui', 'pages.json'), 'utf8'));
const profiles = JSON.parse(readFileSync(join(kaiMode, 'manifests', 'install-profiles.json'), 'utf8'));

const skills = registry.skills ?? [];
const plugins = registry.plugins ?? [];

const tierCounts = {};
const skillsByPlugin = {};
for (const skill of skills) {
  const key = skill.plugin ?? 'unknown';
  tierCounts[key] = (tierCounts[key] ?? 0) + 1;
  (skillsByPlugin[key] ??= []).push({name: skill.name, summary: skill.summary ?? ''});
}

const pluginsDetail = plugins
  .map((plugin) => ({
    name: plugin.name,
    displayName: plugin.displayName ?? plugin.name,
    description: plugin.description ?? '',
    version: plugin.version ?? '',
    count: tierCounts[plugin.name] ?? 0,
  }))
  .sort((a, b) => b.count - a.count);

// 旧「结构快照」入口（独立 artifact）的内容已并入工作台自己的「结构」页；
// 生成期打 retired 标记，nav.ts 不再把它渲染成第二个“结构”入口。真源不改。
const RETIRED_NAV_IDS = new Set(['structure']);
const nav = (pages.nav ?? []).map((group) => ({
  group: group.group,
  items: (group.items ?? []).map((item) => ({
    id: item.id,
    label: item.label,
    artifact: item.artifact ?? null,
    file: item.file ?? null,
    status: RETIRED_NAV_IDS.has(item.id) ? 'retired' : item.status ?? null,
  })),
}));

const entries = (pages.entries ?? []).map((entry) => ({
  id: entry.id,
  label: entry.label,
  kind: entry.kind ?? null,
  artifact: entry.artifact ?? null,
  href: entry.href ?? null,
  note: entry.note ?? null,
  status: entry.status ?? null,
}));

// 不用当前时间：那会让每次构建都产生不同字节，刷新守护就会每轮都误判“有变化”而重发版。
// 取两个真源的最后修改时间，源不变则产物字节不变。
const sourceMtime = Math.max(
  statSync(join(kaiMode, 'registry.json')).mtimeMs,
  statSync(join(kaiMode, 'ui', 'pages.json')).mtimeMs,
);

const data = {
  generatedAt: new Date(sourceMtime).toISOString(),
  skills: skills.length,
  plugins: plugins.length,
  tierCounts,
  pluginsDetail,
  pages: nav.reduce((sum, group) => sum + group.items.length, 0),
  nav,
  entries,
  skillNames: skills.map((skill) => skill.name).sort(),
  skillsByPlugin,
  pluginNames: plugins.map((plugin) => plugin.name),
  installProfiles: Object.fromEntries(
    Object.entries(profiles.profiles ?? {}).map(([name, profile]) => [name, profile.skills?.length ?? 0]),
  ),
};

const out = join(project, 'src', 'data', 'generated.ts');
mkdirSync(dirname(out), {recursive: true});
writeFileSync(
  out,
  `// 自动生成：node scripts/gen-data.mjs；不要手改。
// 真源：registry.json（skills ${data.skills} / plugins ${data.plugins}）＋ ui/pages.json（${data.pages} 个导航项）
export const DATA = ${JSON.stringify(data, null, 2)} as const;
export type NavGroup = (typeof DATA.nav)[number];
export type NavItem = NavGroup['items'][number];
`,
  'utf8',
);

console.log(`gen-data: skills=${data.skills} plugins=${data.plugins} pages=${data.pages} -> ${out}`);

// daemon-status.json 是本机运行状态（不入仓，见 .gitignore），但 structure.tsx 构建期 import 它：
// 新机/新克隆缺文件时写一份未启动骨架，refresh-watch 启动后接管真实值。
const daemonPath = join(project, 'src', 'data', 'daemon-status.json');
if (!existsSync(daemonPath)) {
  writeFileSync(
    daemonPath,
    JSON.stringify({alive: false, pid: null, lastHash: '', lastBuiltAt: '', watched: [], checkAt: '', note: 'not started (skeleton by gen-data)'}, null, 2) + '\n',
    'utf8',
  );
  console.log(`gen-data: wrote skeleton daemon-status.json -> ${daemonPath}`);
}
