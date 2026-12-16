// 看板：从 8892 /api/board 的构建期快照原生渲染（见 scripts/gen-live.mjs）。
import {Card} from '@astryxdesign/core/Card';
import {HStack} from '@astryxdesign/core/HStack';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import live from '../data/live.json';
import {Note, PageHeader, Section} from '../ui/blocks';

const BOARD_ARTIFACT = 'v2zdgzxzgs57bqa7z75e6pf7da';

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

export function BoardPage() {
  return (
    <VStack gap={6}>
      <PageHeader
        title="看板"
        lede="每张卡的阶段、负责人和更新时间，一屏看完。"
        meta={`快照来源：${live.source || '不可用'} · 由看板服务聚合`}
      />

      {!live.ok && <Note status="error" title="读不到看板数据">看板服务没在跑，或接口拒绝。打开原看板即可。</Note>}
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

      <Section title="阶段">
        <div className="wb-lane-grid">
          {live.lanes.map((lane) => (
            <Card key={lane.key}>
              <VStack gap={2}>
                <HStack gap={2} vAlign="center">
                  <Text weight="semibold">{lane.label}</Text>
                  <Text color="secondary" hasTabularNumbers>
                    {lane.count}
                  </Text>
                </HStack>
                {lane.cards.slice(0, 6).map((card, index) => (
                  <VStack gap={0.5} key={`${card.title}-${index}`}>
                    <Text>{card.title}</Text>
                    <Text type="supporting">
                      {card.no} · {card.owner || '未派'} · {card.updated}
                    </Text>
                  </VStack>
                ))}
                {lane.count > 6 && <Text type="supporting">还有 {lane.count - 6} 张</Text>}
                {lane.cards.length === 0 && <Text type="supporting">空</Text>}
              </VStack>
            </Card>
          ))}
        </div>
      </Section>

      <Link href={`/a/${BOARD_ARTIFACT}/`} target="_blank" rel="noopener">
        打开原看板
      </Link>
    </VStack>
  );
}
