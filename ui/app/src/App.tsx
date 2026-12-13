/* kai-mode 统一外壳 · React 版
 * 职责边界：只渲染「壳」（顶栏五入口 + 侧栏分组导航 + 主区插槽）+ 两个基础组件（statCard / tabs）。
 * 页面正文不在这里写，由各页迁移时以 section 形式接入。
 * 数据来源：ui/pages.json（唯一注册表）。样式来源：ui/tokens.css（唯一色板）。
 */
import { useEffect, useMemo, useState } from 'react';
import pages from '../../pages.json';

type Entry = { id: string; label: string; href: string; kind: string };
type NavItem = { id: string; file: string; label: string; artifact?: string };
type NavGroup = { group: string; items: NavItem[] };

const ENTRIES = (pages.entries ?? []) as Entry[];
const NAV = (pages.nav ?? []) as NavGroup[];
const THEME_KEY = 'kai-theme';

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

function StatCard({ value, label, tone = 'ink' }: { value: string; label: string; tone?: 'ink' | 'olive' | 'ochre' | 'wine' }) {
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

function Tabs({ items }: { items: string[] }) {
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
  const [activeEntry, setActiveEntry] = useState(ENTRIES[0]?.id ?? '');
  const navCount = useMemo(() => NAV.reduce((n, g) => n + g.items.length, 0), []);

  return (
    <div className="min-h-screen bg-paper text-ink">
      {/* 顶栏：品牌 + 五入口 + 主题 */}
      <header className="sticky top-0 z-20 border-b border-line bg-paper/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-[var(--container)] items-center gap-6 px-6">
          <div className="flex items-baseline gap-2">
            <span className="text-[length:var(--fs-card-title)] font-semibold tracking-tight">kai-mode</span>
            <span className="font-mono text-[length:var(--fs-label)] uppercase tracking-[0.14em] text-ink-42">ui shell</span>
          </div>
          <nav className="flex items-center gap-1">
            {ENTRIES.map((e) => (
              <button
                key={e.id}
                onClick={() => setActiveEntry(e.id)}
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
        {/* 侧栏：分组导航 */}
        <aside className="w-56 shrink-0">
          <div className="rounded-card bg-card px-4 py-5">
            {NAV.map((g) => (
              <div key={g.group} className="mb-5 last:mb-0">
                <div className="mb-2 font-mono text-[length:var(--fs-label)] uppercase tracking-[0.12em] text-ink-42">{g.group}</div>
                <ul className="space-y-0.5">
                  {g.items.map((it) => (
                    <li key={it.id}>
                      <a
                        href={it.file}
                        className="block rounded-[10px] px-2 py-1.5 text-[length:var(--fs-meta)] text-ink-72 transition hover:bg-soft hover:text-ink"
                      >
                        {it.label}
                        {it.artifact && <span className="ml-1 text-ochre">·</span>}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </aside>

        {/* 主区插槽 */}
        <main className="min-w-0 flex-1">
          <div className="text-[length:var(--fs-label)] uppercase tracking-[0.16em] text-ink-42">统一外壳验证页</div>
          <h1 className="mt-1 text-[length:var(--fs-screen-title)] font-semibold tracking-tight">令牌 + 外壳 + 组件已就位</h1>
          <p className="mt-2 max-w-[52ch] text-[length:var(--fs-body)] text-ink-55">
            本页由 Vite + React 构建为单文件 HTML。色值全部来自 <span className="font-mono text-ink-72">ui/tokens.css</span>，
            导航全部来自 <span className="font-mono text-ink-72">ui/pages.json</span>，构建命令 <span className="font-mono text-ink-72">npm run build:ui</span>。
          </p>

          <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <StatCard value={String(ENTRIES.length)} label="顶栏入口" />
            <StatCard value={String(NAV.length)} label="导航分组" />
            <StatCard value={String(navCount)} label="导航条目" tone="ochre" />
            <StatCard value="45" label="待清退役色值" tone="wine" />
          </div>

          <div className="mt-8 flex items-center gap-3">
            <Tabs items={['概览', '令牌', '接入清单']} />
            <span className="text-[length:var(--fs-meta)] text-ink-42">状态块 / 指标卡 / 标签页三种基础组件</span>
          </div>

          <div className="mt-4 rounded-card bg-card p-6">
            <div className="grid gap-4 sm:grid-cols-3">
              {[
                ['令牌层', 'ui/tokens.css 浅深两套，页面零字面色值'],
                ['注册表层', 'ui/pages.json 四入口 5 条、导航 5 组 12 项'],
                ['组件层', 'mountShell / statCard / stateBlock / tabs']
              ].map(([t, d]) => (
                <div key={t} className="rounded-inner bg-soft px-4 py-3">
                  <div className="text-[length:var(--fs-card-title)] font-medium">{t}</div>
                  <div className="mt-1 text-[length:var(--fs-meta)] text-ink-55">{d}</div>
                </div>
              ))}
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
