#!/usr/bin/env node
// 真源 -> src/data/generated.ts
// 读 ../../registry.json（技能/插件/档位）与 ../../ui/pages.json（导航/挂载入口），
// 生成页面只许引用这里的常量，不许手写数字。
import {existsSync, readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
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

const nav = (pages.nav ?? []).map((group) => ({
  group: group.group,
  items: (group.items ?? []).map((item) => ({
    id: item.id,
    label: item.label,
    artifact: item.artifact ?? null,
    file: item.file ?? null,
    status: item.status ?? null,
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

// E1（#150）：产物版本源改内容哈希，不用文件 mtime、不用当前时间——
// touch 真源（只改 mtime）不改变产物字节；内容真变了哈希才变，守护才发版。
const sourceHash = createHash('sha256')
  .update(readFileSync(join(kaiMode, 'registry.json')))
  .update(readFileSync(join(kaiMode, 'ui', 'pages.json')))
  .update(readFileSync(join(kaiMode, 'manifests', 'install-profiles.json')))
  .digest('hex');

const data = {
  sourceHash,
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
