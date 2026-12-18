// 看板：运行时直取 8892 /api/board 活数据全量（卡 20261217-04）；构建期快照仅兜底，见 src/liveBoard.ts。
import {useState} from 'react';
import {Card} from '@astryxdesign/core/Card';
import {HStack} from '@astryxdesign/core/HStack';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {BOARD_LIVE_URL, useLiveBoard, type LiveCard} from '../liveBoard';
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

export function BoardPage({embedded = false}: {embedded?: boolean} = {}) {
  const {live, origin, error, refetch} = useLiveBoard();
  const [query, setQuery] = useState('');
  const [view, setView] = useState<'board' | 'list'>('board');
  const [openCards, setOpenCards] = useState<Record<string, boolean>>({});
  const [refreshing, setRefreshing] = useState(false);
  const keyword = query.trim().toLowerCase();
  const matches = (card: LiveCard) =>
    !keyword || [card.no, card.title, card.owner, card.persona, card.milestone, card.why, card.labels].join(' ').toLowerCase().includes(keyword);
  const filteredLanes = live.lanes.map((lane) => ({...lane, cards: lane.cards.filter(matches)}));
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

      <HStack gap={2} wrap="wrap" vAlign="center">
        <input
          type="search"
          className="wb-filter-input"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="搜票号 / 标题 / 里程碑 / 负责角色 / 判据…"
          aria-label="搜索看板卡"
        />
        <button type="button" className="wb-link-btn" onClick={() => setView('board')} aria-pressed={view === 'board'}>看板视图</button>
        <button type="button" className="wb-link-btn" onClick={() => setView('list')} aria-pressed={view === 'list'}>列表视图</button>
        <button type="button" className="wb-link-btn" onClick={() => void refresh()} disabled={refreshing}>
          {refreshing ? '刷新中…' : '刷新'}
        </button>
      </HStack>
      <Text color="secondary">
        显示 {filteredCount} / {live.total} 张{keyword ? `（筛选：${query.trim()}）` : ''}；点卡片标题展开细节。
      </Text>

      {view === 'board' ? (
        <Section title="阶段">
          <div className="wb-lane-grid">
            {filteredLanes.map((lane) => (
              <Card key={lane.key}>
                <VStack gap={2}>
                  <HStack gap={2} vAlign="center">
                    <Text weight="semibold">{lane.label}</Text>
                    <Text color="secondary" hasTabularNumbers>
                      {lane.cards.length}
                    </Text>
                  </HStack>
                  {lane.cards.map((card, index) => {
                    const key = cardKey(card, index);
                    const expanded = !!openCards[key];
                    return (
                      <VStack gap={0.5} key={key}>
                        <button type="button" className="wb-link-btn" onClick={() => toggleCard(key)} aria-expanded={expanded}>
                          {card.title}
                        </button>
                        <Text type="supporting">
                          {card.no} · {card.owner || card.persona || '未派'} · {card.updated}
                        </Text>
                        {expanded && (
                          <VStack gap={0.5}>
                            {card.why && <Text type="supporting">判据/备注：{card.why}</Text>}
                            {card.milestone && <Text type="supporting">里程碑：{card.milestone}</Text>}
                            {card.labels && <Text type="supporting">标签：{card.labels}</Text>}
                            {card.persona && <Text type="supporting">角色：{card.persona}</Text>}
                            {card.url && (
                              <Link href={card.url} target="_blank" rel="noopener">
                                打开票面
                              </Link>
                            )}
                          </VStack>
                        )}
                      </VStack>
                    );
                  })}
                  {lane.cards.length === 0 && <Text type="supporting">空</Text>}
                </VStack>
              </Card>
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

      <Link href={BOARD_LIVE_URL} target="_blank" rel="noopener">
        打开实时看板（board_live 8791）
      </Link>
      <Link href={`/a/${BOARD_ARTIFACT}/`} target="_blank" rel="noopener">
        打开原看板（存档页）
      </Link>
    </VStack>
  );
}
