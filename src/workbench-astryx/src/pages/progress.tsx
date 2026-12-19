// 看进度：从 manual/progress.html 迁入。
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {Bullets, CodeSample, Faq, KeyValue, PageTitle, Section} from '../ui/blocks';

export function ProgressPage({embedded = false}: {embedded?: boolean} = {}) {
  return (
    <VStack gap={6}>
      <PageTitle
        title="看进度"
        lede="不要问「做完了吗」。去看三个地方：Issue 说验收，fleet status 说 run 跑到哪，看板把两者画成一张图。"
        meta="维护：kai-mode · 旧页：manual/progress.html"
        embedded={embedded}
      />

      <Section title="三个地方，各看什么">
        <KeyValue
          rows={[
            {label: 'Issue', value: '每张票的评论里写：开工、施工完成、审查完成、待发货、卡点。这是唯一事实源。'},
            {label: 'run 状态', value: 'fleet status 列出每个 run 的阶段、任务、槽位与 worktree；状态只由 fleet 写，AI 不手改。旧名 coding 仍作兼容别名。'},
            {label: '看板（两件产物别混）', value: 'fleet status --html 是执行内核的 run 状态页：把 run、Issue 与交接汇总成一页（列就是阶段，另有待发货与阻塞）。board 技能看板是另一件产物：按板配置读源、落 board.db，出 board.json 与 index.html。本页进度以 Issue 为准，看板只是把状态画出来。'},
          ]}
        />
      </Section>

      <Section title="想直接问一句">
        <CodeSample code="看现在施工中什么。" />
        <Text>直接说这句话即可（这是自然语言入口，不是斜杠命令）。它会读看板数据，告诉你哪些施工中、哪些待发货、哪里卡住。</Text>
      </Section>

      <Section title="「待发货」是什么意思">
        <Text>施工和审查都过了，但还没合并、推送、关票。此时槽位已释放，可以继续派下一张；只有发货还没做。</Text>
      </Section>

      <Section title="看板是怎么更新的">
        <Bullets
          items={[
            '每次提交或合并，git 钩子会打一个「脏」标记。',
            '一个 30 分钟的定时器会把脏数据重新采集、落库、出页面；页面自己也会定时刷新。',
            'GitHub 那边有更新时，--max-age 会兜底重拉。',
            '任何一个来源失败，只在页面上点名，不会让整页崩掉。',
          ]}
        />
      </Section>

      <Section title="给技术同事">
        <Faq question="一块板是什么">
          <Text>一个 SQLite 库 ＋ 一份板配置 ＋ 两个产物。配置在 board.config.json，必填 name、output.root、sources[]、stages[]、stage_rules[]；stage_rules 按顺序取第一条命中，最后必须是 else。</Text>
        </Faq>
        <Faq question="产物在哪">
          <Text>{"<output.root>/<板名>/：board.db、board.json（AI 只读，≤25KB）、index.html（人读）。展示层只读各源，不改票面、不改 run 状态、不写回卡片。"}</Text>
        </Faq>
        <Faq question="怎么加一个源">
          <Text>模块依赖是单向的：db / stage / sources / collect / render / config；在 sources/ 放一个模块并在 REGISTRY 加一行。技能正本 apps/skills/board/SKILL.md，命令 /看板；刷新用其 scripts/refresh.py，工作台页面的刷新按钮走看板服务 /api/refresh。</Text>
        </Faq>
      </Section>
    </VStack>
  );
}
