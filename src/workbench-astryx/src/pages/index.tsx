// 页面注册：id -> 组件。框架阶段先给占位页，批1 逐页替换为真正文。
import type {ReactElement} from 'react';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {TextInput} from '@astryxdesign/core/TextInput';
import {useState} from 'react';
import {DATA} from '../data/generated';
import {ALL_PAGES, isLive} from '../nav';
import {TroubleshootPage} from './troubleshoot';
import {MakeAgentPage} from './make-agent';
import {EntryCard, Note, PageHeader, PageTitle} from '../ui/blocks';
import {StructurePage} from './structure';
import {DashboardPage} from './dashboard';
import {InstallPage} from './install';
import {TicketsPage} from './tickets';
import {ProgressPage} from './progress';
import {StudioPage} from './studio';
import {OthersPage} from './others';
import {MemoryConsolePage} from './memory';
import {BoardPage} from './board';
import {ControlCenterPage} from './control';
import {useLiveBoard} from '../liveBoard';

function Placeholder({title, note}: {title: string; note: string}) {
  return (
    <VStack gap={3}>
      <Heading level={1}>{title}</Heading>
      <Card>
        <Text>{note}</Text>
      </Card>
    </VStack>
  );
}

function Overview() {
  return (
    <VStack gap={4}>
      <PageHeader
        title="kai-mode 工作台"
        lede="一个入口读手册、看现状、开工具。"
        meta={`技能 ${DATA.skills} 条 · 插件 ${DATA.plugins} 个 · 导航 ${DATA.pages} 项（数字来自真源）`}
      />
      <Card>
        <VStack gap={1}>
          <Text weight="semibold">先从这里开始</Text>
          <Text color="secondary">左栏按「上手 → 日常 → 能力 → 现场」分组；遇到问题点右上角「遇到问题」。</Text>
        </VStack>
      </Card>
    </VStack>
  );
}

function SkillsPage({embedded = false}: {embedded?: boolean} = {}) {
  const [query, setQuery] = useState('');
  const names = DATA.skillNames.filter((name) => name.toLowerCase().includes(query.toLowerCase()));
  return (
    <VStack gap={4}>
      <PageTitle title="技能速查" lede={`按名字筛选，共 ${DATA.skills} 条；插件分组与技能明细见「结构」页的插件表。`} meta="真源：registry.json" embedded={embedded} />
      <TextInput label="筛选技能" value={query} onChange={setQuery} placeholder="名字或关键词" />
      <Text>
        共 {DATA.skills} 条，显示 {names.length} 条。
      </Text>
      <Card>
        <VStack gap={1}>
          {names.map((name) => (
            <Text key={name}>{name}</Text>
          ))}
        </VStack>
      </Card>
    </VStack>
  );
}

function PluginPage({embedded = false}: {embedded?: boolean} = {}) {
  return (
    <VStack gap={4}>
      <PageTitle
        title="插件与装配"
        lede={`插件 ${DATA.plugins} 个，技能 ${DATA.skills} 条按插件分组。`}
        meta="真源：registry.json"
        embedded={embedded}
      />
      <Card>
        <VStack gap={1}>
          {Object.entries(DATA.tierCounts).map(([plugin, count]) => (
            <Text key={plugin}>
              {plugin}：{count} 条
            </Text>
          ))}
        </VStack>
      </Card>
    </VStack>
  );
}

// 合并页（2026-12-17「一壳多页」10 页口径）：一个导航项一页，旧页作为同页的第二段。
function UsagePage() {
  return (
    <VStack gap={10}>
      <PageHeader title="使用" lede="开票、施工、看进度合成一页：你的票怎么走完，以及去哪看它走到哪。这里讲用户怎么走；状态机、fleet 常量与源码口径在「结构」页。" meta="合并自 开票与施工 + 看进度（2026-12-17）" />
      <TicketsPage embedded />
      <ProgressPage embedded />
    </VStack>
  );
}

function CreationPage() {
  return (
    <VStack gap={10}>
      <PageHeader title="创作与其它" lede="做作品走项目线，日常的记想法、事故、runbook、交接也在这一页。这里讲怎么做；域与场景全量口径在「结构」页。" meta="合并自 创作体系 + 其他能力（2026-12-17）" />
      <StudioPage embedded />
      <OthersPage embedded />
    </VStack>
  );
}

function SkillsPluginsPage() {
  return (
    <VStack gap={10}>
      <PageHeader title="技能与插件" lede="全部技能按插件分组，以及每个插件怎么打包安装。" meta="合并自 技能速查 + 插件与装配（2026-12-17）" />
      <SkillsPage embedded />
      <PluginPage embedded />
    </VStack>
  );
}

function BoardControlPage() {
  // 一次取数、两段共用：看板段点刷新时下方服务状态同步更新，不再各取各的、对不上。
  const board = useLiveBoard();
  return (
    <VStack gap={10}>
      <PageHeader title="看板与中控" lede="票的阶段和负责人，加上看板服务的健康、数据来源与接口入口。" meta="合并自 看板 + 中控台（2026-12-17）" />
      <BoardPage embedded board={board} />
      <ControlCenterPage embedded board={board} />
    </VStack>
  );
}

// 现场页不再整页内嵌：先给入口卡，新标签打开原页；后续按 plan 逐页接成原生内容。
function LivePage({
  title,
  artifact,
  note,
  status,
}: {
  title: string;
  artifact: string;
  note: string;
  status?: string | null;
}) {
  return (
    <VStack gap={4}>
      <PageHeader title={title} lede={note} meta="现场应用，数据实时变化" />
      {status === 'retired' && (
        <Note status="warning" title="旧入口，待退役">
          这一页的内容已经并入工作台。确认不再需要后可以删掉这个 artifact；删之前先在这里核对替代入口。
        </Note>
      )}
      <EntryCard
        title="在新标签打开"
        description="原应用保留全部交互；工作台只给它一个入口，不把它整页套进来。"
        href={`/a/${artifact}/`}
      />
    </VStack>
  );
}

const placeholders: Record<string, () => ReactElement> = {};
for (const page of ALL_PAGES) {
  placeholders[page.id] = () =>
    isLive(page) ? (
      <LivePage
        title={page.label}
        artifact={page.artifact!}
        note="现场页：需要本机进程在跑；没有数据时先看「遇到问题」。"
        status={page.status}
      />
    ) : (
      <Placeholder title={page.label} note={`「${page.label}」的正文在批1 迁入；本页先占位。`} />
    );
}

// B1（#142）：旧 id（progress/others/plugins/console-center/make-agent）在这里只作
// 注册表兜底——路由层先用 nav.PAGE_ALIASES 把它们收敛为重定向到规范页并改写地址栏
// hash，正常路径不经这里的别名键；仅当某处直调 PAGES[旧id] 时兜底不白屏。
export const PAGES: Record<string, () => ReactElement> = {
  ...placeholders,
  what: DashboardPage,
  install: InstallPage,
  tickets: UsagePage,
  progress: UsagePage,
  studio: CreationPage,
  others: CreationPage,
  console: MemoryConsolePage,
  board: BoardControlPage,
  'console-center': BoardControlPage,
  skills: SkillsPluginsPage,
  plugins: SkillsPluginsPage,
  structure: StructurePage,
  troubleshoot: TroubleshootPage,
  'make-agent': MakeAgentPage,
  'make-agent-input': MakeAgentPage,
  missing: () => <Placeholder title="找不到这一页" note="页面 id 不在 pages.json 里。" />,
};
