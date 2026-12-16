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
    group.items.map((item) => ({id: item.id, label: item.label, artifact: item.artifact, file: item.file, status: item.status})),
  ),
  ...DATA.entries
    .filter((entry) => entry.artifact && !DATA.nav.some((group) => group.items.some((item) => item.id === entry.id)))
    .map((entry) => ({id: entry.id, label: entry.label, artifact: entry.artifact, file: entry.href, status: entry.status})),
];

const byId = new Map(sourcePages.map((page) => [page.id, page]));

// 4 组：上手 / 日常 / 能力 / 现场。「遇到问题」不进导航，由顶栏帮助入口进入。
const GROUP_ORDER: {group: string; ids: string[]}[] = [
  {group: '上手', ids: ['what', 'install']},
  {group: '日常', ids: ['tickets', 'progress']},
  {group: '能力', ids: ['studio', 'others', 'skills', 'plugins', 'make-agent-input']},
  {group: '现场', ids: ['structure', 'console', 'console-center', 'board']},
];

export const NAV: NavGroupEntry[] = GROUP_ORDER.map(({group, ids}) => ({
  group,
  items: ids.map((id) => byId.get(id)).filter((page): page is NavEntry => !!page),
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
