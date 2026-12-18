// 装好它：从 manual/install.html 迁入；档位件数改为构建期从 manifests/install-profiles.json 读。
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {DATA} from '../data/generated';
import {Bullets, CodeSample, Faq, KeyValue, Note, PageHeader, Section, Steps} from '../ui/blocks';

export function InstallPage() {
  return (
    <VStack gap={6}>
      <PageHeader
        title="装好它"
        lede="不需要自己敲命令：选好你平时用的 AI 宿主，把一句话发过去，然后看它交回来的装机回执。"
        meta="维护：kai-mode · 旧页：manual/install.html"
      />

      <Section title="三步装好">
        <Steps
          items={[
            {
              title: '确认你在哪个宿主里',
              body: '就是你平时跟 AI 说话的地方：Claude Code、Qoder、Codex、OpenCode、Copilot 或 Cursor。不知道名字也没关系，直接问它「你是什么宿主」。',
            },
            {
              title: '把这句话发给 AI',
              body: '它会先报「已经有什么、还缺什么」，不会闷头覆盖你现有的东西。',
            },
            {
              title: '看回执，别急着开工',
              body: '回执应写清装了哪些技能、用的哪个档位、定时器有没有装上、缺什么。缺的按三格登记，不会假装成功。',
            },
          ]}
        />
        <CodeSample code="请用 kai-mode 的 set-kai-mode，把框架装到我当前的项目。先扫描缺什么，列清单给我确认，只装缺的。" />
        <Note status="success" title="第一次装，建议选小档">
          先装 core（最小闭环），跑通一张真票，再补 full。一次装全，出了问题不容易看出是哪一层。
        </Note>
      </Section>

      <Section title="东西装到哪去了">
        <Text>插件是「货」，安装器是「搬运」，中央库是「仓库」，宿主是「你平时用的工具」，项目里只放这个项目自己的配置和交接骨架。</Text>
        <Bullets
          items={[
            `${DATA.plugins} 个插件（core · engine · dna / studio · intake · ops · board）`,
            '安装器：先扫描，只装缺的（set-kai-mode）',
            '中央库：技能的正本，每条一个目录',
            '你的宿主：技能与命令出现在技能目录里',
            '你的项目：配置、交接、术语与 ADR 骨架',
          ]}
        />
        <Text color="secondary">开发记录、测试、缓存不跟着装走；项目里只生成骨架，不复制框架仓的 docs。</Text>
      </Section>

      <Section title="装完你会得到什么">
        <KeyValue
          rows={[
            {label: '技能', value: '宿主里能看到这套技能；装机入口是 set-kai-mode 技能（命令 /set-kai-mode，真源 core/commands/set-kai-mode.md），域壳等其余命令以核心命令清单为准。'},
            {label: '项目骨架', value: '项目里多出 .ai/kai-mode.project.json、handoff 八个槽、GLOSSARY.md 和一个空的 docs/adr/。'},
            {label: '一张回执', value: '写清楚装了什么、缺什么、定时器有没有装。缺件不会静默消失。'},
          ]}
        />
      </Section>

      <Section title="两个档位">
        <KeyValue
          rows={[
            {label: `core（${DATA.installProfiles.core ?? '?'} 件）`, value: '最小闭环：侍从长入口、安装、执行内核。第一次用，先跑通。'},
            {label: `full（${DATA.installProfiles.full ?? '?'} 件）`, value: `当前全部自动件 ${DATA.installProfiles.full ?? '?'} 件（含 core 与通用工程技能，数字取 manifests/install-profiles.json）。确认要长期用再装。`},
            {label: '手动', value: 'harness-audit 语义体检，不进自动档；发版前或月度体检时单独装。'},
          ]}
        />
      </Section>

      <Section title="默认入口是侍从长（鲨鱼妹）">
        <Text>安装器会在项目的 CLAUDE.md / AGENTS.md 写一段「默认入口＝侍从长（鲨鱼妹）」。用户按需起会话，施工由执行内核起子会话；不再有定时唤醒或轮巡。</Text>
      </Section>

      <Section title="给技术同事">
        <Faq question="安装面是什么">
          <Text>skills/set-kai-mode/scripts/magpie-sync.py：从 .claude-plugin/marketplace.json 派生插件目录，按 manifests/install-profiles.json 选档位，逐字拷贝到 Magpie 中央库，再链到各宿主。漂移判据看内容、落点、注册三面。</Text>
        </Faq>
        <Faq question="项目骨架怎么生成、怎么对账">
          <Text>scripts/init-project.py 的十问：项目名、票源、仓库 slug、交接目录、想法目录、ADR 目录、规则目录、宿主、收尾门、想法池汇总票号。生成后用 scripts/check-instance.py 对账。</Text>
        </Faq>
        <Faq question="框架仓自检">
          <CodeSample language="powershell" code="python scripts/doctor.py" />
          <Text>回执里出现 missing: no-timer / no-new-context / soft-permission-only 时，按缺件三格登记，不要猜路径。</Text>
        </Faq>
      </Section>
    </VStack>
  );
}
