// 中控台：看板服务的健康、数据来源与接口入口（原生摘要，不套旧页面）。
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {useLiveBoard} from '../liveBoard';
import {KeyValue, MiniTable, Note, PageTitle, Section} from '../ui/blocks';

const CONSOLE = 'http://127.0.0.1:8892';
const LEGACY = 'gbmaawfxm2sxyp4azf353a6u6u';

export function ControlCenterPage({embedded = false}: {embedded?: boolean} = {}) {
  const {live, origin, error} = useLiveBoard();
  return (
    <VStack gap={6}>
      <PageTitle
        title="中控台"
        lede="看板服务的健康、数据来源和接口入口。"
        meta={`服务：${CONSOLE} · 旧入口已标待退役`}
        embedded={embedded}
      />

      {live.degraded && (
        <Note status="warning" title="有一项数据源降级">
          {live.degraded}
        </Note>
      )}

      <Section title="读数">
        <KeyValue
          rows={[
            {label: '总卡 / 在办 / 已收尾', value: `${live.total} / ${live.openTotal} / ${live.closedTotal}`},
            {label: '数据口径', value: origin === 'runtime' ? '运行时活数据（8892 /api/board）' : `构建快照兜底${error ? '（' + error + '）' : ''}`},
            {label: '看板库', value: live.source || '不可用'},
            {label: '板配置', value: live.configSource || '不可用'},
            {label: '阶段', value: live.lanes.map((lane) => `${lane.label} ${lane.count}`).join(' · ') || '无'},
          ]}
        />
      </Section>

      <Section title="阶段明细">
        <MiniTable
          head={['阶段', '数量', '键']}
          rows={live.lanes.map((lane) => [lane.label, String(lane.count), lane.key])}
        />
      </Section>

      <Section title="接口">
        <VStack gap={1}>
          <Link href={`${CONSOLE}/api/board`} target="_blank" rel="noopener">
            /api/board · 看板 JSON（常用，快）
          </Link>
          <Link href={`${CONSOLE}/api/overview`} target="_blank" rel="noopener">
            /api/overview · 总览（可能较慢）
          </Link>
          <Link href={`${CONSOLE}/api/doctor`} target="_blank" rel="noopener">
            /api/doctor · 体检（可能较慢）
          </Link>
          <Link href={`${CONSOLE}/api/refresh`} target="_blank" rel="noopener">
            /api/refresh · 重新采集
          </Link>
          <Text type="supporting">实测 overview 与 doctor 会超时，board 正常；慢接口不要挂进页面首屏。</Text>
        </VStack>
      </Section>

      <Section title="旧入口">
        <VStack gap={1}>
          <Link href={`/a/${LEGACY}/`} target="_blank" rel="noopener">
            旧中控台 artifact（待退役）
          </Link>
          <Text type="supporting">内容已并入本页与工作台其它页；确认后可删除。</Text>
        </VStack>
      </Section>
    </VStack>
  );
}
