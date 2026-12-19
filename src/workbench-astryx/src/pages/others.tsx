// 其他能力：从 manual/others.html 迁入。
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {Bullets, Faq, MiniTable, Note, PageTitle, Section} from '../ui/blocks';

export function OthersPage({embedded = false}: {embedded?: boolean} = {}) {
  return (
    <VStack gap={6}>
      <PageTitle
        title="其他能力"
        lede="除了开票和创作，还有四件常做的事：记想法、处理事故、写重复操作、写交接。它们都很轻，不改变主线。"
        meta="维护：kai-mode · 旧页：manual/others.html"
        embedded={embedded}
      />

      <Section title="你想做什么，就说哪句话">
        <MiniTable
          head={['你想…', '说这句 / 用这个口令', '会发生什么']}
          rows={[
            ['记个想法', '「记个想法」，或想法池快捷入口', '全文收进想法池，不开票、不改代码'],
            ['处理线上事故', '「出事了」，或事故处置快捷入口', '先分级止损，再记时间线、出复盘和后续票'],
            ['把重复操作写下来', '「写个运维手册」', '产出能照着跑的步骤，带预期结果和失败分支'],
            ['看现在施工中什么', '「看现在施工中什么」', '读看板，汇报施工中、待发货和卡点'],
            ['写交接', '「写交接」', '把当前会话压成一份可续接的交接文档'],
          ]}
        />
      </Section>

      <Section title="想法池：只收，不做">
        <Text>想法会全文落在项目配置的 ideas_dir 里，一天一份文件；汇总票只贴一句简述，不把长文堆进 Issue。</Text>
        <Text>它不会自动变成票。要不要做，交给侍从长（鲨鱼妹）分流判断：值得做才开票进主线；康娜是工程域项目负责人，只在票进了工程域后在域内统筹。</Text>
        <Note status="info" title="一个边界">
          想法池只收想法，不开票、不改代码。真正要开工，还是走通用工程流程或让前台判断。
        </Note>
      </Section>

      <Section title="事故与运维：先止损，再复盘">
        <Bullets
          items={[
            '事故处置：先分级、划影响面、记录止损动作和时间线，最后出复盘与后续票。',
            '事故中不改产品代码，修复走正常票。',
            '运维手册：把一件会重复做的操作写成步骤；每步写清「预期结果」和「失败怎么办」，破坏性动作不藏在普通步骤里。',
          ]}
        />
        <Text>两条纪律：不接监控就不编造指标，不猜根因，不把「没数据」写成「没问题」；复盘只对事不对人，每条行动项要么有票，要么写明「不做」的理由。</Text>
      </Section>

      <Section title="六条原则：不是口令，是做事方式">
        <MiniTable
          head={['原则', '一句话']}
          rows={[
            ['一次一问', '要问你时，一次只问一个，每题带推荐答案。'],
            ['只问可见与红线', '只有看得见的界面、文案、观感，和花钱 / 发布 / 不可逆这类红线，才拿来问你；其余自决并记代决清单。'],
            ['一个语义一个家', '同一条规则只留一个正本，别处只放指针，不抄第二份。'],
            ['缺件如实登记', '缺什么、卡在哪、要谁拍，三格写清；不写成已实现，不静默吞错，不猜路径。'],
            ['能测就不问', '能跑一下量出来的事实，自己量、留读数，不拿它问你。'],
            ['仪式随规模缩', '小改动不配大流程；每张工单带时限，到点交半成品并写明停在哪。'],
          ]}
        />
      </Section>

      <Section title="给技术同事">
        <Faq question="插件与落点">
          <Text>intake：技能 kai-boom-idea-log，触发说法「记个想法」；只写 paths.ideas_dir 与想法池汇总票，不开票。</Text>
          <Text>ops：技能 incident-response（触发「出事了」）与 runbook（触发「写个运维手册」）；两者只产出记录与票，不直接改生产。</Text>
          <Text>board：技能 board，命令 /看板（真源 apps/skills/board/SKILL.md），刷新走其 scripts/refresh.py；产物是 board.db / board.json / index.html。看当前施工状态直接说「看现在施工中什么」。</Text>
        </Faq>
        <Faq question="六条原则是什么形态">
          <Text>core 的六条原则是技能，不是命令；它们随会话自动带入，影响 AI 怎么问你、怎么自决、怎么登记缺件。</Text>
        </Faq>
      </Section>
    </VStack>
  );
}
