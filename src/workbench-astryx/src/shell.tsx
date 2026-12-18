// 唯一外壳：AppShell + 三栏（左导航 / 中工作区 / 右监视器）。
// 三栏规范见 docs/governance/domains/design-ui/rules/006-workbench-three-column-layout.md。
import {useEffect, useState} from 'react';
import {AppShell} from '@astryxdesign/core/AppShell';
import {SideNav, SideNavHeading, SideNavItem} from '@astryxdesign/core/SideNav';
import {TopNav, TopNavHeading} from '@astryxdesign/core/TopNav';
import {LayoutContent, HStack} from '@astryxdesign/core/Layout';
import {Button} from '@astryxdesign/core/Button';
import {Text} from '@astryxdesign/core/Text';
import {NAV, ALL_PAGES, HELP_PAGE, pageInfo, resolvePageId, type PageId} from './nav';
import {DATA} from './data/generated';
import {Monitor} from './monitor';
import {startPassiveRefresh, refreshNow} from './refresh';
import {PAGES} from './pages';

const MONITOR_OPEN_KEY = 'wb.monitor.open';

// magpie 的查看器把页面放在不带 allow-same-origin 的沙箱 iframe 里，
// 此时访问 localStorage 会抛 SecurityError，必须容错，否则整页白屏。
const store = {
  get(key: string): string | null {
    try {
      return window.localStorage.getItem(key);
    } catch {
      return null;
    }
  },
  set(key: string, value: string): void {
    try {
      window.localStorage.setItem(key, value);
    } catch {
      // 沙箱里没有存储，本次会话内用默认值即可。
    }
  },
};

// B1（#142）：URL hash 是路由真源——#page-<id> 决定当前页，点导航改 hash，
// 刷新保持本页，浏览器后退/前进靠 hashchange 回到上一页。非 page- 前缀的 hash
// 是结构页内部锚点（#structure-*、卡片 id），外壳不认、不抢。
function hashPageId(): string | null {
  const hash = window.location.hash;
  if (!hash.startsWith('#page-')) return null;
  return hash.slice('#page-'.length) || null;
}

function initialPage(): PageId {
  try {
    return resolvePageId(hashPageId()) ?? ALL_PAGES[0]?.id ?? 'what';
  } catch {
    return ALL_PAGES[0]?.id ?? 'what';
  }
}

export function Shell() {
  const [page, setPage] = useState<PageId>(initialPage);
  const [updateAvailable, setUpdateAvailable] = useState(false);
  const [monitorOpen, setMonitorOpen] = useState<boolean>(
    () => store.get(MONITOR_OPEN_KEY) !== '0',
  );

  // B3（#144）：检测到新版本只亮提示条，不自动 reload；点提示条才更新，手动刷新按钮不变。
  useEffect(() => startPassiveRefresh(() => setUpdateAvailable(true)), []);

  // 挂载时若 hash 是别名页，把地址栏改成规范页（replaceState 不触发 hashchange、不留重复历史项）；
  // 之后每次 hash 变化（含后退/前进）都按 resolvePageId 收敛后切页。
  useEffect(() => {
    const syncFromHash = () => {
      const raw = hashPageId();
      if (raw === null) return;
      const canonical = resolvePageId(raw);
      if (!canonical) return;
      if (raw !== canonical) {
        try { window.history.replaceState(null, '', `#page-${canonical}`); } catch { /* 沙箱不可写时只切页 */ }
      }
      setPage(canonical);
    };
    syncFromHash();
    window.addEventListener('hashchange', syncFromHash);
    return () => window.removeEventListener('hashchange', syncFromHash);
  }, []);

  const navigate = (id: string) => {
    const canonical = resolvePageId(id) ?? id;
    const target = `#page-${canonical}`;
    if (window.location.hash === target) {
      setPage(canonical);
      return;
    }
    // 改 hash 后由 hashchange 统一切页（单一真源）；沙箱里 hash 不变时兜底直切。
    window.location.hash = target;
    if (hashPageId() === canonical) setPage(canonical);
  };

  useEffect(() => {
    store.set(MONITOR_OPEN_KEY, monitorOpen ? '1' : '0');
  }, [monitorOpen]);

  const Page = PAGES[page] ?? PAGES.missing;
  const current =
    ALL_PAGES.find((item) => item.id === page) ?? (page === HELP_PAGE.id ? HELP_PAGE : null);
  const hasInfo = pageInfo(current).length > 0;
  const monitorHasContent = monitorOpen && hasInfo;

  return (
    <AppShell
      height="fill"
      contentPadding={0}
      topNav={
        <TopNav
          heading={<TopNavHeading heading="kai-mode 工作台" />}
          label="kai-mode 工作台顶栏"
          endContent={
            <HStack gap={2} vAlign="center">
              <Button size="sm" variant="ghost" label="遇到问题" onClick={() => navigate(HELP_PAGE.id)} />
              <Text type="supporting">
                技能 {DATA.skills} · 插件 {DATA.plugins} · 导航 {ALL_PAGES.length + 1} 页（工作台内部页）
              </Text>
              <Button size="sm" variant="ghost" label="手动刷新" onClick={() => void refreshNow()}>
                手动刷新
              </Button>
              {hasInfo && (
                <Button
                  size="sm"
                  variant="ghost"
                  label={monitorHasContent ? '收起补充信息' : '展开补充信息'}
                  onClick={() => setMonitorOpen((open) => !open)}
                />
              )}
            </HStack>
          }
        />
      }
      sideNav={
        <SideNav
          aria-label="工作台导航"
          collapsible={{hasButton: true, buttonLabel: '折叠导航'}}
          resizable={{defaultWidth: 240, minWidth: 180, maxWidth: 420}}
        >
          {NAV.map((group) => (
            <div key={group.group}>
              <SideNavHeading heading={group.group} />
              {group.items.map((item) => (
                <SideNavItem
                  key={item.id}
                  label={item.label}
                  href={`#page-${item.id}`}
                  isSelected={page === item.id}
                  endContent={item.status === 'retired' ? <Text type="supporting">待退役</Text> : undefined}
                  onClick={(event) => {
                    event.preventDefault();
                    navigate(item.id);
                  }}
                />
              ))}
            </div>
          ))}
        </SideNav>
      }
    >
      <LayoutContent>
        <HStack gap={0} height="100%" minHeight={0}>
          <div style={{flex: 1, minWidth: 320, overflow: 'auto', padding: 24}} id="wb-main" tabIndex={-1}>
            <div style={{maxWidth: 1100}}>
              {updateAvailable && (
                <div className="wb-update-banner" role="status">
                  <Text>有新版本，点此更新：刷新页面即可拿到新内容；不点也不会打断你正在填的内容。</Text>
                  <Button size="sm" variant="secondary" label="点此更新" onClick={() => window.location.reload()} />
                </div>
              )}
              <Page />
            </div>
          </div>
          {monitorHasContent && <Monitor page={current} />}
        </HStack>
      </LayoutContent>
    </AppShell>
  );
}
