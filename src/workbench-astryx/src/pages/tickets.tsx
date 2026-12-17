// 开票与施工：从 manual/tickets.html 迁入。
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {Bullets, Faq, MiniTable, PageTitle, Section, Steps} from '../ui/blocks';

export function TicketsPage({embedded = false}: {embedded?: boolean} = {}) {
  return (
    <VStack gap={6}>
      <PageTitle
        title="开票与施工"
        lede="开票 → 施工 → 审查 → 发货，一条线走完的最小例子。你通常只需回答几个问题、拍一次板，然后等回报。"
        meta="维护：kai-mode · 旧页：manual/tickets.html"
        embedded={embedded}
      />

      <Section title="完成路径">
        <Steps
          items={[
            {title: '说需求', body: '一句话说清想要什么，交给康娜。需求大或方向未定时，它会问不超过五个大方向的问题，每题带推荐答案；答完你拍一次板。'},
            {title: '康娜开票', body: '整理成能执行的票：目标、验收、允许改什么、禁止改什么、怎么验证、依赖与红线。票进 Issue。'},
            {title: '你选普通还是加急', body: '普通 run 排队等槽位；加急 run 走预留槽，不抢普通 run。两种都只有康娜一个发货口。'},
            {title: '康娜开 run', body: 'fleet jump：一个 issue 一个 run，建独立 worktree 与分支，再按任务图派子会话。'},
            {title: '子会话施工 + 门卫审查', body: '施工子会话在 worktree 里改；门卫用另一段新上下文只读审查，逐条对 AC 出 accept / return。施工者不得自审。'},
            {title: '康娜发货', body: '在 G2 合并到 base、跑一次收尾门、push 一次、关票。只有康娜能做。'},
          ]}
        />
      </Section>

      <Section title="三层，权限分得很死">
        <MiniTable
          head={['角色', '只负责', '绝不做']}
          rows={[
            ['康娜', '对话、判断、开票、开 run、清场、发货、回报', '写产品代码、替用户做产品取舍'],
            ['施工子会话', '按 brief 改代码、跑验证、提交到 run 分支', 'push、合并、关票、改 state.json'],
            ['门卫审查', '新上下文只读，逐条对 AC 出 accept / return', '复用施工上下文、替自己下结论'],
            ['执行内核', '状态推进、槽位、worktree、验收、发货', '规划与产品判断'],
          ]}
        />
        <Text>为什么分这么死：施工的人容易「觉得自己做对了」，所以审查必须换新上下文；康娜独占推送和关票，是为了让发货只有一个出口。</Text>
      </Section>

      <Section title="你会看到什么">
        <Bullets
          items={[
            'Issue 与 run 状态：票面写验收；.coding/runs/<run>/state.json 写阶段、任务、断点。状态只由 fleet 写。',
            'run 状态：谁在跑哪个 run、哪个任务、占哪个槽位；fleet status 一眼看完。',
            '分支与提交：代码只在 run 分支里，不在聊天里；康娜发货时才合并、推送。',
          ]}
        />
      </Section>

      <Section title="卡住了会怎样">
        <Text>子会话超时或崩溃会自动重试；再失败转 blocked，保留产出。merge 冲突自动 rebase 一次；仍冲突转 blocked。红线（花钱、对外发布、不可逆、删未提交内容）只停当前 run，并且必须报人。</Text>
      </Section>

      <Section title="给技术同事">
        <Faq question="执行内核正本与关键三段">
          <Text>engine/skills/fleet/SKILL.md。关键是三段：子会话报告固定字段 result / files_changed / verification / open_questions / notes，报告与 diff 必须对得上；门卫用新上下文只读逐条对 AC 出 accept / return 与证据；隔离是一个 run 一棵 worktree、一个分支、一组 touchset，touchset 重叠的 run 排队。</Text>
        </Faq>
        <Faq question="入口在哪">
          <Text>用户只跟康娜说话；施工由 fleet jump 起子会话。没有角色之间的唤醒，也没有康娜定时器。</Text>
        </Faq>
      </Section>
    </VStack>
  );
}
