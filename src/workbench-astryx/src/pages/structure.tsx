// 结构概览：框架内的原生图，不再整页内嵌结构快照应用。
// 四层口径来自 kai-mode 的四层架构（场景 → 角色 → 工具 → 执行，记录层贯穿）。
import {Card} from '@astryxdesign/core/Card';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {DATA} from '../data/generated';
import {Figure, KeyValue, PageHeader, Section} from '../ui/blocks';

const SNAPSHOT_ID = 'dz7lr27xqsanj2vpmwoje7g6fi';

function StructureFigure() {
  const stages = [
    {x: 20, num: '01', title: '场景', sub: '要什么结果'},
    {x: 260, num: '02', title: '角色', sub: '谁来说这句话'},
    {x: 500, num: '03', title: '工具', sub: `插件 ${DATA.plugins} · 技能 ${DATA.skills}`},
    {x: 740, num: '04', title: '执行', sub: 'fleet 内核'},
  ];
  return (
    <svg
      className="wb-fig-svg"
      viewBox="0 0 960 280"
      role="img"
      aria-labelledby="wb-structure-title wb-structure-desc"
    >
      <title id="wb-structure-title">kai-mode 结构概览</title>
      <desc id="wb-structure-desc">场景、角色、工具、执行四层依次相连，记录层横向贯穿。</desc>
      <defs>
        <marker id="wb-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,0 L8,4 L0,8 Z" fill="var(--wb-ink-3)" />
        </marker>
      </defs>
      {stages.map((stage, index) => (
        <g key={stage.title}>
          <rect
            className={index === 2 ? 'wb-fig-node wb-fig-node--accent' : 'wb-fig-node'}
            x={stage.x}
            y={36}
            width={200}
            height={96}
            rx={6}
          />
          <text className="wb-fig-num" x={stage.x + 18} y={64}>
            {stage.num}
          </text>
          <text className="wb-fig-stage" x={stage.x + 18} y={92}>
            {stage.title}
          </text>
          <text className="wb-fig-sub" x={stage.x + 18} y={114}>
            {stage.sub}
          </text>
          {index < stages.length - 1 && (
            <line
              className="wb-fig-arrow"
              x1={stage.x + 204}
              y1={84}
              x2={stage.x + 252}
              y2={84}
              markerEnd="url(#wb-arrow)"
            />
          )}
        </g>
      ))}
      <line className="wb-fig-arrow" x1={120} y1={132} x2={120} y2={184} />
      <line className="wb-fig-arrow" x1={340} y1={132} x2={340} y2={184} />
      <line className="wb-fig-arrow" x1={580} y1={132} x2={580} y2={184} />
      <line className="wb-fig-arrow" x1={820} y1={132} x2={820} y2={184} />
      <rect className="wb-fig-record" x={20} y={186} width={920} height={64} rx={6} />
      <text className="wb-fig-record-title" x={40} y={214}>
        记录层
      </text>
      <text className="wb-fig-sub" x={40} y={234}>
        跑前读记忆 · 跑完记账 · 胜负与收支都落在这里；装配（preset）是开跑前的特票，权限与预算也在这层留底。
      </text>
    </svg>
  );
}

export function StructurePage() {
  return (
    <VStack gap={6}>
      <PageHeader
        title="结构概览"
        lede="四层怎么连起来：场景 → 角色 → 工具 → 执行，记录层横向贯穿。"
        meta="图是框架内原生的；完整结构快照在下面的链接里。"
      />

      <Figure label="kai-mode 四层结构图">
        <StructureFigure />
      </Figure>

      <Section title="数字从哪来">
        <KeyValue
          rows={[
            {label: '技能', value: `${DATA.skills} 条，按插件分组`},
            {label: '插件', value: `${DATA.plugins} 个`},
            {label: '导航', value: `${DATA.pages} 项`},
            {label: '真源', value: 'registry.json ＋ ui/pages.json（构建期读入，页面不手写）'},
          ]}
        />
      </Section>

      <Section title="完整结构快照">
        <Card>
          <VStack gap={1}>
            <Text>逐文件、逐节点、带出处的完整快照是另一个现场应用，数据实时变化。</Text>
            <Text color="secondary">需要本机进程在跑（magpie 3425）。</Text>
            <Link href={`/a/${SNAPSHOT_ID}/`} target="_blank" rel="noopener">
              在新标签打开完整结构快照
            </Link>
          </VStack>
        </Card>
      </Section>
    </VStack>
  );
}
