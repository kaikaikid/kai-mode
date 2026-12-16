// 遇到问题：从 manual/troubleshooting.html 迁入，用共享区块重画。
// 旧口径已纠正：入口人是侍从长（不是康娜）；重复的轮巡段落合并为一段。
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {
  Bullets,
  CodeSample,
  Faq,
  KeyValue,
  Note,
  PageHeader,
  Section,
  Steps,
} from '../ui/blocks';

export function TroubleshootPage() {
  return (
    <VStack gap={6}>
      <PageHeader
        title="遇到问题"
        lede="宁可说「缺」，也不会假装装好。看到「缺件」「卡点」「no-new-context」，不是坏了，是它在如实报告。"
        meta="维护：kai-mode · 旧页：manual/troubleshooting.html"
      />

      <Section title="AI 说「缺件」" description="缺件按三格写；机器只认最后一行 missing: <kind>，其余是给人看的。">
        <Steps
          items={[
            {title: '缺什么', body: '一句话说清，比如「没有定时器」「起不了新上下文」「只有软权限」。'},
            {title: '卡在哪', body: '具体到探测的那一步或命令报错。'},
            {title: '要谁拍', body: '人、换宿主、还是接受软约束。'},
          ]}
        />
        <CodeSample code="missing: no-new-context" />
        <Note status="info" title="不要让它猜一个路径继续跑">
          缺件登记本身不算修好；补法走 /set-kai-mode 的缺口清单。
        </Note>
      </Section>

      <Section title="装完技能没出现">
        <Bullets
          items={[
            '先确认你问的是同一个宿主：在 Claude Code 里装的，不会自动出现在 Qoder 里。',
            '看回执里的落点：技能应该在宿主的技能目录，或中央库链接到宿主。',
            '落点必须是项目级，不要装全局，避免和别的框架同名打架。',
            '还是看不到，就让 AI 重新扫描一次缺什么，不要手动复制正文改来改去，两份会漂移。',
          ]}
        />
      </Section>

      <Section title="没有自动轮巡">
        <Text>这是设计如此：不再有定时轮巡，也没有 60 分钟唤醒定时器。用户按需起会话；施工由 fleet jump 起子会话。</Text>
        <Text>门卫会先判断：上一轮还在跑、或者没活，就直接跳过，零模型调用。</Text>
        <Note status="info" title="「没动静」可能是没活">
          要看进度，直接问侍从长或跑 fleet status；不要自己改宿主定时任务。
        </Note>
      </Section>

      <Section title="票卡住了 / 失败了">
        <Bullets
          items={[
            '单票失败会重试一次；再失败就写「卡点」停票，并说明原因。',
            '同一类错误连续出现会触发熔断。',
            '红线只停那一张票，不会拖垮整条线。',
          ]}
        />
      </Section>

      <Section title="审查说「起不了新上下文」">
        <Text>审查必须换一段新上下文，不能施工的人自己审自己。</Text>
        <Text>宿主起不了子代理、独立进程或新会话时，会登记 no-new-context，并且不许记「已审查」。</Text>
        <Note status="warning" title="换一个能起新上下文的宿主，或先停下来问人" />
      </Section>

      <Section title="「体检红了」">
        <Text>框架仓的红线是：doctor 红了不许收工。总结行会写多少项、几绿几红；红了先修，不要绕过。</Text>
        <CodeSample
          language="powershell"
          code={'python scripts/doctor.py\npython scripts/check-instance.py --repo <项目仓>'}
        />
      </Section>

      <Section
        title="红线：唯一需要停下来问人的五件事"
        description="碰到任何一件，先说清楚：这张票停了，原因是……；需要你拍板：……"
      >
        <KeyValue
          rows={[
            {label: '花钱', value: '付费执行器、云资源、第三方服务'},
            {label: '对外发布', value: '部署、发布、公开发帖、发邮件'},
            {label: '不可逆', value: '改历史、force-push、数据迁移、破坏性改表、改权限 / 安全边界'},
            {label: '删未提交的东西', value: '任何人的未提交文件、工作树、日志'},
            {label: '把开发数据提交进仓库', value: '会话、日志、DB、缓存、验证报告、agent 数据、仓库自己的 handoff 记录'},
          ]}
        />
        <Note status="error" title="不要先改审批规则或自己的权限，再自己批准" />
        <Text>如果你不确定一件事算不算红线，就按红线处理，先问。停下来问一句的成本，远低于不可逆地做错一次。</Text>
      </Section>

      <Section title="给技术同事">
        <Faq question="缺件类型有哪些">
          <Text>
            no-launcher · no-new-context · no-timer · no-model-field · soft-permission-only ·
            paid-not-authorized · launch-failed · missing-instance。
          </Text>
        </Faq>
        <Faq question="自检命令">
          <CodeSample
            language="powershell"
            code={[
              'python scripts/doctor.py [--with-tests]   # 框架仓',
              'python scripts/check-instance.py --repo <项目仓>',
              'python scripts/plugin-check.py            # 插件清单',
              'python scripts/source-check.py            # 外部素材对账',
            ].join('\n')}
          />
        </Faq>
        <Faq question="run 状态与日志在哪">
          <Text>run 状态与子会话日志：.coding/runs/&lt;run&gt;/；状态与 git 对账跑 fleet doctor。</Text>
          <Text>探测失败要如实报错，不等于零活。路径一律相对仓库根，不写盘符绝对路径；技能落点必须项目级。</Text>
        </Faq>
      </Section>
    </VStack>
  );
}
