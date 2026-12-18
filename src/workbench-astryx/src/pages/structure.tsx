// 结构概览：工作台原生静态图 + 可点卡片。主图只给地图，细节走弹窗。
// 真源：generated.ts（registry.json / pages.json / install-profiles）、structure-data.json（cast-route/members.json）。
// 域与场景文案是按各 SKILL.md 做的编辑性整理，正本仍以对应 SKILL.md 为准。
import {useEffect, useRef, useState} from 'react';
import type {ReactNode} from 'react';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {DATA} from '../data/generated';
import DAEMON from '../data/daemon-status.json';
import ROUTE_DATA from '../data/structure-data.json';
import {Figure, KeyValue, MiniTable, PageHeader, Section, Steps} from '../ui/blocks';
import {Link} from '@astryxdesign/core/Link';
import {useLiveBoard} from '../liveBoard';

const FONT = 'var(--wb-font-sans)';
const MONO = 'var(--wb-font-mono)';

type Evidence = {
  path: string;
  version: string;
  updated: string;
  sha256: string;
  lead: string;
  triggers: string[];
  not: string[];
};

type Detail = {
  id: string;
  eyebrow: string;
  title: string;
  lead: string;
  what: string;
  when: string[];
  skills: string[];
  not: string[];
  output: string;
  canon: string;
  evidence?: Evidence;
};

function withEvidence(details: Detail[]): Detail[] {
  const map = ROUTE_DATA.evidence as Record<string, Evidence>;
  return details.map((item) => (map[item.id] ? {...item, evidence: map[item.id]} : item));
}

// 中文优先口径：页面正文以中文为主，术语表在「中文优先术语表」段落展示；英文/工程名只作辅助。

const domains: Detail[] = withEvidence([
  {
    id: 'warrior',
    eyebrow: '战士 · 编程域',
    title: '写代码，出补丁',
    lead: '接票就上铁砧：规划、施工、自检、交判词。',
    what: '把票面要求变成可跑的代码或补丁。跨三文件以上或方向未定先过参谋部；看懂再改，小步可回滚，最后跑测试并把命令原样贴进票。',
    when: ['写代码、修 bug、重构、加测试', '技术方案与实现计划', '下副本、抡刀、砍了这个 bug'],
    skills: ['参谋部（规划）', '怎么解释 / 为什么溯源', '执行内核（并行施工）', '独立终审'],
    not: ['不出稿、不定视觉、不写宣发', '不自己验收自己', '不碰未提交内容的删除'],
    output: '代码或 diff + 测试命令与输出 + 判词；要发货还要走门点与复卷。',
    canon: 'skills/warrior/SKILL.md · skills/gold/SKILL.md §定域表',
  },
  {
    id: 'druid',
    eyebrow: '德鲁伊 · 设计域',
    title: '出稿，不出码',
    lead: '一个身子四种形态：文字、画面、分镜、原型。',
    what: '先定阶段：大活用 producer 出阶段表，小活按产物形态直接选技能。成稿要带风格与语感指南以及逐条证据；要落地成代码时转战士。',
    when: ['文案、骨架、台词、字幕', '视觉、风格板、角色、版面', '分镜、动态分镜、可点原型', '界面评审、交付规格、无障碍'],
    skills: ['lead-writer / lead-artist / director', 'producer（阶段表）', 'prototype-demo / design-critique / design-handoff', 'alt-text / accessibility-audit / marketing'],
    not: ['不改业务代码、不碰数据库、不发版', '不定项目归属、不排人力', '不自己给自己判通过'],
    output: '成稿 + 风格与语感指南 + 逐条对应要求的证据；终审走独立终审。',
    canon: 'skills/druid/SKILL.md · studio/PLAYBOOK.md（创作与评审技能集）',
  },
  {
    id: 'hunter',
    eyebrow: '猎人 · 运维域',
    title: '先止血，再布陷阱',
    lead: '现在着火了就救火；例行要读数就出三行结论。',
    what: '事故先分级止损、记时间线，再出复盘与后续票；例行要能照跑的步骤写 runbook，每一步带预期结果与失败分支。修代码的活全部转战士。',
    when: ['线上挂了、救火、止血、追痕迹', '上线、回滚、巡检', '写 runbook', 'DNA 校验与知识回流'],
    skills: ['incident-response（止损与时间线）', 'runbook（步骤与失败分支）', 'dna-flywheel（validate/evaluate/reflux）'],
    not: ['事故中不改业务代码、不顺手重构', '不猜根因，证据不足写未定位', '不写没有验证办法的步骤'],
    output: '恢复动作与时间线 / 三行巡检结论 / runbook / 后续票。',
    canon: 'skills/hunter/SKILL.md · skills/incident-response/SKILL.md',
  },
  {
    id: 'paladin',
    eyebrow: '圣骑士 · 治理诊断域',
    title: '只出候选，不动刀',
    lead: '记的是账，不是刀；动刀必须团长签字。',
    what: '把文档与技能登记成底账，做四档分类，能机检的转门禁；出处方写目标、动作、依据、回滚与禁改，破坏性动作交宿主确认卡。',
    when: ['体检、收敛、对账、查重', '术语统一、文本债务', 'harness 审计、技能/插件/ADR 质量', '规则重复、文档瘦身'],
    skills: ['harness-audit（质量与重叠）', 'principles（一个语义一个家）', 'references/text-debt.md（底账与四档）', 'check-prescription.py（处方校验）'],
    not: ['不删正文、不改正本、不替团长签字', '不做硬门禁终裁、不修代码不开票', '面板只落 db，不提供点按钮改仓'],
    output: '评分卡 / 零打开清单 / 删除台账 / 失败模式转 test。',
    canon: 'skills/paladin/SKILL.md · docs/canon.json',
  },
  {
    id: 'priest',
    eyebrow: '牧师 · 治理执行臂',
    title: '照方治疗，不自己诊断',
    lead: '圣骑士出诊断、团长签字，牧师才下手；它不是战士，也不是设计能力。',
    what: '牧师只执行已签字的治理处方：术前跑检查、非 git 目标先留样，再按处方逐条清创、换药、清残留。每条一提交一病历，治完跑对应门禁复查，红了就回滚，结案交独立终审或团长。',
    when: ['照已签字的诊断清单清理残留、批量改名、改配置', '技能退役落地、registry 同步、死指针清理', '重复正文删除、孤儿文件回收、门禁修复'],
    skills: ['圣骑士（上游诊断，不是牧师自己出）', '术前检查脚本（preflight）', '病历记录脚本（record）', '独立终审 / 团长（结案判词）'],
    not: ['不自己出诊断、不替团长签字', '不留样就上手、不超出处方范围', '不碰高风险破坏动作、不给自己判通过'],
    output: '按处方完成的可回滚改动 + 逐条病历 + 复查门禁结果；战果由圣骑士记台账。',
    canon: 'skills/priest/SKILL.md · skills/paladin/SKILL.md',
  },
]);


function DetailDialog({detail, onClose}: {detail: Detail; onClose: () => void}) {
  const closeRef = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
      if (event.key === 'Tab' && dialogRef.current) {
        const focusables = dialogRef.current.querySelectorAll<HTMLElement>(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
        );
        if (!focusables.length) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener('keydown', onKey);
    dialogRef.current?.focus();
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);
  useEffect(() => {
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previous;
    };
  }, []);

  const rows: {label: string; value: ReactNode}[] = [{label: '这是什么', value: detail.what}];
  if (detail.when.length) {
    rows.push({label: '什么时候用', value: <VStack gap={0.5}>{detail.when.map((line) => <Text key={line}>{line}</Text>)}</VStack>});
  }
  if (detail.skills.length) {
    rows.push({label: detail.id.startsWith('plugin-') ? '包含技能' : '会调用什么', value: <VStack gap={0.5}>{detail.skills.map((line) => <Text key={line}>{line}</Text>)}</VStack>});
  }
  if (detail.not.length) {
    rows.push({label: '不该做什么', value: <VStack gap={0.5}>{detail.not.map((line) => <Text key={line}>{line}</Text>)}</VStack>});
  }
  rows.push({label: '产出', value: detail.output});
  rows.push({label: '正本指针', value: <Text color="secondary">{detail.canon}</Text>});
  if (detail.evidence) {
    const ev = detail.evidence;
    rows.push({
      label: '活证据',
      value: (
        <VStack gap={0.5}>
          <Text color="secondary">{ev.path} · v{ev.version} · 更新于 {ev.updated}</Text>
          <details>
            <summary>核对摘要</summary>
            <Text color="secondary">sha256:{ev.sha256}（构建期冻结；正本变动后自动重生）</Text>
          </details>
          <Text>{ev.lead}</Text>
          {!!ev.triggers.length && <Text color="secondary">触发：{ev.triggers.join(' / ')}</Text>}
          {!!ev.not.length && <Text color="secondary">正本不做：{ev.not.join(' / ')}</Text>}
        </VStack>
      ),
    });
  }

  return (
    <div className="wb-modal-backdrop" onClick={onClose}>
      <div className="wb-modal" ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby={`wb-detail-${detail.id}`} tabIndex={-1} onClick={(event) => event.stopPropagation()}>
        <div className="wb-modal-head">
          <VStack gap={0.5}>
            <Text color="secondary">{detail.eyebrow} · 编辑性整理，以 SKILL.md 为准</Text>
            <Text weight="semibold" id={`wb-detail-${detail.id}`}>{detail.title}</Text>
          </VStack>
          <button ref={closeRef} type="button" className="wb-modal-close" onClick={onClose} aria-label="关闭详情">×</button>
        </div>
        <Text color="secondary">{detail.lead}</Text>
        <KeyValue rows={rows} />
      </div>
    </div>
  );
}

function DetailCard({detail, onOpen}: {detail: Detail; onOpen: (detail: Detail, opener: HTMLElement) => void}) {
  return (
    <Card
      id={detail.id}
      className="wb-detail-card"
      role="button"
      tabIndex={0}
      onClick={() => onOpen(detail)}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault();
          onOpen(detail);
        }
      }}
      aria-label={`查看 ${detail.title} 的详情`}
    >
      <VStack gap={1}>
        <Text color="secondary">{detail.eyebrow}</Text>
        <Text weight="semibold">{detail.title}</Text>
        <Text color="secondary">{detail.lead}</Text>
        {detail.evidence && (
          <Text color="secondary" className="wb-evidence-chip">活证据 · v{detail.evidence.version} · 更新于 {detail.evidence.updated}</Text>
        )}
        <Text color="accent">点开看细节 →</Text>
      </VStack>
    </Card>
  );
}

// 图 1：总览地图 —— 五站脊柱，点击节点跳到对应段落。
function MapFigure({onJump}: {onJump: (id: string) => void}) {
  const stations = [
    {x: 20, num: '01', title: '入口', sub: '侍从长 / 通用流程', target: 'gold'},
    {x: 216, num: '02', title: '定域', sub: '四域壳', target: 'domains'},
    {x: 412, num: '03', title: '能力', sub: `${DATA.plugins} 插件 · ${DATA.skills} 技能`, target: 'capability'},
    {x: 608, num: '04', title: '执行', sub: '执行内核', target: 'flow'},
    {x: 804, num: '05', title: '记录', sub: '文档与状态落盘', target: 'memory-layers'},
  ];
  return (
    <svg className="wb-fig-svg" viewBox="0 0 960 200" role="img" aria-labelledby="wb-map-title wb-map-desc">
      <title id="wb-map-title">kai-mode 总览地图</title>
      <desc id="wb-map-desc">入口、定域、能力、执行、记录五站由左至右相连，点击节点可跳到页面对应段落。</desc>
      <defs>
        <marker id="wb-map-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,0 L8,4 L0,8 Z" fill="var(--wb-ink-4)" />
        </marker>
      </defs>
      {stations.map((station, index) => (
        <g
          key={station.title}
          onClick={() => onJump(station.target)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' || event.key === ' ') {
              event.preventDefault();
              onJump(station.target);
            }
          }}
          style={{cursor: 'pointer'}}
          role="link"
          tabIndex={0}
          aria-label={`跳到${station.title}`}
        >
          <rect x={station.x} y="32" width="160" height="88" rx="6" className={index === 1 ? 'wb-fig-node wb-fig-node--accent' : 'wb-fig-node'} />
          <text x={station.x + 12} y="56" fontFamily={MONO} fontSize="10" fill="var(--wb-ink-3)">{station.num}</text>
          <text x={station.x + 12} y="82" fontFamily={FONT} fontSize="14" fontWeight="600" fill="var(--wb-ink)">{station.title}</text>
          <text x={station.x + 12} y="104" fontFamily={FONT} fontSize="11" fill="var(--wb-ink-2)">{station.sub}</text>
          {index < stations.length - 1 && (
            <line x1={station.x + 160} y1="76" x2={station.x + 196} y2="76" className="wb-fig-arrow" markerEnd="url(#wb-map-arrow)" />
          )}
        </g>
      ))}
      <text x="24" y="156" fontFamily={FONT} fontSize="11" fill="var(--wb-ink-3)">点节点跳到下文；四域、场景和正本指针在各段落卡片里展开。</text>
    </svg>
  );
}

// 图 2：L0–L3 规范分层（治理语义，不是四域，也不是场景/角色/工具/执行四层）。
function LayersFigure() {
  const layers = [
    {tag: 'L3', name: '任务契约', scope: '当前票 / Issue · 目标 · AC · 验证命令'},
    {tag: 'L2', name: '项目规范', scope: '项目仓 · 技术栈 · 设计系统 · 例外'},
    {tag: 'L1', name: '共享专业规范', scope: 'kai-mode · UI / 前端 / 架构 / 测试'},
    {tag: 'L0', name: '全局基础规则', scope: 'kai-mode · 安全 · 权限 · 真实性 · 底线'},
  ];
  return (
    <svg className="wb-fig-svg" viewBox="0 0 960 320" role="img" aria-labelledby="wb-layers-title wb-layers-desc">
      <title id="wb-layers-title">规范分层 L0 到 L3</title>
      <desc id="wb-layers-desc">四层规范自上而下是任务契约、项目规范、共享专业规范、全局基础规则；这是约束层级，不是流程。</desc>
      <text x="24" y="292" fontFamily={FONT} fontSize="10" fill="var(--wb-ink-3)">适用性先于加载 · 项目可覆盖共享默认值，不可取消不可违反底线</text>
      {layers.map((layer, index) => {
        const y = 16 + index * 64;
        return (
          <g key={layer.tag}>
            <rect x={index === 3 ? 16 : 24} y={y} width={index === 3 ? 928 : 912} height="56" rx="6" className={index === 3 ? 'wb-fig-record' : 'wb-fig-node'} />
            <text x={index === 3 ? 32 : 40} y={y + 26} fontFamily={MONO} fontSize="12" fontWeight="600" fill="var(--wb-accent)">{layer.tag}</text>
            <text x={index === 3 ? 88 : 96} y={y + 26} fontFamily={FONT} fontSize="14" fontWeight="600" fill="var(--wb-ink)">{layer.name}</text>
            <text x={index === 3 ? 260 : 268} y={y + 26} fontFamily={FONT} fontSize="12" fill="var(--wb-ink-2)">{layer.scope}</text>
          </g>
        );
      })}
    </svg>
  );
}

// 图 3：任务闭环状态机 —— 五阶段主轨 + 返工带 + 终态带。
function FlowFigure() {
  const stages = [
    {x: 20, title: '立项 / 开票', sub: '目标 · 验收标准 · 边界'},
    {x: 200, title: '规划 / 运行', sub: '任务图 · 独立工作树'},
    {x: 380, title: '施工', sub: '施工单元改 + 自检'},
    {x: 560, title: '审查', sub: '通过 / 返工'},
    {x: 740, title: '发货 / 收尾', sub: '合并 → 推送 → 关票'},
  ];
  return (
    <svg className="wb-fig-svg" viewBox="0 0 960 260" role="img" aria-labelledby="wb-flow-title wb-flow-desc">
      <title id="wb-flow-title">任务闭环状态机</title>
      <desc id="wb-flow-desc">一张票从立项开票经规划、施工、审查到发货收尾；审查可打回施工，完成或中止是终态。</desc>
      <defs>
        <marker id="wb-flow-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,0 L8,4 L0,8 Z" fill="var(--wb-ink-4)" />
        </marker>
      </defs>
      {stages.map((stage, index) => (
        <g key={stage.title}>
          <rect x={stage.x} y="32" width="160" height="76" rx="6" className={index === 3 ? 'wb-fig-node wb-fig-node--accent' : 'wb-fig-node'} />
          <text x={stage.x + 12} y="58" fontFamily={FONT} fontSize="13" fontWeight="600" fill="var(--wb-ink)">{stage.title}</text>
          <text x={stage.x + 12} y="80" fontFamily={FONT} fontSize="11" fill="var(--wb-ink-2)">{stage.sub}</text>
          {index < stages.length - 1 && (
            <line x1={stage.x + 160} y1="70" x2={stage.x + 200} y2="70" className="wb-fig-arrow" markerEnd="url(#wb-flow-arrow)" />
          )}
        </g>
      ))}
      {/* 返工带：审查 → 施工，明确带判词回退 */}
      <path d="M 640,108 V 142 H 460 V 112" className="wb-fig-arrow" strokeDasharray="4,3" markerEnd="url(#wb-flow-arrow)" />
      <text x="494" y="136" fontFamily={FONT} fontSize="11" fill="var(--wb-ink-2)">return · 带判词回到施工</text>
      {/* 终态带：完成是主终态，中止是弱化异常终态 */}
      <rect x="20" y="168" width="448" height="48" rx="6" className="wb-fig-record wb-fig-record--primary" />
      <text x="36" y="198" fontFamily={FONT} fontSize="12" fill="var(--wb-ink-2)">完成终态：关票并写入冒险日志（成功 / 失败 / 取消都留记录）</text>
      <rect x="492" y="168" width="448" height="48" rx="6" className="wb-fig-record wb-fig-record--muted" />
      <text x="508" y="198" fontFamily={FONT} fontSize="11" fill="var(--wb-ink-3)">异常中止：红线 / 缺输入 / 连续失败 → 保留产出并报人</text>
    </svg>
  );
}

// 图 4：跨模型借兵流程。
function BorrowFigure() {
  const steps = [
    {x: 20, title: '判要不要借', sub: '不中就自己做'},
    {x: 188, title: '按域选成员', sub: '只取已装'},
    {x: 356, title: '选场景卡', sub: 'plan/check/work/review/ask'},
    {x: 524, title: '包票派活', sub: 'work 用干净副本'},
    {x: 692, title: '核实交回', sub: '主会话拍板'},
  ];
  return (
    <svg className="wb-fig-svg" viewBox="0 0 960 220" role="img" aria-labelledby="wb-borrow-title wb-borrow-desc">
      <title id="wb-borrow-title">跨模型借兵流程</title>
      <desc id="wb-borrow-desc">主会话判要不要借、按四域选已装成员、用场景卡包票、在干净副本派活、逐条核实后交回流程。</desc>
      <defs>
        <marker id="wb-borrow-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,0 L8,4 L0,8 Z" fill="var(--wb-ink-4)" />
        </marker>
      </defs>
      {steps.map((step, index) => (
        <g key={step.title}>
          <rect x={step.x} y="32" width="148" height="80" rx="6" className={index === 4 ? 'wb-fig-node wb-fig-node--accent' : 'wb-fig-node'} />
          <text x={step.x + 12} y="58" fontFamily={FONT} fontSize="12" fontWeight="600" fill="var(--wb-ink)">{step.title}</text>
          <text x={step.x + 12} y="80" fontFamily={FONT} fontSize="10" fill="var(--wb-ink-2)">{step.sub}</text>
          {index < steps.length - 1 && (
            <line x1={step.x + 148} y1="72" x2={step.x + 188} y2="72" className="wb-fig-arrow" markerEnd="url(#wb-borrow-arrow)" />
          )}
        </g>
      ))}
      <text x="24" y="148" fontFamily={FONT} fontSize="11" fill="var(--wb-ink-3)">借兵只换执行者不换流程；票、运行实例、门、判词仍归执行内核。成员表从派活成员正本读取，不在页面写死模型。</text>
      <text x="24" y="172" fontFamily={FONT} fontSize="11" fill="var(--wb-ink-3)">护栏：主会话拍板 + 派活深度固定 1 层；不钉模型，仅团长点名才指定模型且先查清单。</text>
    </svg>
  );
}

// S1（#153）：页内导航与分块顺序一致——术语/地图（引子）→ 理解（gold）→
// 职业（四域壳）→ 能力（场景/登记册/在岗角色/装配）→ 执行（流程/fleet/分层/路由）→
// 记录（记忆四层/打包边界/数字与正本）。QUICK_NAV 只列模块锚点，fleet/package
// 紧邻其模块锚点（流程/正本），顺序仍同步。
const QUICK_NAV: [string, string][] = [
  ['术语', 'glossary'],
  ['地图', 'map'],
  ['理解', 'gold'],
  ['职业', 'domains'],
  ['场景', 'scenes'],
  ['能力', 'capability'],
  ['在岗角色', 'roles'],
  ['装配', 'rolelayer'],
  ['流程', 'flow'],
  ['分层', 'layers'],
  ['路由', 'routes'],
  ['记录', 'memory-layers'],
  ['正本', 'sources'],
];

// S1 别名：旧「情景」分块与情景卡 id 的深链接不死——
// 情景分块与 code/design/incident/govern 四卡收敛到场景全量表，borrow 卡去路由块，
// idea 卡（记想法/runbook/交接）去记录块记忆四层；jump 与挂载落位统一走这里。
const SECTION_ALIASES: Record<string, string> = {
  scenarios: 'scenes',
  code: 'scenes',
  design: 'scenes',
  incident: 'scenes',
  govern: 'scenes',
  borrow: 'routes',
  idea: 'memory-layers',
};

const GLOSSARY_ROWS: string[][] = [
  ['战士 · 编程域', 'warrior', '改代码、补测试、出补丁，不碰出稿与发版。'],
  ['德鲁伊 · 设计域', 'druid', '文字、视觉、分镜、原型，出稿不出码。'],
  ['猎人 · 运维域', 'hunter', '先止损再复盘，不猜根因。'],
  ['圣骑士 · 治理诊断域', 'paladin', '出诊断与候选处方，不动刀、不签字。'],
  ['借兵四域', 'warrior / druid / hunter / paladin（仅派活，非角色层级）', '跨模型派活时只从这四域选已装成员；牧师不在借兵域里。'],
  ['牧师 · 治理执行臂', 'priest', '照签字处方清理与改名，留样、病历、复查；四域收活之外，不接新诊断。'],
  ['通用工程流程', 'gold', '一句话需求判断、开票、施工、审查、发货。'],
  ['参谋部', 'staff', '需求大或方向未定时拷问、定稿、拆票草案。'],
  ['执行内核', 'fleet', '一个票一个运行实例，管任务图、工作树、门与发货。'],
  ['跨模型派活路由', 'cast-route', '按借兵四域借另一个模型独立做一轮，主会话仍拍板。'],
  ['票', 'ticket / Issue', '一张可执行任务，写清目标、验收标准、允许与禁止。'],
  ['运行实例', 'run', '一张票的一次执行，记任务图、工作树与断点。'],
  ['门', 'gate', '发货前必须过的检查点，过了才能合并推送。'],
  ['判词', 'accept / return / defer', '审查者给的结果：接受、打回或暂缓。'],
  ['发货 / 收尾', 'merge → push → close', '合并、推送、关票，把结果写回记录面。'],
  ['创作与评审技能集', 'studio / 武器集（旧叫法，注册表中仍作插件显示名）', '立项、文案、视觉、分镜、原型、评审、交付规格、无障碍、终审、投放。'],
  ['共享默认值 / 不可违反底线', 'Default / Invariant', '前者项目可有理由覆盖，后者谁都不能取消。'],
];

type Alignment = {
  head: string;
  digest: string;
  red: number;
  checks: {name: string; status: string; detail: string}[];
} | null;

export function StructurePage() {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [globalQuery, setGlobalQuery] = useState('');
  const [activeSection, setActiveSection] = useState('glossary');
  // S3（#155）记录块实时状态：看板走既有 useLiveBoard 数据链（8892 活数据/快照兜底），
  // 记忆读本机 8891 /api/status；数字全部来自响应，不手写。
  const board = useLiveBoard();
  const [memoryText, setMemoryText] = useState('正在取记忆服务状态…');
  useEffect(() => {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 5000);
    fetch('http://127.0.0.1:8891/api/status', {cache: 'no-store', signal: ctrl.signal})
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<{services?: {name?: string; port?: number; up?: boolean}[]}>;
      })
      .then((data) => {
        const services = Array.isArray(data?.services) ? data.services : [];
        if (!services.length) {
          setMemoryText('8891 已响应，但状态里没有服务清单');
          return;
        }
        const up = services.filter((s) => s?.up).length;
        setMemoryText(`${up}/${services.length} 个服务在跑（${services.map((s) => `${s.name ?? '?'}：${s.up ? '在跑' : '停'} ${s.port ?? '?'}`).join(' · ')}）`);
      })
      .catch((error: unknown) => {
        setMemoryText(`未取到（8891 未在跑或跨源受限：${error instanceof Error ? error.message : '请求失败'}）`);
      })
      .finally(() => clearTimeout(timer));
    return () => {
      ctrl.abort();
      clearTimeout(timer);
    };
  }, []);
  const openerRef = useRef<HTMLElement | null>(null);
  const alignment = (ROUTE_DATA as {alignment?: Alignment}).alignment ?? null;
  const open = (item: Detail, opener?: HTMLElement | null) => {
    openerRef.current = opener ?? (document.activeElement as HTMLElement | null);
    setDetail(item);
  };
  const close = () => {
    setDetail(null);
    const opener = openerRef.current;
    openerRef.current = null;
    requestAnimationFrame(() => opener?.focus?.());
  };
  const setHash = (fullId: string) => {
    // 内层 iframe 的 hash 不进外层地址栏；顺手同步顶层，复制链接也能直达。
    try { window.history.replaceState(null, '', `#${fullId}`); } catch { /* 沙箱外层不可写时不影响内层 */ }
    try { window.top?.history.replaceState(null, '', `#${fullId}`); } catch { /* 跨源时静默 */ }
  };
  const jump = (id: string) => {
    const resolved = SECTION_ALIASES[id] ?? id;
    const target = document.getElementById(`structure-${resolved}`);
    if (!target) return;
    target.scrollIntoView({behavior: 'smooth', block: 'start'});
    setHash(`structure-${resolved}`);
    setActiveSection(resolved);
  };
  // 目录高亮：滚到哪段就亮哪条。
  useEffect(() => {
    const sections = QUICK_NAV.map(([, id]) => document.getElementById(`structure-${id}`)).filter((el): el is HTMLElement => !!el);
    if (!sections.length || typeof IntersectionObserver === 'undefined') return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((entry) => entry.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        const first = visible[0];
        if (first) setActiveSection(first.target.id.replace('structure-', ''));
      },
      {rootMargin: '-12% 0px -70% 0px', threshold: 0},
    );
    sections.forEach((section) => observer.observe(section));
    return () => observer.disconnect();
  }, []);

  // 打开页面时按 URL 锚点落位；带卡片 id 时直接打开那张卡的详情。
  // S1：挂载落位之外再听 hashchange——老链接（#structure-scenarios、#<情景卡id>）
  // 在页内被写入时也能改写到新分块并落位，不死链。
  useEffect(() => {
    const applyHash = () => {
      let raw = window.location.hash.replace(/^#/, '');
      if (!raw) {
        try { raw = window.top?.location.hash.replace(/^#/, '') ?? ''; } catch { raw = ''; }
      }
      if (!raw?.startsWith('structure-') && !SECTION_ALIASES[raw] && !domains.some((item) => item.id === raw)) return;
      const id = raw.replace(/^structure-/, '');
      const aliased = SECTION_ALIASES[id];
      if (aliased) {
        const section = document.getElementById(`structure-${aliased}`);
        if (section) {
          section.scrollIntoView({block: 'start'});
          setActiveSection(aliased);
          setHash(`structure-${aliased}`);
        }
        return;
      }
      const section = document.getElementById(`structure-${id}`);
      if (section) {
        section.scrollIntoView({block: 'start'});
        setActiveSection(id);
        return;
      }
      const card = domains.find((item) => item.id === id);
      if (card) {
        setDetail(card);
        requestAnimationFrame(() => document.getElementById(id)?.scrollIntoView({block: 'center'}));
      }
    };
    applyHash();
    window.addEventListener('hashchange', applyHash);
    return () => window.removeEventListener('hashchange', applyHash);
  }, []);

  const routeDomains = ROUTE_DATA.domains as Record<string, {why: string; scenes: string[]; members: string[]}>;
  const activeProfiles = ROUTE_DATA.profiles as {profileId: string; role: string; tier: string; entry: string; skills: string[]}[];
  const activeRoles = ROUTE_DATA.roles as {id: string; name: string; defaultEntry: boolean; topRouter: boolean; projectLead: string; status: string}[];
  const skillDomains = ROUTE_DATA.skillDomains as Record<string, string[]>;
  const packageLayout = ROUTE_DATA.packageLayout as {repoOnly: string[]; scaffoldKeys: string[]; hostPayloadKeys: string[]; adapters: string[]};
  const fleetCore = ROUTE_DATA.fleetCore as {consts: {key: string; label: string; value: string; src: string}[]; subcommands: string[]};
  const memoryLayers = ROUTE_DATA.memoryLayers as {layer: string; bank: string; include: string; exclude: string}[];
  const sourceLedger = ROUTE_DATA.sourceLedger as {path: string; sha1: string}[];
  const scenesFull = ROUTE_DATA.scenesFull as {name: string; display: string; call: string; when: string; prefer: string[]; task: string; after: string; absorbs: string; isDefault: boolean}[];
  const roleLayer = ROUTE_DATA.roleLayer as {protocolFiles: {name: string; chars: number; sha1: string}[]; roleInstructions: string[]; contracts: string[]; overrides: string[]};
  const presetsData = ROUTE_DATA.presets as {name: string; description: string; mode: string; roles: string; lead: string; tier: string; budget: string; permissions: string; posture: string; expires: string; skills: string}[];
  const alignmentText = !alignment
    ? '暂无记录（提交后由钩子生成 logs/sync-alignment.json）'
    : alignment.red
      ? `有 ${alignment.red} 项未对齐：${alignment.checks.filter((check) => check.status === 'fail').map((check) => check.name).join('、') || '未知'}（head ${alignment.head}）`
      : `已对齐 · head ${alignment.head} · 指纹 ${alignment.digest.slice(0, 12)}…（本机对齐状态，只显内容项）`;
  const jumpToCard = (id: string) => {
    document.getElementById(id)?.scrollIntoView({behavior: 'smooth', block: 'center'});
    setHash(id);
  };
  const searchEntries = [
    ...GLOSSARY_ROWS.map((row) => ({key: `term-${row[1]}`, kind: '术语', title: `${row[0]}（${row[1]}）`, snippet: row[2], haystack: row.join(' '), run: () => jump('glossary')})),
    ...domains.map((item) => ({key: `domain-${item.id}`, kind: '域卡片', title: `${item.eyebrow} · ${item.title}`, snippet: item.lead, haystack: [item.eyebrow, item.title, item.lead, item.what, ...item.when, ...item.skills].join(' '), run: () => jumpToCard(item.id)})),
    ...activeRoles.map((role) => ({key: `role-${role.id}`, kind: '在岗角色', title: role.name, snippet: role.projectLead || (role.defaultEntry ? '默认入口' : ''), haystack: [role.name, role.id, role.projectLead].join(' '), run: () => jump('roles')})),
    ...DATA.pluginsDetail.map((plugin) => ({key: `plugin-${plugin.name}`, kind: '插件', title: `${plugin.displayName}（${plugin.name}）`, snippet: `${plugin.count} 个技能 · v${plugin.version}`, haystack: [plugin.name, plugin.displayName, plugin.description].join(' '), run: () => jump('sources')})),
    ...scenesFull.map((scene) => ({key: `scene-${scene.name}`, kind: '场景正本', title: `${scene.display || scene.name}（${scene.name}）`, snippet: scene.when, haystack: [scene.name, scene.display, scene.call, scene.when, scene.task, ...scene.prefer].join(' '), run: () => jump('scenes')})),
  ];
  const globalKeyword = globalQuery.trim().toLowerCase();
  // D1（#147）：计数用截断前总数，显示仍只取前 8 条，文案明示截断。
  const allSearchHits = globalKeyword
    ? searchEntries.filter((entry) => entry.haystack.toLowerCase().includes(globalKeyword))
    : [];
  const searchHits = allSearchHits.slice(0, 8);
  const openPlugin = (plugin: (typeof DATA.pluginsDetail)[number]) => {
    const list = (DATA.skillsByPlugin as Record<string, {name: string; summary: string}[]>)[plugin.name] ?? [];
    setDetail({
      id: `plugin-${plugin.name}`,
      eyebrow: `插件 · ${plugin.name}`,
      title: plugin.displayName,
      lead: plugin.description,
      what: `版本 ${plugin.version}，共 ${plugin.count} 个技能。下面是从 registry.json 构建期读到的技能清单。`,
      when: [],
      skills: list.map((skill) => `${skill.name}：${skill.summary}`),
      not: [],
      output: `共 ${plugin.count} 个技能；明细以 registry.json 与各 SKILL.md 为准。`,
      canon: 'registry.json → DATA.skillsByPlugin',
    });
  };

  return (
    <VStack gap={6}>
      <PageHeader
        title="结构概览"
        lede="从总览图进，按四域、场景、流程和路由一层层点开。每张卡片都能看细节与正本指针。只想看当前数字，回左栏「总览」。"
        meta="数字来自 registry.json / ui/pages.json；域与场景是按 SKILL.md 做的编辑性整理，正本以 SKILL.md 为准。真实看板与记忆状态在「看板与中控」「记忆」页。"
      />

      <nav className="wb-quick-nav" aria-label="结构页快捷目录">
        {QUICK_NAV.map(([label, target]) => (
          <button key={target} type="button" className={activeSection === target ? 'is-active' : undefined} aria-current={activeSection === target ? 'location' : undefined} onClick={() => jump(target)}>{label}</button>
        ))}
      </nav>

      <div className="wb-global-search">
        <input
          type="search"
          className="wb-filter-input"
          value={globalQuery}
          onChange={(event) => setGlobalQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && searchHits[0]) {
              event.preventDefault();
              searchHits[0].run();
            }
          }}
          placeholder="全页搜索：牧师、救火、gold、cast-route、runbook…"
          aria-label="全页搜索"
        />
        {globalKeyword ? (
          searchHits.length ? (
            <VStack gap={0.5} className="wb-search-results">
              {searchHits.map((hit) => (
                <button key={hit.key} type="button" className="wb-search-hit" onClick={hit.run}>
                  <Text color="secondary">{hit.kind}</Text>
                  <Text weight="semibold">{hit.title}</Text>
                  <Text color="secondary">{hit.snippet}</Text>
                </button>
              ))}
              <Text color="secondary">
                {allSearchHits.length > searchHits.length
                  ? `共 ${allSearchHits.length} 条结果（显示前 ${searchHits.length} 条），回车或点击直达。`
                  : `共 ${allSearchHits.length} 条结果，回车或点击直达。`}
              </Text>
            </VStack>
          ) : (
            <Text color="secondary">没有匹配项，换个词试试，比如“牧师”“救火”“gold”“借模型”。</Text>
          )
        ) : (
          <Text color="secondary">搜术语、域、场景、插件技能和在岗角色；点结果直达对应段落或卡片。</Text>
        )}
      </div>

      <Section title="中文优先术语表" description="中文是主说法，英文和工程名只作辅助；工作台后续统一按这张表措辞。" id="structure-glossary">
        <MiniTable
          head={['主说法（中文）', '辅助名 / 工程名', '一句话']}
          rows={GLOSSARY_ROWS}
        />
      </Section>

      <Section title="先看地图" description="五站脊柱：入口 → 定域 → 能力 → 执行 → 记录。点节点跳到下文。" id="structure-map">
        <Figure label="kai-mode 总览地图"><MapFigure onJump={jump} /></Figure>
      </Section>

      <Section
        title="完整流程：从一句话到发货（gold）"
        description="作业手册是 skills/gold/SKILL.md，本页只画线、不复述正文：先三级校准听懂，再定域派给职业里的域壳，最后开票施工、独立审查、发货收尾。走哪条场景路由见下方全量表。"
        id="structure-gold"
      >
        <Steps
          items={[
            {title: '入口分诊', body: '侍从长（鲨鱼妹）接住一句话；只是问问题当场答，不开票。'},
            {title: '听懂校准', body: '先复述确认理解（in-your-own-words）；重大歧义才拷问定方向（grilling）；谈定压成执行依据（to-spec）。速推走预检卡一次问完。'},
            {title: '定域派活', body: '按产物形态定域：改代码交战士、出稿交德鲁伊、救火交猎人、查规矩交圣骑士（见下方职业块）。'},
            {title: '开票', body: '六件套齐了才开工：目标、逐条可机检的验收、允许修改、禁止修改、验证命令、依赖与红线。'},
            {title: '施工', body: '执行内核开独立工作树派子会话施工，施工者不自己验收自己。'},
            {title: '审查', body: '独立上下文逐条对验收标准出判词（accept / return / defer）。'},
            {title: '发货收尾', body: '合并推送关票，过知识对齐门留痕，最后白话回报。'},
          ]}
        />
        {/* S2（#154）：三级需求校准表逐项对照 gold §1 原文（判断与指针层），本页不自创口径；方法细节看原版技能，本仓零拷贝。 */}
        <Text weight="semibold">三级需求校准（gold §1）</Text>
        <MiniTable
          head={['级', '何时用', '按名调用（上游原版）', '本仓追加约束', '出口']}
          rows={[
            ['第一级 理解校验（默认轻量，默认开）', '每次接单', 'in-your-own-words', '复述 2–3 行：目标＋实际问题／预期结果／我看到的理解偏差', '简单任务过了第一级直接进 §2，不访谈'],
            ['第二级 深度需求挖掘（触发才加载）', '重大歧义／复杂决策／高风险（方向未定／跨模块／动数据或权限）', 'grilling（与 grill-me 择一不连用；怎么问的判据住 principles §拷问一次一问）', '能查到的事实自己查，只把真取舍问用户；不一轮列整个前沿', '关键问题清零后请用户确认，确认前不动手'],
            ['第三级 交付校准（开票前）', '确认结果要压成执行依据时', '多阶段／有取舍 → to-spec（落 handoff/20-plan）或 domain-modeling（ADR／术语）；单票 → 直接进 §2 开票六件套', '显式列出「未确认的假设」，不许静默', '执行依据落定，进 §2'],
          ]}
        />
        <Text type="supporting">例外（优先）：速推走预检卡一次问完（gold §1.5），不走第二级逐问。终点：第一级过关（简单任务）或第二级关键问题清零并获确认，再以第三级压成执行依据进开票。正本：skills/gold/SKILL.md（§0 入口与定域、§1 三级需求校准、§2 判断走哪条）；红线贯穿全程，命中即停下来问人。</Text>
      </Section>

      <Section title="按产物形态收活的四域壳＋治理执行臂：我该把活交给谁" description="四个域壳按产物形态收活；牧师是非域的治理执行臂，只执行已签字的处方，不是战士，也不是设计能力。点卡片看细节。" id="structure-domains">
        <div className="wb-detail-grid">
          {domains.filter((item) => item.id !== 'priest').map((item) => <DetailCard key={item.id} detail={item} onOpen={open} />)}
        </div>
        <Text color="secondary">四域收活；牧师只执行已签字的治理处方，不自己诊断。</Text>
        <div className="wb-domain-extras">
          {domains.filter((item) => item.id === 'priest').map((item) => (
            <DetailCard key={item.id} detail={{...item, eyebrow: `非域 · ${item.eyebrow}`}} onOpen={open} />
          ))}
        </div>
      </Section>

      <Section title="场景全量表：roles/scenes 现场读" description="构建期从场景正本 frontmatter 生成；标「默认」的场景是没点名任务时的兜底。" id="structure-scenes">
        <MiniTable
          head={['场景', '派给谁', '什么时候用', '自带技能', '这一轮做什么', '做完之后', '并入的旧职业']}
          rows={scenesFull.map((scene) => [
            `${scene.display || scene.name}${scene.isDefault ? '（默认）' : ''}`,
            scene.call,
            scene.when,
            scene.prefer.join('、'),
            scene.task,
            scene.after,
            scene.absorbs,
          ])}
        />
      </Section>

      <Section title="能力登记册按域登记" description="只列在 capability-registry 里显式填了 domain 的技能；多数通用技能 domain 为空，按需调用。" id="structure-capability">
        <MiniTable
          head={['域', '已显式登记技能', '说明']}
          rows={Object.entries(skillDomains).map(([key, names]) => [
            key,
            names.join(' · '),
            key === 'paladin' ? '含圣骑士与治理执行臂牧师等' : '其余多数技能为通用件，不绑定单一域',
          ])}
        />
      </Section>

      <Section title="在岗角色与授权技能" description="只列正本里状态为在岗的角色与配置；入口、职责字段与授权技能都从正本构建期读入。" id="structure-roles">
        <MiniTable
          head={['角色', '入口 / 职责', '已授权技能']}
          rows={activeRoles.map((role) => {
            const profile = activeProfiles.find((item) => item.role === role.id);
            const entry = role.defaultEntry && role.topRouter ? '默认入口 · 顶层路由' : role.projectLead ? `项目线队长 · ${role.projectLead}` : role.projectLead || '—';
            return [
              role.name,
              entry,
              profile ? `${profile.skills.length} 项：${profile.skills.join(' · ')}` : '未登记配置',
            ];
          })}
        />
        <Text color="secondary">已退役角色不列；换角色或改授权时，下次构建自动更新。</Text>
      </Section>

      <Section title="角色层、团队层与装配" description="核心协议逐字共用、角色指令按人一份；preset 决定谁持有、什么权限、带什么工具。" id="structure-rolelayer">
        <KeyValue
          rows={[
            {label: '核心协议', value: roleLayer.protocolFiles.map((file) => `${file.name} · ${file.chars} 字符 · sha1 ${file.sha1}`).join('；') || '未读取到'},
            {label: '角色指令', value: `${roleLayer.roleInstructions.length} 份：${roleLayer.roleInstructions.map((name) => name.replace(/\.md$/, '')).join('、')}`},
            {label: '共享契约', value: roleLayer.contracts.join('、')},
            {label: '输出覆盖层', value: `${roleLayer.overrides.length} 份：${roleLayer.overrides.join('、')}`},
          ]}
        />
        <MiniTable
          head={['preset', 'roles / lead', '档位', '预算', '权限', '姿态', '到期', '自带技能']}
          rows={presetsData.map((preset) => [
            `${preset.name}${preset.description ? `（${preset.description}）` : ''}`,
            `${preset.roles} / ${preset.lead}`,
            preset.tier,
            preset.budget,
            preset.permissions,
            preset.posture,
            preset.expires,
            preset.skills,
          ])}
        />
      </Section>

      <Section title="任务怎么走" description="一张票的状态机：主轨五阶段，审查可返工，完成是主终态，中止是异常终态。术语见上方术语表。" id="structure-flow">
        <Figure label="任务闭环状态机"><FlowFigure /></Figure>
      </Section>

      <Section title="fleet 内核常量与命令面" description="常量与状态值取自 engine/coding 源码现场解析，带文件行号；命令面现场解析 cli.py。" id="structure-fleet">
        <MiniTable
          head={['常量', '含义', '取值', '出处']}
          rows={fleetCore.consts.map((item) => [item.key, item.label, item.value, item.src])}
        />
        <Text color="secondary">命令面（{fleetCore.subcommands.length} 个子命令）：{fleetCore.subcommands.join(' · ')}</Text>
      </Section>

      <Section title="规范分层 L0–L3" description="这是约束层级，不是流程；别和四域、场景/角色/工具/执行四层混用。" id="structure-layers">
        <Figure label="规范分层 L0 到 L3"><LayersFigure /></Figure>
      </Section>

      <Section title="路由：谁接、借谁来干" description="入口分诊与借兵四域派活是两件事，拆成表和图。提交后同步另在「数字与正本」。" id="structure-routes">
        <MiniTable
          head={['路由', '怎么走', '落点']}
          rows={[
            ['入口分诊', '用户一句话 → 前台分诊（侍从长）判域 → 项目负责人 / 无归属自己上手', '通用流程判断 → 四域 / 执行内核'],
            ['跨模型借兵', '主会话判要不要借 → 借兵四域选已装成员 → 场景卡包票 → 核实后交回', '跨模型派活路由 → 执行内核票与门'],
          ]}
        />
        <Figure label="跨模型借兵流程"><BorrowFigure /></Figure>
        <MiniTable
          head={['域', '什么时候借', '首选场景', '本机已装成员']}
          rows={Object.entries(routeDomains).map(([key, value]) => [key, value.why, value.scenes.join(' / '), value.members.join(' · ')])}
        />
        <Text color="secondary">借兵四域只用于派活路由，不是角色层级；牧师不在成员域里。</Text>
      </Section>

      <Section title="记忆四层" description="一条记忆只进一个库；判据正本在 roles/memory-bank-policy.md。" id="structure-memory-layers">
        <MiniTable
          head={['层', 'bank_id', '收什么', '不收什么']}
          rows={memoryLayers.map((layer) => [layer.layer, layer.bank, layer.include, layer.exclude])}
        />
        {/* S3（#155）：记录块实时状态入口——数字走既有数据链（看板 8892、记忆 8891），不手写；取不到如实注明回退口径。 */}
        <KeyValue
          rows={[
            {
              label: '看板实时状态',
              value:
                board.origin === 'runtime'
                  ? `总卡 ${board.live.total} · 在办 ${board.live.openTotal} · 已收尾 ${board.live.closedTotal}（8892 运行时活数据）`
                  : `构建快照兜底：总卡 ${board.live.total} · 在办 ${board.live.openTotal} · 已收尾 ${board.live.closedTotal}${board.error ? `（8892 取不到：${board.error}）` : ''}`,
            },
            {label: '记忆服务状态', value: memoryText},
          ]}
        />
        <Text type="supporting">
          入口：
          <Link href="#page-board">看板与中控页</Link>
          {' · '}
          <Link href="#page-console">记忆页</Link>
          。实时状态只反映本机服务当下读数；服务没在跑时这里会写明取不到，不编造数字。
        </Text>
      </Section>

      <Section title="打包边界与宿主适配" description="清单正本在 manifests/package-layout.json，构建期现场读。" id="structure-package">
        <KeyValue
          rows={[
            {label: 'repo_only（仓内自有）', value: `${packageLayout.repoOnly.length} 项（前 12）：${packageLayout.repoOnly.slice(0, 12).join('、')}${packageLayout.repoOnly.length > 12 ? '…' : ''}`},
            {label: 'project_scaffold 键', value: packageLayout.scaffoldKeys.filter((key) => !key.startsWith('_')).join('、')},
            {label: 'host_payload 键', value: packageLayout.hostPayloadKeys.join('、')},
            {label: '宿主适配', value: packageLayout.adapters.join('、')},
          ]}
        />
      </Section>

      <Section title="数字与正本" description="计数构建期取真源；结构和流程文字是编辑性整理，不取代正本。" id="structure-sources">
        <KeyValue
          rows={[
            {label: '技能', value: `${DATA.skills} 条，按插件分组`},
            {label: '插件', value: `${DATA.plugins} 个`},
            {label: '导航', value: `${DATA.pages} 项`},
            {label: '真源指纹', value: `内容哈希 ${DATA.sourceHash.slice(0, 12)}…（registry.json＋ui/pages.json＋install-profiles.json 内容哈希，内容不变则不变）；派活成员观测于 ${ROUTE_DATA.observedAt}`},
            {label: '真源', value: 'registry.json ＋ ui/pages.json ＋ manifests/install-profiles.json ＋ manifests/capability-registry.json ＋ adapters/profiles.json ＋ adapters/role-person-ids.json ＋ skills/cast-route/references/members.json'},
            {label: '刷新', value: 'gen-data / gen-structure 在构建期生成数据；refresh-watch 热监听真源，变更约 1.5 秒后重建，哈希不变则跳过发布。当前为单 worker 持锁，watchdog 只认锁内进程；另有 30 分钟兜底与自愈。'},
            {label: '提交后同步', value: 'commit / pull → downstream-sync 钩子 → 宿主清单 / 中央技能库 / OpenBot 投影 → 哈希对齐（真源指纹核对回执提交号、OpenBot 投影、生成数据与宿主落点面；状态见 logs/sync-alignment.json，doctor 的 sync-alignment 项复验）；日志 logs/downstream-sync.log。'},
            {label: '提交后对齐', value: alignmentText},
            {label: '守护状态', value: `刷新守护 ${DAEMON.alive ? '在跑' : '未运行'}（pid ${DAEMON.pid ?? '-'}，状态更新于 ${DAEMON.checkAt ?? '-'}；守护状态是运行时状态、状态无变化时不改时间戳，这个时间是该状态的生效时刻）`},
          ]}
        />
        <MiniTable
          head={['插件', '中文名', '职责', '技能数', '版本', '明细']}
          rows={DATA.pluginsDetail.map((plugin) => [
            plugin.name,
            plugin.displayName,
            plugin.description,
            `${plugin.count}`,
            plugin.version,
            <button key={plugin.name} type="button" className="wb-link-btn" onClick={() => openPlugin(plugin)}>查看技能</button>,
          ])}
        />
        <Text weight="semibold">源文件台账</Text>
        <Text color="secondary">构建期现场读内容指纹（sha1 前 8 位，只认内容、不认修改时间，touch 不改变指纹）；提交后的实时核验看上方「提交后对齐」行（真源指纹与回执）。</Text>
        <MiniTable
          head={['源文件', '内容指纹（sha1 前 8 位）']}
          rows={sourceLedger.map((row) => [row.path, row.sha1])}
        />
        <button type="button" className="wb-link-btn" onClick={() => window.location.reload()}>重新读取最新状态</button>
      </Section>

      {detail && <DetailDialog detail={detail} onClose={close} />}
    </VStack>
  );
}
