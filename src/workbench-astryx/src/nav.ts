// 唯一页面表：导航与页面路由都读这里；页面清单来自 generated.ts 的真源，
// 分组顺序在下面这一处定义（4 组，两层，不做第三层）。
import {DATA} from './data/generated';

export type PageId = string;

export interface NavEntry {
  id: PageId;
  label: string;
  artifact: string | null;
  file: string | null;
  status?: string | null;
}

export interface NavGroupEntry {
  group: string;
  items: NavEntry[];
}

const sourcePages: NavEntry[] = [
  ...DATA.nav.flatMap((group) =>
    group.items
      // 已并入其他工作台页的旧入口不进导航（如独立「结构快照」artifact）。
      .filter((item) => item.status !== 'retired')
      .map((item) => ({id: item.id, label: item.label, artifact: item.artifact, file: item.file, status: item.status})),
  ),
  ...DATA.entries
    .filter((entry) => entry.artifact && !DATA.nav.some((group) => group.items.some((item) => item.id === entry.id)))
    .map((entry) => ({id: entry.id, label: entry.label, artifact: entry.artifact, file: entry.href, status: entry.status})),
];

const byId = new Map(sourcePages.map((page) => [page.id, page]));

// 4 组 9 个导航页（加顶栏「遇到问题」共 10 页）：2026-12-17「一壳多页」口径。
// 合并关系：开票与施工+看进度→使用；创作体系+其他能力→创作与其它；技能速查+插件与装配→技能与插件；看板+中控台→看板与中控。
// 「遇到问题」不进导航，由顶栏帮助入口进入。
const GROUP_ORDER: {group: string; ids: string[]}[] = [
  {group: '上手', ids: ['what', 'install']},
  {group: '日常', ids: ['tickets', 'studio']},
  {group: '能力', ids: ['skills', 'make-agent-input']},
  {group: '现场', ids: ['structure', 'console', 'board']},
];

// 工作台导航用短标签；ui/pages.json 的 label 是给旧手册导航写的，这里只覆盖显示，不改真源。
const LABEL_OVERRIDES: Record<string, string> = {
  what: '总览',
  install: '上手',
  tickets: '使用',
  studio: '创作与其它',
  skills: '技能与插件',
  'make-agent-input': '造 agent',
  structure: '结构',
  console: '记忆',
  board: '看板与中控',
};

export const NAV: NavGroupEntry[] = GROUP_ORDER.map(({group, ids}) => ({
  group,
  items: ids
    .map((id) => byId.get(id))
    .filter((page): page is NavEntry => !!page)
    .map((page) => ({
      ...page,
      label: LABEL_OVERRIDES[page.id] ?? page.label,
      // 记忆页已是工作台原生页，旧 artifact 的退役状态不带到导航上。
      status: page.id === 'console' ? null : page.status,
    })),
}));

export const ALL_PAGES: NavEntry[] = NAV.flatMap((group) => group.items);

export const HELP_PAGE: NavEntry =
  byId.get('troubleshoot') ?? {id: 'troubleshoot', label: '遇到问题', artifact: null, file: null};

// 现场页：在主区用 iframe 打开的实时视图，也在左导航里。
export const LIVE_IDS = new Set(['structure', 'console', 'console-center', 'board']);

export const LIVE_PAGES: NavEntry[] = ALL_PAGES.filter(
  (page) => LIVE_IDS.has(page.id) && page.artifact,
);

export function isLive(page: NavEntry | null | undefined): boolean {
  return !!page && LIVE_IDS.has(page.id) && !!page.artifact;
}

// 页面补充信息：监视器只显示这些，没有就折叠。
export function pageInfo(page: NavEntry | null): {label: string; value: string}[] {
  if (!page) return [];
  // 现场页已在正文里给出入口或原生内容，信息栏不再重复；只给仍靠入口卡的页。
  if (!['console', 'console-center', 'board'].includes(page.id)) return [];
  const entry = DATA.entries.find((item) => item.id === page.id);
  const rows: {label: string; value: string}[] = [{label: '页面', value: `${page.label}（${page.id}）`}];
  if (page.artifact) rows.push({label: 'Artifact', value: page.artifact});
  if (entry?.note) rows.push({label: '说明', value: entry.note});
  if (entry?.href) rows.push({label: '地址', value: entry.href});
  if (isLive(page)) rows.push({label: '提示', value: '现场页：需要本机进程在跑（magpie 3425 / 记忆 8891）。'});
  return rows.length > 1 ? rows : [];
}
