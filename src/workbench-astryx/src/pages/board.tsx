// 看板：运行时直取 8892 /api/board 活数据全量（卡 20261217-04）；构建期快照仅兜底，见 src/liveBoard.ts。
// 数据由合并页（BoardControlPage）统一取一次后传入，刷新时看板与下方中控段同步更新。
import {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';
import {HStack} from '@astryxdesign/core/HStack';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {BOARD_LIVE_URL, type LiveBoardState, type LiveCard} from '../liveBoard';
import {MiniTable, Note, PageTitle, Section} from '../ui/blocks';

const BOARD_ARTIFACT = 'v2zdgzxzgs57bqa7z75e6pf7da';
const BOARD_SERVICE = 'http://127.0.0.1:8892';

function Stat({value, label}: {value: number | string; label: string}) {
  return (
    <VStack gap={0}>
      <Text size="4xl" weight="semibold" hasTabularNumbers>
        {value}
      </Text>
      <Text color="secondary">{label}</Text>
    </VStack>
  );
}

export function BoardPage({embedded = false, board}: {embedded?: boolean; board: LiveBoardState}) {
  const {live, origin, error, refetch} = board;
  const [query, setQuery] = useState('');
  const [view, setView] = useState<'board' | 'list'>('board');
  const [openCards, setOpenCards] = useState<Record<string, boolean>>({});
  const [refreshing, setRefreshing] = useState(false);
  const keyword = query.trim().toLowerCase();
  const matches = (card: LiveCard) =>
    !keyword || [card.no, card.title, card.owner, card.persona, card.milestone, card.why, card.labels].join(' ').toLowerCase().includes(keyword);
  // 主线阶段 + 旁支两列（可领/已派未动）一起渲染与搜索：在办总数对得上，不再有看不见的卡。
  const allLanes = [
    ...live.lanes.map((lane) => ({...lane, off: false})),
    ...live.offLanes.map((lane) => ({...lane, off: true})),
  ];
  const filteredLanes = allLanes.map((lane) => ({...lane, cards: lane.cards.filter(matches)}));
  const filteredCount = filteredLanes.reduce((sum, lane) => sum + lane.cards.length, 0);
  const refresh = async () => {
    setRefreshing(true);
    try {
      await fetch(`${BOARD_SERVICE}/api/refresh`, {cache: 'no-store'});
    } catch {
      // 服务不可达时只重读本地数据，页面已有降级提示
    }
    refetch();
    setRefreshing(false);
  };
  const cardKey = (card: LiveCard, index: number) => card.uid || `${card.no}-${card.title}-${index}`;
  const toggleCard = (key: string) => setOpenCards((prev) => ({...prev, [key]: !prev[key]}));
  return (
    <VStack gap={6}>
      <PageTitle
        title="看板"
        lede="每张卡的阶段、负责人和更新时间，一屏看完。"
        meta={`${origin === 'runtime' ? '实时数据' : '构建快照兜底'} · 来源：${live.source || '不可用'} · 由看板服务聚合`}
        embedded={embedded}
      />

      {!live.ok && <Note status="error" title="读不到看板数据">看板服务没在跑，或接口拒绝。打开原看板即可。</Note>}
      {live.ok && origin === 'snapshot' && error && (
        <Note status="warning" title="活数据取不到，已回退构建快照">
          {`运行时请求失败：${error}。当前数字来自构建期快照，可能不是最新。`}
        </Note>
      )}
      {live.ok && live.degraded && (
        <Note status="warning" title="部分数据降级">
          {live.degraded}
        </Note>
      )}

      <HStack gap={8} vAlign="end">
        <Stat value={live.total} label="总卡" />
        <Stat value={live.openTotal} label="在办" />
        <Stat value={live.closedTotal} label="已收尾" />
        <Stat value={live.lanes.length} label="阶段" />
      </HStack>

      <div className="wb-board-toolbar">
        <div className="wb-board-tools">
          <input
            type="search"
            className="wb-filter-input"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="搜票号 / 标题 / 里程碑 / 负责角色 / 判据…"
            aria-label="搜索看板卡"
          />
          <Button size="sm" variant={view === 'board' ? 'secondary' : 'ghost'} label="看板视图" onClick={() => setView('board')} />
          <Button size="sm" variant={view === 'list' ? 'secondary' : 'ghost'} label="列表视图" onClick={() => setView('list')} />
          <Button size="sm" variant="ghost" label={refreshing ? '刷新中…' : '刷新'} isDisabled={refreshing} onClick={() => void refresh()} />
          {keyword && (
            <Button size="sm" variant="ghost" label="清除筛选" onClick={() => setQuery('')} />
          )}
        </div>
        <Text color="secondary">
          显示 {filteredCount} / {live.total} 张
          {keyword ? `（筛选：${query.trim()}）` : ''}
        </Text>
      </div>

      {view === 'board' ? (
        <Section
          title="阶段"
          description="主线五阶段在前，旁支两列（可领 / 已派未动）在后；每列自己滚动，页面不再被长列拉长。点卡片标题展开细节。"
        >
          <div className="wb-lane-row">
            {filteredLanes.map((lane) => (
              <div className="wb-lane-col" key={lane.key}>
                <div className="wb-lane-head">
                  <Text weight="semibold">{lane.label}</Text>
                  <Text color="secondary" hasTabularNumbers>
                    {lane.cards.length}
                  </Text>
                  {lane.off && <span className="wb-lane-off">旁支</span>}
                </div>
                {lane.cards.map((card, index) => {
                  const key = cardKey(card, index);
                  const expanded = !!openCards[key];
                  const meta = [card.no, card.owner || card.persona || '未派', card.updated]
                    .filter(Boolean)
                    .join(' · ');
                  return (
                    <div className="wb-card-item" key={key}>
                      <button type="button" className="wb-card-title" onClick={() => toggleCard(key)} aria-expanded={expanded}>
                        <span aria-hidden="true">{expanded ? '▾ ' : '▸ '}</span>
                        {card.title}
                      </button>
                      <Text type="supporting">{meta}</Text>
                      {expanded && (
                        <div className="wb-card-detail">
                          {card.why && <Text type="supporting">判据/备注：{card.why}</Text>}
                          {card.milestone && <Text type="supporting">里程碑：{card.milestone}</Text>}
                          {card.labels && <Text type="supporting">标签：{card.labels}</Text>}
                          {card.persona && <Text type="supporting">角色：{card.persona}</Text>}
                          {card.url && (
                            <Link href={card.url} target="_blank" rel="noopener">
                              打开票面
                            </Link>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
                {lane.cards.length === 0 && <Text type="supporting">空</Text>}
              </div>
            ))}
          </div>
        </Section>
      ) : (
        <Section title="全部卡（列表）">
          <MiniTable
            head={['票', '标题', '阶段', '负责', '更新', '状态']}
            rows={filteredLanes.flatMap((lane) => lane.cards.map((card) => [card.no, card.title, lane.label, card.owner || card.persona || '未派', card.updated, card.open ? '在办' : '已收尾']))}
          />
        </Section>
      )}

      <HStack gap={2} wrap="wrap">
        <Link href={BOARD_LIVE_URL} target="_blank" rel="noopener">
          打开实时看板（board_live 8791）
        </Link>
        <Link href={`/a/${BOARD_ARTIFACT}/`} target="_blank" rel="noopener">
          打开原看板（存档页）
        </Link>
      </HStack>
    </VStack>
  );
}
