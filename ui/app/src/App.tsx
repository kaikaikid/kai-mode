/* kai-mode 统一外壳 · React 版
 * 职责边界：壳（顶栏五入口 + 侧栏分组导航 + 主区插槽 + 站内翻页）+ 两个基础组件（statCard / tabs）。
 * 页面正文：由 scripts/build_manual_spa.py 从 manual/*.html 抽成 ui/app/src/pages/*.html 片段，
 *           本文件按 ui/pages.json 的 nav 注册表挂上 hash 路由，不再有 9 份独立文档。
 * 数据来源：ui/pages.json（唯一注册表）。样式来源：ui/tokens.css（唯一色板）+ src/page.css（正文类）。
 */
import { useCallback, useEffect, useMemo, useState } from 'react';
import pages from '../../pages.json';

type Entry = { id: string; label: string; href: string; kind: string };
type NavItem = { id: string; file: string; label: string; artifact?: string };
type NavGroup = { group: string; items: NavItem[] };
type FlatItem = NavItem & { group: string };

const ENTRIES = (pages.entries ?? []) as Entry[];
const NAV = (pages.nav ?? []) as NavGroup[];
const THEME_KEY = 'kai-theme';

/* 片段集合：构建期由 Vite 内联，运行时零请求 */
const RAW = import.meta.glob('./pages/*.html', { query: '?raw', eager: true, import: 'default' }) as Record<
  string,
  string
>;

const FLAT: FlatItem[] = NAV.flatMap((g) => g.items.map((it) => ({ ...it, group: g.group })));

function fragmentOf(file: string): string | undefined {
  return RAW[`./pages/${file}`];
}

/* hash 路由：#/install → install；#/ 或空 → 第一项 */
function parseHash(): string {
  const raw = window.location.hash.replace(/^#\/?/, '');
  return raw || (FLAT[0]?.id ?? '');
}

function paidOf(id: string): FlatItem | undefined {
  return FLAT.find((it) => it.id === id);
}

function useTheme() {
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    try {
      return (localStorage.getItem(THEME_KEY) as 'light' | 'dark') || 'light';
    } catch {
      return 'light';
    }
  });
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch {
      /* 忽略隐私模式写失败 */
    }
  }, [theme]);
  return { theme, toggle: () => setTheme((t) => (t === 'dark' ? 'light' : 'dark')) };
}

export function StatCard({ value, label, tone = 'ink' }: { value: string; label: string; tone?: 'ink' | 'olive' | 'ochre' | 'wine' }) {
  const toneMap: Record<string, string> = {
    ink: 'text-ink',
    olive: 'text-olive',
    ochre: 'text-ochre',
    wine: 'text-wine'
  };
  return (
    <div className="rounded-inner bg-card px-5 py-4">
      <div className={`font-mono text-[length:var(--fs-number)] leading-none tracking-tight ${toneMap[tone]}`}>{value}</div>
      <div className="mt-2 text-[length:var(--fs-meta)] text-ink-55">{label}</div>
    </div>
  );
}

export function Tabs({ items }: { items: string[] }) {
  const [active, setActive] = useState(0);
  return (
    <div className="rounded-inner bg-card p-1 inline-flex gap-1">
      {items.map((t, i) => (
        <button
          key={t}
          onClick={() => setActive(i)}
          className={`rounded-[10px] px-3 py-1.5 text-[length:var(--fs-meta)] transition ${
            i === active ? 'bg-paper text-ink shadow-[var(--shadow-float)]' : 'text-ink-55 hover:text-ink-72'
          }`}
        >
          {t}
        </button>
      ))}
    </div>
  );
}

export default function App() {
  const { theme, toggle } = useTheme();
  const [route, setRoute] = useState<string>(() => parseHash());

  useEffect(() => {
    const onHash = () => setRoute(parseHash());
    window.addEventListener('hashchange', onHash);
    if (!window.location.hash) window.location.replace('#/');
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [route]);

  const current = paidOf(route) ?? FLAT[0];
  const idx = current ? FLAT.findIndex((it) => it.id === current.id) : -1;
  const prev = idx > 0 ? FLAT[idx - 1] : undefined;
  const next = idx >= 0 && idx < FLAT.length - 1 ? FLAT[idx + 1] : undefined;
  const fragment = current ? fragmentOf(current.file) : undefined;

  const go = useCallback((id: string) => {
    window.location.hash = `#/${id}`;
  }, []);

  /* 顶栏入口 ↔ 站内条目：先按 id 同名对齐（structure/console 就是这种情况），再退回按 href 兜底 */
  const resolveEntry = useCallback(
    (e: Entry) => FLAT.find((it) => it.id === e.id) ?? FLAT.find((it) => e.href === it.file || e.href.endsWith(it.file)),
    []
  );

  const activeEntry = useMemo(() => {
    if (!current) return ENTRIES[0]?.id ?? '';
    const isSelf = (e: Entry) => {
      const t = resolveEntry(e);
      return t?.id === current.id;
    };
    return (ENTRIES.find((e) => e.id === current.id) ?? ENTRIES.find(isSelf))?.id ?? ENTRIES[0]?.id ?? '';
  }, [current, resolveEntry]);

  const entryClick = (e: Entry) => {
    const target = resolveEntry(e);
    if (target) go(target.id);
    else window.open(e.href, '_blank', 'noopener');
  };

  return (
    <div className="min-h-screen bg-paper text-ink">
      <header className="sticky top-0 z-20 border-b border-line bg-paper/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-[var(--container)] items-center gap-6 px-6">
          <a href="#/" className="flex items-baseline gap-2">
            <span className="text-[length:var(--fs-card-title)] font-semibold tracking-tight">kai-mode</span>
            <span className="font-mono text-[length:var(--fs-label)] uppercase tracking-[0.14em] text-ink-42">manual</span>
          </a>
          <nav className="flex items-center gap-1">
            {ENTRIES.map((e) => (
              <button
                key={e.id}
                onClick={() => entryClick(e)}
                className={`rounded-[10px] px-3 py-1.5 text-[length:var(--fs-meta)] transition ${
                  activeEntry === e.id ? 'bg-card text-ink' : 'text-ink-55 hover:text-ink'
                }`}
              >
                {e.label}
                {e.kind === 'artifact' && <span className="ml-1 text-ochre">·</span>}
              </button>
            ))}
          </nav>
          <button
            onClick={toggle}
            aria-label={theme === 'dark' ? '切到浅色' : '切到深色'}
            className="ml-auto rounded-full border border-line px-3 py-1 text-[length:var(--fs-meta)] text-ink-72 hover:border-ink-28"
          >
            {theme === 'dark' ? '浅色' : '深色'}
          </button>
        </div>
      </header>

      <div className="mx-auto flex max-w-[var(--container)] gap-8 px-6 py-8">
        <aside className="w-56 shrink-0">
          <div className="sticky top-20 rounded-card bg-card px-4 py-5">
            {NAV.map((g) => (
              <div key={g.group} className="mb-5 last:mb-0">
                <div className="mb-2 font-mono text-[length:var(--fs-label)] uppercase tracking-[0.12em] text-ink-42">{g.group}</div>
                <ul className="space-y-0.5">
                  {g.items.map((it) => {
                    const on = it.id === current?.id;
                    return (
                      <li key={it.id}>
                        <a
                          href={`#/${it.id}`}
                          aria-current={on ? 'page' : undefined}
                          className={`block rounded-[10px] px-2 py-1.5 text-[length:var(--fs-meta)] transition ${
                            on ? 'bg-soft text-ink' : 'text-ink-72 hover:bg-soft hover:text-ink'
                          }`}
                        >
                          {it.label}
                          {it.artifact && <span className="ml-1 text-ochre">·</span>}
                        </a>
                      </li>
                    );
                  })}
                </ul>
              </div>
            ))}
          </div>
        </aside>

        <main className="min-w-0 flex-1">
          {fragment ? (
            <article className="page" dangerouslySetInnerHTML={{ __html: fragment }} />
          ) : (
            <div className="rounded-card bg-card p-6">
              <div className="font-mono text-[length:var(--fs-label)] uppercase tracking-[0.16em] text-ink-42">{current?.group}</div>
              <h1 className="mt-1 text-[length:var(--fs-screen-title)] font-semibold tracking-tight">{current?.label}</h1>
              <p className="mt-2 max-w-[52ch] text-[length:var(--fs-body)] text-ink-55">
                这一条属于站外入口，正文不在手册内。
              </p>
              {current?.file && (
                <a href={current.file} target="_blank" rel="noreferrer" className="mt-4 inline-block text-[length:var(--fs-body)]">
                  打开 {current.label} →
                </a>
              )}
            </div>
          )}

          {/* 站内翻页：取代原来 9 页各写一份的 nav.pager */}
          <nav className="mt-10 flex items-stretch gap-3 border-t border-line pt-5" aria-label="上一篇与下一篇">
            {prev ? (
              <a href={`#/${prev.id}`} className="flex-1 rounded-inner bg-card px-4 py-3 transition hover:bg-soft">
                <div className="font-mono text-[length:var(--fs-label)] uppercase tracking-[0.12em] text-ink-42">上一篇</div>
                <div className="mt-1 text-[length:var(--fs-body)] text-ink">{prev.label}</div>
              </a>
            ) : (
              <div className="flex-1" />
            )}
            {next ? (
              <a href={`#/${next.id}`} className="flex-1 rounded-inner bg-card px-4 py-3 text-right transition hover:bg-soft">
                <div className="font-mono text-[length:var(--fs-label)] uppercase tracking-[0.12em] text-ink-42">下一篇</div>
                <div className="mt-1 text-[length:var(--fs-body)] text-ink">{next.label}</div>
              </a>
            ) : (
              <div className="flex-1" />
            )}
          </nav>
        </main>
      </div>
    </div>
  );
}
