// 记忆控制台：读本机 8891 的状态/模型/记忆库做原生只读摘要；写操作保留完整控制台内嵌区。
// 为什么写操作不原生化（C2 明确保留）：启停/换模型的 /api/action 要 X-Kai-Token，
// 令牌只注入原页同源响应，是控制台有意的安全边界；工作台不绕过、不提取令牌。
// 浏览器跨源策略：页面在 magpie 沙箱里（origin=null）时控制台放行；普通标签页会被拦，此时给兜底入口。
import {useEffect, useState} from 'react';
import {Card} from '@astryxdesign/core/Card';
import {Button} from '@astryxdesign/core/Button';
import {HStack} from '@astryxdesign/core/HStack';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {KeyValue, Note, PageHeader, Section} from '../ui/blocks';

const CONSOLE = 'http://127.0.0.1:8891';

interface Service {
  key: string;
  name: string;
  port: number;
  up: boolean;
  pid: number | null;
  hint: string;
}

interface Status {
  ts: string;
  autostart?: boolean;
  services: Service[];
  gpu: {name: string; used_mb: number; total_mb: number; util_pct: number; pct: number};
  active_embed_model?: {file?: string};
  chat_model?: string | null;
  chat_cfg?: {model?: string; ctx?: number};
  idle?: {requests?: number; inflight?: number; asleep?: boolean};
  job?: {running?: boolean; label?: string};
  health?: {
    proxy?: {status?: string; dim?: number; model?: string};
    embed?: {model?: string; ctx?: number};
    api?: {status?: string; database?: string};
  };
  proxy_dim?: number;
}

interface ModelRow {
  file: string;
  path: string;
  size_gb: number;
  kind: string;
  mmproj: string | null;
}

type State =
  | {kind: 'loading'}
  | {kind: 'ok'; data: Status; models: ModelRow[]}
  | {kind: 'error'; reason: string};

type BanksState =
  | {kind: 'loading'}
  | {kind: 'ok'; count: number | null; names: string[]}
  | {kind: 'error'; reason: string};

function bankLabel(item: unknown): string {
  if (typeof item === 'string') return item;
  if (item && typeof item === 'object') {
    const record = item as Record<string, unknown>;
    const value = record.name ?? record.bank_id ?? record.id;
    if (typeof value === 'string' && value) return value;
  }
  return JSON.stringify(item).slice(0, 80);
}

function Dot({up}: {up: boolean}) {
  return <span className={`wb-dot ${up ? 'wb-dot--up' : 'wb-dot--down'}`} aria-hidden="true" />;
}

export function MemoryConsolePage() {
  const [state, setState] = useState<State>({kind: 'loading'});
  const [nonce, setNonce] = useState(0);
  const [showConsole, setShowConsole] = useState(false);

  // 每 15 秒重读一次，页面打开期间数据保持新鲜。
  useEffect(() => {
    const timer = window.setInterval(() => setNonce((n) => n + 1), 15000);
    return () => window.clearInterval(timer);
  }, []);

  const [banks, setBanks] = useState<BanksState>({kind: 'loading'});
  useEffect(() => {
    let alive = true;
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 4000);
    fetch(`${CONSOLE}/api/banks`, {cache: 'no-store', signal: controller.signal})
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<{count?: number | null; banks?: unknown[]}>;
      })
      .then((data) => {
        if (alive) setBanks({kind: 'ok', count: data.count ?? null, names: (data.banks ?? []).map(bankLabel)});
      })
      .catch((error: unknown) => {
        if (alive) setBanks({kind: 'error', reason: error instanceof Error ? error.message : String(error)});
      })
      .finally(() => window.clearTimeout(timer));
    return () => {
      alive = false;
      controller.abort();
    };
  }, [nonce]);

  useEffect(() => {
    let alive = true;
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 4000);
    Promise.all([
      fetch(`${CONSOLE}/api/status`, {cache: 'no-store', signal: controller.signal}).then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<Status>;
      }),
      fetch(`${CONSOLE}/api/models`, {cache: 'no-store', signal: controller.signal})
        .then((res) => (res.ok ? (res.json() as Promise<{models: ModelRow[]}>) : {models: []}))
        .then((data) => data.models ?? [])
        .catch(() => [] as ModelRow[]),
    ])
      .then(([data, models]) => {
        if (alive) setState({kind: 'ok', data, models});
      })
      .catch((error: unknown) => {
        if (alive) {
          setState({
            kind: 'error',
            reason: error instanceof Error ? error.message : String(error),
          });
        }
      })
      .finally(() => window.clearTimeout(timer));
    return () => {
      alive = false;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [nonce]);

  return (
    <VStack gap={6}>
      <PageHeader
        title="记忆控制台"
        lede="记忆栈与模型的实时状态。启停、换模型这类操作在完整控制台里做。"
        meta="数据：127.0.0.1:8891 /api/status · 只读"
      />

      {state.kind === 'loading' && <Text color="secondary">正在连接控制台…</Text>}

      {state.kind === 'error' && (
        <Note status="warning" title="读不到控制台状态">
          浏览器跨源限制（或控制台没在跑）拦住了这个页面，原因：{state.reason}。打开完整控制台即可看全部数据并操作。
        </Note>
      )}

      {state.kind === 'ok' && (
        <>
          <Section title="服务" description={`读于 ${state.data.ts}`}>
            <div className="wb-tile-grid">
              {state.data.services.map((service) => (
                <Card key={service.key}>
                  <VStack gap={1}>
                    <HStack gap={2} vAlign="center">
                      <Dot up={service.up} />
                      <Text weight="semibold">{service.name}</Text>
                    </HStack>
                    <Text color="secondary">
                      {service.port} · {service.up ? '在跑' : '没在跑'}
                    </Text>
                    <Text type="supporting">{service.hint}</Text>
                  </VStack>
                </Card>
              ))}
            </div>
          </Section>

          <Section title="模型与显卡">
            <KeyValue
              rows={[
                {label: '嵌入模型', value: state.data.active_embed_model?.file ?? '未加载'},
                {label: '对话模型', value: state.data.chat_model ?? state.data.chat_cfg?.model ?? '未加载'},
                {
                  label: '显卡',
                  value: `${state.data.gpu.name} · ${state.data.gpu.used_mb} / ${state.data.gpu.total_mb} MB（${state.data.gpu.pct}%）`,
                },
                {label: '嵌入出口', value: `${state.data.health?.proxy?.dim ?? state.data.proxy_dim ?? '?'} 维 · ${state.data.health?.proxy?.status ?? '?'}`},
                {label: '记忆 API', value: `${state.data.health?.api?.status ?? '?'} · 数据库 ${state.data.health?.api?.database ?? '?'}`},
                {label: '任务', value: state.data.job?.running ? state.data.job.label : '空闲'},
                {label: '空闲休眠', value: state.data.idle ? `${state.data.idle.asleep ? '已休眠' : '活跃'} · 累计请求 ${state.data.idle.requests ?? '?'} · 在途 ${state.data.idle.inflight ?? '?'}` : '?'},
                {label: '自启动', value: state.data.autostart === undefined ? '?' : state.data.autostart ? '开' : '关（需在完整控制台开启）'},
              ]}
            />
          </Section>

          <Section title="模型清单" description="本机 llama.cpp 模型目录里的文件。">
            <div className="wb-table-wrap">
              <table className="wb-table">
                <thead>
                  <tr>
                    <th>文件</th>
                    <th>类型</th>
                    <th>大小</th>
                    <th>状态</th>
                  </tr>
                </thead>
                <tbody>
                  {state.models.map((model) => (
                    <tr key={model.path}>
                      <td>{model.file}</td>
                      <td>{model.kind}</td>
                      <td>{model.size_gb} GB</td>
                      <td>
                        {model.file === state.data.active_embed_model?.file ||
                        model.file === (state.data.chat_model ?? state.data.chat_cfg?.model)
                          ? '在用'
                          : '可用'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Section>
        </>
      )}

      <Section title="记忆库（只读）" description="本机记忆服务实际开着的库；四层口径见结构页「记忆四层」。">
        {banks.kind === 'loading' && <Text color="secondary">正在读取记忆库…</Text>}
        {banks.kind === 'error' && (
          <Note status="warning" title="读不到记忆库清单">
            {`记忆服务 ${CONSOLE}/api/banks 取不到（${banks.reason}）。服务状态见上方「服务」段。`}
          </Note>
        )}
        {banks.kind === 'ok' && (
          <>
            <Text color="secondary">
              共 {banks.count ?? banks.names.length} 个库{banks.count !== null && banks.count !== banks.names.length ? `（清单返回 ${banks.names.length} 条）` : ''}。
            </Text>
            <div className="wb-tile-grid">
              {banks.names.map((name) => (
                <Card key={name}>
                  <Text weight="semibold">{name}</Text>
                </Card>
              ))}
            </div>
            {banks.names.length === 0 && <Text color="secondary">清单为空（服务刚启动或库还没建）。</Text>}
          </>
        )}
      </Section>

      <Section
        title="完整控制台（可操作 · 过渡保留）"
        description="启停服务、换模型等写操作需要控制台令牌，只在原页下发；工作台不绕过该边界，原生按钮待令牌机制另行评估。本区内嵌原页完成操作。"
      >
        <HStack gap={3} vAlign="center" wrap="wrap">
          <Button
            size="sm"
            label={showConsole ? '收起控制台' : '展开控制台'}
            onClick={() => setShowConsole((open) => !open)}
          />
          <Link href={CONSOLE} target="_blank" rel="noopener">
            新标签打开
          </Link>
          <Link href="#" onClick={(event) => {event.preventDefault(); setState({kind: 'loading'}); setNonce((n) => n + 1);}}>
            重新读取
          </Link>
        </HStack>
        {showConsole && (
          <iframe className="wb-live-frame" title="记忆控制台完整版" src={CONSOLE} />
        )}
      </Section>
    </VStack>
  );
}
