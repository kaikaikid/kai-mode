// 首页仪表盘：图为主，文字只做读数与图例。
// 图按 diagram-design 的规则画（水平柱状图：4–8 条、单焦点、4px 网格、不截断轴、图例齐全），
// 配色用本工作台的令牌，不引入第二套皮肤。
import {Card} from '@astryxdesign/core/Card';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {DATA} from '../data/generated';
import {PageHeader} from '../ui/blocks';
import {NAV} from '../nav';

const PLOT = {left: 180, right: 940, top: 24, bottom: 360};
const ROW_PITCH = 48;
const BAR_HEIGHT = 20;
// 一屏一个强调：焦点用赭色，其余用墨色透明度阶梯。
const TONES = [
  'rgba(150,112,42,0.16)',
  'rgba(20,19,16,0.10)',
  'rgba(20,19,16,0.10)',
  'rgba(20,19,16,0.10)',
  'rgba(20,19,16,0.10)',
  'rgba(20,19,16,0.10)',
  'rgba(20,19,16,0.10)',
];

function SkillBarChart() {
  const rows = [...DATA.pluginsDetail].sort((a, b) => b.count - a.count);
  const max = rows[0]?.count ?? 1;
  const domainMax = Math.max(5, Math.ceil(max / 5) * 5);
  const ticks = Array.from({length: domainMax / 5 + 1}, (_, index) => index * 5);
  const scale = (value: number) =>
    PLOT.left + (value / domainMax) * (PLOT.right - PLOT.left);
  const rest = DATA.skills - max;

  return (
    <svg
      className="wb-fig-svg"
      viewBox="0 0 1000 420"
      role="img"
      aria-labelledby="wb-skill-chart-title wb-skill-chart-desc"
    >
      <title id="wb-skill-chart-title">技能按插件分布</title>
      <desc id="wb-skill-chart-desc">
        共 {DATA.skills} 条技能，核心插件 {max} 条为焦点，其余 {rest} 条分散在其它插件。
      </desc>
      {ticks.map((tick) => (
        <g key={tick}>
          <line
            x1={scale(tick)}
            y1={PLOT.top + 8}
            x2={scale(tick)}
            y2={PLOT.bottom}
            stroke="var(--wb-ink)"
            strokeOpacity={0.08}
            strokeWidth={0.8}
          />
          <text
            x={scale(tick)}
            y={PLOT.bottom + 24}
            textAnchor="middle"
            fontSize={10}
            fill="var(--wb-ink-3)"
          >
            {tick}
          </text>
        </g>
      ))}
      <line
        x1={PLOT.left}
        y1={PLOT.top}
        x2={PLOT.left}
        y2={PLOT.bottom}
        stroke="var(--wb-ink)"
        strokeOpacity={0.25}
        strokeWidth={1}
      />
      {rows.map((row, index) => {
        const centerY = PLOT.top + 32 + index * ROW_PITCH;
        const width = scale(row.count) - PLOT.left;
        const focal = index === 0;
        return (
          <g key={row.name}>
            <text
              x={PLOT.left - 12}
              y={centerY + 4}
              textAnchor="end"
              fontSize={12}
              fontWeight={600}
              fill="var(--wb-ink)"
            >
              {row.name}
            </text>
            <rect
              x={PLOT.left}
              y={centerY - BAR_HEIGHT / 2}
              width={Math.max(width, 2)}
              height={BAR_HEIGHT}
              fill={focal ? 'var(--wb-accent-soft)' : TONES[index % TONES.length]}
              stroke={focal ? 'var(--wb-accent)' : 'var(--wb-ink-4)'}
              strokeWidth={focal ? 1.2 : 1}
            />
            <text
              x={PLOT.left + width + 8}
              y={centerY + 4}
              fontSize={10}
              fill={focal ? 'var(--wb-accent)' : 'var(--wb-ink-2)'}
            >
              {row.count}
            </text>
          </g>
        );
      })}
      <g transform="translate(180 404)">
        <rect x={0} y={-8} width={10} height={10} fill="var(--wb-accent-soft)" stroke="var(--wb-accent)" />
        <text x={16} y={1} fontSize={11} fill="var(--wb-ink-2)">
          焦点：{rows[0]?.name}（{max} 条）
        </text>
        <rect x={180} y={-8} width={10} height={10} fill="rgba(20,19,16,0.10)" stroke="var(--wb-ink-4)" />
        <text x={196} y={1} fontSize={11} fill="var(--wb-ink-2)">
          其余插件（{rest} 条，{rows.length - 1} 个）
        </text>
      </g>
    </svg>
  );
}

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

function PluginTile({name, count, total}: {name: string; count: number; total: number}) {
  const share = total ? Math.round((count / total) * 100) : 0;
  return (
    <Card>
      <VStack gap={1}>
        <HStack gap={2} hAlign="between" vAlign="center">
          <Text weight="semibold">{name}</Text>
          <Text hasTabularNumbers>{count}</Text>
        </HStack>
        <div className="wb-meter" aria-hidden="true">
          <div className="wb-meter__fill" style={{width: `${share}%`}} />
        </div>
      </VStack>
    </Card>
  );
}

export function DashboardPage() {
  // 结构快照与记忆控制台均已并入工作台原生页，别再给旧 artifact 开第二个入口。
  const live = DATA.entries
    .filter((entry) => entry.artifact && entry.id !== 'structure' && entry.id !== 'console')
    .slice(0, 4);
  return (
    <VStack gap={6}>
      <PageHeader
        title="kai-mode 工作台"
        lede="一屏看现状：技能怎么分布、插件有几个、现场在跑什么。想知道每个域干什么、流程怎么走，去左栏「结构」页。"
        meta="数字来自 registry.json 与 ui/pages.json，每次构建重算。这里是快照，完整台账与口径在「结构」页。"
      />

      <HStack gap={8} vAlign="end">
        <Stat value={DATA.skills} label="技能" />
        <Stat value={DATA.plugins} label="插件" />
        <Stat value={NAV.reduce((sum, group) => sum + group.items.length, 0)} label="导航页" />
        <Stat value={NAV.length} label="导航分组" />
      </HStack>

      <Card>
        <VStack gap={2}>
          <Text weight="semibold">技能按插件分布</Text>
          <SkillBarChart />
        </VStack>
      </Card>

      <VStack gap={2}>
        <Text weight="semibold">插件</Text>
        <div className="wb-tile-grid">
          {DATA.pluginsDetail.map((plugin) => (
            <PluginTile key={plugin.name} name={plugin.name} count={plugin.count} total={DATA.skills} />
          ))}
        </div>
      </VStack>

      <VStack gap={2}>
        <Text weight="semibold">现场</Text>
        <div className="wb-tile-grid">
          {live.map((entry) => (
            <Card key={entry.id}>
              <VStack gap={1}>
                <Text weight="semibold">{entry.label}</Text>
                <Link href={`/a/${entry.artifact}/`} target="_blank" rel="noopener">
                  打开
                </Link>
              </VStack>
            </Card>
          ))}
        </div>
      </VStack>
    </VStack>
  );
}
