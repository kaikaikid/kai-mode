// 唯一外壳：AppShell + 两栏（左导航 / 中工作区）。
// B2（#143）收口：原右栏补充信息栏（Monitor）已随 pageInfo 恒空一并移除，
// 顶栏不再有永不出现的「展开补充信息」开关；外壳定型两栏。
// 布局规范见 docs/governance/domains/design-ui/rules/006-workbench-three-column-layout.md（已同步收口口径）。
import {useEffect, useState} from 'react';
import {AppShell} from '@astryxdesign/core/AppShell';
import {SideNav, SideNavHeading, SideNavItem} from '@astryxdesign/core/SideNav';
import {TopNav, TopNavHeading} from '@astryxdesign/core/TopNav';
import {LayoutContent, HStack} from '@astryxdesign/core/Layout';
import {Button} from '@astryxdesign/core/Button';
import {Text} from '@astryxdesign/core/Text';
import {NAV, ALL_PAGES, HELP_PAGE, resolvePageId, type PageId} from './nav';
import {DATA} from './data/generated';
import {startPassiveRefresh, refreshNow} from './refresh';
import {PAGES} from './pages';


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

  const Page = PAGES[page] ?? PAGES.missing;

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
          <div className="wb-main" id="wb-main" tabIndex={-1}>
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
        </HStack>
      </LayoutContent>
    </AppShell>
  );
}
