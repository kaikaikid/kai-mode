// 造 agent 输入卡：从 ui/artifacts/make-agent-input.html 迁入。
// 五项必答 -> 右侧草稿 + 硬规则自检；验收判据与 check-skill.py 路径来自真源。
import {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {CheckboxInput} from '@astryxdesign/core/CheckboxInput';
import {CodeBlock} from '@astryxdesign/core/CodeBlock';
import {Heading} from '@astryxdesign/core/Heading';
import {HStack} from '@astryxdesign/core/HStack';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {TextInput} from '@astryxdesign/core/TextInput';
import {VStack} from '@astryxdesign/core/VStack';

const CHECK_SKILL = 'skills/make-agent/scripts/check-skill.py';

function listOf(value: string): string[] {
  return value
    .split(/[,，、\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

interface DraftInput {
  job: string;
  trig: string;
  out: string;
  no: string;
  acc: string;
  face: boolean;
  mine: boolean;
}

function buildDraft(input: DraftInput): string {
  const trig = listOf(input.trig);
  const no = listOf(input.no);
  const noRules = no.length ? no.slice(0, 5) : ['<不做什么>'];
  const lines = [
    '---',
    'name: <kebab-case 名>',
    'status: active',
    'sources: []',
    'description: >',
    `  ${input.job || '<做什么>'}。`,
    `  触发：${trig.length ? trig.map((item) => `「${item}」`).join('、') : '<触发词>'}。`,
    `  不做：${no.length ? no.join('；') : '<不做什么>'}。`,
    'version: 0.1.0',
    '---',
    '',
    `# ${input.job || '<job>'}`,
    '',
    '## 交付',
    `- ${input.out || '<交什么>'}`,
    '',
    '## 硬规则（≤7 条，每条可判真假）',
    ...noRules.map((item, index) => `${index + 1}. ${item}`),
    `${noRules.length + 1}. 单文件 ≤120 行；引用只给路径不内联`,
    `${noRules.length + 2}. 出稿必过 \`${CHECK_SKILL}\`，红不许交`,
    '',
    '## 验收',
    `- ${input.acc || '<怎么算成>'}`,
    `- \`python ${CHECK_SKILL} <技能目录>\` 全绿`,
    '',
    '## 交差三行',
    '1. 做了什么：路径 + 文件数 + 行数',
    '2. 证据：校验脚本真实输出（转述不算）',
    '3. 还欠什么：没验证的假设 / 要人拍板的分歧',
  ];
  if (input.mine) {
    lines.push(
      '',
      '## 挖历史（先跑再写）',
      '- 按时间切片：近 1 周 / 2~4 周前 / 更早',
      '- 每片只取：被纠正过的、反复强调的、主动跳过的',
      '- 同一偏好 ≥2 片独立出现才写，单次丢弃',
    );
  }
  if (input.face) {
    lines.push('', '## 面（表单页，另托管不进技能目录）', '- 只收输入，规则仍住骨', '- 出页后给地址，明说不共享');
  }
  return lines.join('\n');
}

function buildWarnings(input: DraftInput): string[] {
  const warnings: string[] = [];
  if (!input.job) warnings.push('job 没写：一句话说不清它干哪一件，回问一遍。');
  if (listOf(input.trig).length < 2) warnings.push('触发词少于 2 个：人的口语说法没覆盖，触发会漏。');
  if (!listOf(input.no).length) warnings.push('不做什么是空的：写不出边界，等于什么都能干。');
  if (!input.acc) warnings.push('验收没写：交差没有判据。');
  // D3（#149）：收紧到能数/能跑/能看的判据——rc=0、退出码 0、命令/脚本通过、全绿、
  // 带阿拉伯数字的量词（300 行、3 秒、≥2 处）。「抽一行路由能独立干完」里的一行是
  // 汉字数词、不命中，正确判为形容词式验收（旧正则里的「行」让它误判通过）。
  else if (!/(rc\s*[:=]\s*0|退出码\s*0|命令[^\n。]{0,12}(通过|rc)|脚本[^\n。]{0,12}(通过|rc\s*[:=]\s*0)|全绿|\d+\s*(行|字|秒|个|文件|张|条|篇|次)|[≥≤]\s*\d+|\d+\s*(≥|≤|以内|至少|至多))/.test(input.acc))
    warnings.push('验收像形容词：换成能数、能跑、能看的判据（如 rc=0、带数字的上限、脚本通过）。');
  return warnings;
}

export function MakeAgentPage() {
  const [input, setInput] = useState<DraftInput>({
    job: '',
    trig: '',
    out: '',
    no: '',
    acc: '',
    face: false,
    mine: false,
  });
  const set = <K extends keyof DraftInput>(key: K, value: DraftInput[K]) =>
    setInput((current) => ({...current, [key]: value}));
  const [status, setStatus] = useState('');

  const draft = buildDraft(input);
  const warnings = buildWarnings(input);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(draft);
      setStatus('已复制');
    } catch {
      setStatus('复制失败，手动选中');
    }
    setTimeout(() => setStatus(''), 2000);
  };

  const download = () => {
    const blob = new Blob([draft], {type: 'text/markdown;charset=utf-8'});
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'SKILL-draft.md';
    link.click();
    URL.revokeObjectURL(link.href);
    setStatus('已下载');
    setTimeout(() => setStatus(''), 2000);
  };

  return (
    <VStack gap={3}>
      <Heading level={1}>造 agent</Heading>
      <Text type="supporting">五项填完再开工。右边出的草稿自带硬规则自检，红字是还没答清的项。</Text>
      {/* D3（#149）：左右两栏死宽（420/520）改弹性网格，窄屏单列、无横向溢出。 */}
      <div className="wb-make-grid">
        <div className="wb-make-form">
        <VStack gap={2}>
          <Heading level={2}>五项必答</Heading>
          <TextInput
            label="job 一句话：它干哪一件"
            value={input.job}
            onChange={(value) => set('job', value)}
            placeholder="例：把一段操作记录做成可复用技能"
          />
          <TextInput
            label="入口 / 触发词（逗号分隔）"
            value={input.trig}
            onChange={(value) => set('trig', value)}
            placeholder="造 agent, 做个 bot, 把这活自动化"
          />
          <TextInput
            label="输出：交什么"
            value={input.out}
            onChange={(value) => set('out', value)}
            placeholder="例：技能目录 + 校验脚本 + 三行交差"
          />
          <TextArea
            label="不做什么（至少一条）"
            value={input.no}
            onChange={(value) => set('no', value)}
            placeholder="例：不写一次性任务脚本；不替人做岗位取舍"
          />
          <TextInput
            label="验收：怎么算成"
            value={input.acc}
            onChange={(value) => set('acc', value)}
            placeholder="例：校验脚本 rc=0；抽一行路由能独立干完"
          />
          <Heading level={2}>载体</Heading>
          <HStack gap={3} wrap="wrap">
            <CheckboxInput label="面：人要反复手填" value={input.face} onChange={(checked) => set('face', checked)} />
            <CheckboxInput label="先挖历史" value={input.mine} onChange={(checked) => set('mine', checked)} />
          </HStack>
          {warnings.length > 0 && (
            <Card>
              <VStack gap={1}>
                {warnings.map((warning) => (
                  <Text key={warning} color="accent">
                    · {warning}
                  </Text>
                ))}
              </VStack>
            </Card>
          )}
        </VStack>
        </div>
        <div className="wb-make-draft">
        <VStack gap={2}>
          <HStack gap={2} vAlign="center">
            <Button label="复制草稿" size="sm" onClick={() => void copy()} />
            <Button label="下载 .md" size="sm" variant="ghost" onClick={download} />
            <Text type="supporting">{status}</Text>
          </HStack>
          <CodeBlock language="markdown" code={draft} />
        </VStack>
        </div>
      </div>
    </VStack>
  );
}
