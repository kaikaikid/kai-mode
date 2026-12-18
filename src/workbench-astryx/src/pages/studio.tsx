// 创作体系：从 manual/studio.html 迁入。
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {Bullets, CodeSample, Faq, MiniTable, PageTitle, Section, Steps} from '../ui/blocks';

export function StudioPage({embedded = false}: {embedded?: boolean} = {}) {
  return (
    <VStack gap={6}>
      <PageTitle
        title="创作体系"
        lede="做绘本、文案、动画、海报这类作品，不走「票」，走「项目」：企划立项，三条创作线各管一段，终审独立验收，宣发提前进场。"
        meta="维护：kai-mode · 旧页：manual/studio.html"
        embedded={embedded}
      />

      <Section title="创作技能与职责（六个旧岗位口径已退役）">
        <MiniTable
          head={['创作技能', '只负责', '绝不做']}
          rows={[
            ['企划', '立项、排期、预算、跨部门协调、指派项目负责人', '替部门做创作决定'],
            ['主笔', '故事骨架、剧本、台词、文案、字幕', '排版、定色、改视觉风格'],
            ['主美', '风格板、角色、色彩、版面、成稿', '改故事结构、改节奏'],
            ['导演', '分镜、动态分镜、节奏、声音、成片', '改文字定稿、改视觉风格'],
            ['独立终审', '独立验收、逐条证据、出通过 / 返工判词', '修稿、改判据'],
            ['宣发', '物料、渠道、投放排期、数据回收', '改作品内容、替部门定风格'],
          ]}
        />
      </Section>

      <Section title="六道门">
        <Steps
          items={[
            {title: 'G0 立项 · 你拍板', body: '受众、形态、主创部门、期限、预算、交付规格。产出 brief.md。'},
            {title: 'G1 方向 · 主创自决', body: '一句话承诺、参考、情绪。'},
            {title: 'G2 风格 / 语感 · 你拍板', body: '一页能约束全项目的风格板或语感指南。宣发从这之后就可以进场做物料。'},
            {title: 'G3 草案 · 你拍板', body: '草图、初稿或动态分镜，要能看出成品方向。'},
            {title: 'G4 终审 · 终审自决', body: '新上下文，逐条对 brief 和各线清单，出 判词＝通过 / 返工 与证据。'},
            {title: 'G5 上线 · 你拍板', body: '格式、尺寸、字幕、命名、归档、投放。企划与宣发一起收口。'},
          ]}
        />
        <Text>主流程：文字 → 图 → 音像 → 宣发。文字定稿后，图和音像可以并行；宣发在 G2 风格定稿后就进场，不等到最后。</Text>
      </Section>

      <Section title="怎么开始">
        <CodeSample code="我想做一本给 6 岁孩子看的绘本，三个月，先立项。" />
        <Text>或者直接点名 producer 技能（企划）。它会从 G0 开始问，问完给你一份 brief。</Text>
      </Section>

      <Section title="跨部门只走接口卡">
        <Text>每条线交件时附一张小卡：需要什么、交付什么、规格（尺寸 / 时长 / 格式 / 命名）、下一线什么时候要。不靠「总导演盯着」，靠接口。</Text>
        <Text>子代理不跨部门串联，深度固定一层；跨部门只走项目负责人或接口卡。</Text>
      </Section>

      <Section title="给技术同事">
        <Faq question="协议与记录面">
          <Text>现行插件显示名仍叫「武器集」；面向用户请说「创作与评审技能集」。正本 studio/PLAYBOOK.md；各技能只写执行清单与产出规格。派活规则住 engine/skills/fleet/SKILL.md，取舍裁决住本技能集自带的裁决角色，不各写一份。</Text>
        </Faq>
        <Faq question="记录面在哪">
          <Text>项目内 studio/（首次立项时创建）：brief.md（企划）、decisions.md（拍板与代决）、delivery.md（交付规格）、各线记录（visual/、text/、time/）、review/。</Text>
        </Faq>
        <Faq question="终审上下文">
          <Text>终审必须另起新上下文；起不了就登记 no-new-context，不许记「已审」。这和旧体系的「审查独立」是同一条判据。</Text>
        </Faq>
        <Faq question="调用方式">
          <Text>创作技能按名调用，没有同名斜杠命令：producer（企划）、lead-writer（主笔）、lead-artist（主美）、director（导演）、final-review（独立终审）、marketing（宣发）。真源是 studio 技能集里各技能的 SKILL.md。</Text>
        </Faq>
      </Section>
    </VStack>
  );
}
