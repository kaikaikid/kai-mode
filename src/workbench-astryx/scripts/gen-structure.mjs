// 真源 -> src/data/structure-data.json
// 从正本抽取结构页需要、但 registry/pages 里没有的“活数据”：
//   - skills/cast-route/references/members.json（跨模型派活域、成员）
//   - adapters/profiles.json（在岗角色与授权技能）
//   - adapters/role-person-ids.json（角色、入口、职责字段）
//   - manifests/capability-registry.json（已登记到域的技能）
//   - skills/<name>/SKILL.md（frontmatter 的 description/version/updated，活证据文案）
// 不改任何正本，不写模型名，不引入密钥；源内容相同则字节相同，刷新守护不空发版。
import {readFileSync, writeFileSync, statSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, '..');
const kaiMode = resolve(project, '..', '..');

const readJson = (rel) => JSON.parse(readFileSync(join(kaiMode, rel), 'utf8'));

const members = readJson('skills/cast-route/references/members.json');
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

const evidenceSkills = ['warrior', 'druid', 'hunter', 'paladin', 'priest', 'gold', 'staff'];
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

function readAlignment() {
  // 提交对齐状态是本机运行物（logs/ 不入仓）；读不到就给 null，页面显示「暂无记录」。
  try {
    const state = JSON.parse(readFileSync(join(kaiMode, 'logs', 'sync-alignment.json'), 'utf8'));
    return {
      head: state.head ?? '',
      digest: state.digest ?? '',
      at: state.at ?? '',
      red: state.red ?? 0,
      checks: (state.checks ?? []).map((c) => ({name: c.name, status: c.status, detail: c.detail ?? ''})),
    };
  } catch {
    return null;
  }
}

const data = {
  source: 'skills/cast-route/references/members.json',
  observedAt: members.observed_at ?? '',
  installed: members.installed ?? [],
  domains,
  profiles: activeProfiles,
  roles,
  skillDomains,
  evidence,
  alignment: readAlignment(),
};

writeFileSync(join(project, 'src', 'data', 'structure-data.json'), JSON.stringify(data, null, 2) + '\n', 'utf8');
console.log(
  `gen-structure: domains=${Object.keys(domains).length} installed=${data.installed.length} profiles=${activeProfiles.length} roles=${roles.length} evidence=${Object.keys(evidence).length}`,
);
