// 记忆控制台（2026-12-18 完整迁移）：原 8891 控制台页的全部区块与写操作在工作台原生实现，
// 不再内嵌 iframe。写动作走 POST /api/action + X-Kai-Token；令牌经本机 8891 的
// /api/action-token 取（只对白名单 Origin 下发：magpie 沙箱 null / 8891 自身 / 3425，见 memory_console.py）。
// 危险动作沿用原页两段式确认（再点一次），在途请求与「再点一次强制」语义与原页一致。
import {useEffect, useRef, useState} from 'react';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {HStack} from '@astryxdesign/core/HStack';
import {Link} from '@astryxdesign/core/Link';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/VStack';
import {Faq, KeyValue, Note, PageHeader, Section} from '../ui/blocks';

const CONSOLE = 'http://127.0.0.1:8891';

interface Service {
  key: string;
  name: string;
  port: number;
  up: boolean;
  pid: number | null;
  hint: string;
}

interface Job {
  running?: boolean;
  label?: string;
  msgs?: string[];
  since?: number;
  elapsed?: number | null;
}

interface Idle {
  minutes?: number;
  auto_wake?: boolean;
  load_mmproj?: boolean;
  idle_sec?: number | null;
  requests?: number;
  waked?: number;
  inflight?: number;
  waking?: boolean;
  asleep?: boolean;
  limit_sec?: number;
  active_model?: string | null;
}

interface Status {
  ts: string;
  build?: string;
  autostart?: boolean;
  services: Service[];
  gpu: {name: string; used_mb: number; total_mb: number; util_pct: number; pct: number} | null;
  active_embed_model?: {file?: string; path?: string} | null;
  chat_model?: {file?: string; ctx?: number} | null;
  chat_cfg?: {model?: string | null; ctx?: number; mmproj?: boolean; default?: string | null};
  chat_job?: Job & {last?: string};
  chat_port?: number;
  logs?: string;
  models_dir?: string;
  idle?: Idle;
  job?: Job;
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

const SVC_ACTIONS: Record<string, [string, string]> = {
  embed: ['start-backend', 'stop-backend'],
  proxy: ['start-proxy', 'stop-proxy'],
  api: ['start-api', 'stop-api'],
  ui: ['start-ui', 'stop-ui'],
  chat: ['start-chat', 'stop-chat'],
};

const IDLE_OPTIONS: [number, string][] = [
  [0, '不自动休眠'],
  [10, '10 分钟'],
  [15, '15 分钟'],
  [30, '30 分钟'],
  [60, '1 小时'],
  [120, '2 小时'],
  [240, '4 小时'],
];

const CTX_OPTIONS = [4096, 8192, 16384, 32768, 65536];

function bankLabel(item: unknown): string {
  if (typeof item === 'string') return item;
  if (item && typeof item === 'object') {
    const record = item as Record<string, unknown>;
    const value = record.name ?? record.bank_id ?? record.id;
    if (typeof value === 'string' && value) return value;
  }
  return JSON.stringify(item).slice(0, 80);
}

function fmtIdle(sec: number | null | undefined): string {
  if (sec == null) return '—';
  const m = Math.floor(sec / 60);
  return m < 1 ? `${Math.round(sec)} 秒` : `${m} 分钟`;
}

function Dot({up}: {up: boolean}) {
  return <span className={`wb-dot ${up ? 'wb-dot--up' : 'wb-dot--down'}`} aria-hidden="true" />;
}

// 两段式确认按钮：第一次点击只改文案并武装，4 秒内再点一次才真正执行（与原页一致）。
function ConfirmButton({
  label,
  confirmLabel = '再点一次确认停止',
  variant = 'secondary',
  isDisabled,
  onConfirmed,
}: {
  label: string;
  confirmLabel?: string;
  variant?: 'primary' | 'secondary' | 'destructive' | 'ghost';
  isDisabled?: boolean;
  onConfirmed: () => void;
}) {
  const [armed, setArmed] = useState(false);
  useEffect(() => {
    if (!armed) return;
    const timer = window.setTimeout(() => setArmed(false), 4000);
    return () => window.clearTimeout(timer);
  }, [armed]);
  return (
    <Button
      size="sm"
      variant={variant}
      label={armed ? confirmLabel : label}
      isDisabled={isDisabled}
      onClick={() => {
        if (!armed) {
          setArmed(true);
          return;
        }
        setArmed(false);
        onConfirmed();
      }}
    />
  );
}

// 设置行：左列标题+说明、右列固定宽控件，两列对齐；窄宽时控件落到标题下方（CSS .wb-setting-row）。
function SettingRow({
  title,
  description,
  htmlFor,
  children,
}: {
  title: string;
  description: string;
  htmlFor?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="wb-setting-row">
      <div className="wb-setting-text">
        {htmlFor ? (
          <label htmlFor={htmlFor} className="wb-setting-label">
            {title}
          </label>
        ) : (
          <Text weight="semibold">{title}</Text>
        )}
        <Text color="secondary">{description}</Text>
      </div>
      <div className="wb-setting-control">{children}</div>
    </div>
  );
}

// 当前模型头行：左侧模型名与策略说明，右侧靠边显示空闲计数/加载状态。
function CurrentRow({
  title,
  description,
  side,
}: {
  title: string;
  description: string;
  side: string;
}) {
  return (
    <div className="wb-current-row">
      <div className="wb-setting-text">
        <Text weight="semibold">{title}</Text>
        <Text color="secondary">{description}</Text>
      </div>
      {side && (
        <Text type="supporting">
          <span className="wb-current-side">{side}</span>
        </Text>
      )}
    </div>
  );
}

export function MemoryConsolePage() {
  const [state, setState] = useState<State>({kind: 'loading'});
  const [nonce, setNonce] = useState(0);
  const [banksNonce, setBanksNonce] = useState(0);
  const [banks, setBanks] = useState<BanksState>({kind: 'loading'});
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<{kind: 'ok' | 'error'; text: string} | null>(null);
  const [blockedKey, setBlockedKey] = useState<string | null>(null);
  const [selEmbed, setSelEmbed] = useState('');
  const [selChat, setSelChat] = useState('');
  const [selIdle, setSelIdle] = useState('30');
  const [selCtx, setSelCtx] = useState('16384');
  const tokenRef = useRef<string | null>(null);

  // 原页 3 秒一刷状态；记忆库清单 15 秒一刷（代理 8888 的接口较慢）。
  useEffect(() => {
    const timer = window.setInterval(() => setNonce((n) => n + 1), 3000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    const timer = window.setInterval(() => setBanksNonce((n) => n + 1), 15000);
    return () => window.clearInterval(timer);
  }, []);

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
  }, [banksNonce]);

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

  // 选择框跟随服务端已保存的设置（原页在每次刷新时同步上下文与已选对话模型）。
  useEffect(() => {
    if (state.kind !== 'ok') return;
    const {data, models} = state;
    const idle = data.idle;
    if (idle?.minutes !== undefined) setSelIdle(String(idle.minutes));
    const cc = data.chat_cfg;
    if (cc?.ctx) setSelCtx(String(cc.ctx));
    if (cc?.model && !data.chat_job?.running) setSelChat(cc.model);
    else if (!cc?.model && cc?.default && !data.chat_job?.running) {
      setSelChat((current) => current || (cc.default as string));
    }
    setSelEmbed((current) => {
      if (current) return current;
      const activeFile = data.active_embed_model?.file;
      if (idle?.active_model) return idle.active_model;
      if (activeFile) return activeFile;
      return models.find((m) => m.kind === 'embed')?.file ?? '';
    });
  }, [state]);

  async function ensureToken(): Promise<string> {
    if (tokenRef.current) return tokenRef.current;
    const res = await fetch(`${CONSOLE}/api/action-token`, {cache: 'no-store'});
    if (!res.ok) throw new Error(`取写动作令牌失败（HTTP ${res.status}）`);
    const data = (await res.json()) as {token?: string};
    if (!data.token) throw new Error('取写动作令牌失败（响应里没有令牌）');
    tokenRef.current = data.token;
    return data.token;
  }

  // 与原页 act() 同语义：busy 锁、令牌头、被「再点一次」拦下后下一次同动作带 force。
  async function act(
    action: string,
    extra: {model?: string; options?: Record<string, unknown>} = {},
    forceable = false,
  ) {
    if (busy) return;
    let force = false;
    if (forceable && blockedKey === action) {
      force = true;
      setBlockedKey(null);
    } else if (forceable) {
      setBlockedKey(null);
    }
    setBusy(true);
    setNotice(null);
    try {
      const body: Record<string, unknown> = {action, ...extra};
      if (force) body.options = {...(extra.options ?? {}), force: true};
      const post = async (token: string) =>
        fetch(`${CONSOLE}/api/action`, {
          method: 'POST',
          headers: {'Content-Type': 'application/json', 'X-Kai-Token': token},
          body: JSON.stringify(body),
        });
      let res = await post(await ensureToken());
      if (res.status === 401) {
        // 缓存的令牌已失效（控制台重启轮换了令牌文件）：清掉重取一次，不让用户卡在反复 401 上。
        tokenRef.current = null;
        res = await post(await ensureToken());
      }
      const data = (await res.json().catch(() => ({}))) as {ok?: boolean; messages?: string[]};
      const msg = (data.messages ?? []).join(' / ') || `HTTP ${res.status}`;
      if (!data.ok && forceable && msg.includes('再点一次')) setBlockedKey(action);
      setNotice({kind: data.ok ? 'ok' : 'error', text: `${data.ok ? '✓ ' : '! '}${msg}`});
    } catch (error) {
      const text = error instanceof Error ? error.message : String(error);
      setNotice({kind: 'error', text: `请求失败：${text}`});
      if (text.includes('令牌')) tokenRef.current = null;
    } finally {
      setBusy(false);
      window.setTimeout(() => setNonce((n) => n + 1), 600);
    }
  }

  const ok = state.kind === 'ok';
  const data = ok ? state.data : null;
  const models = ok ? state.models : [];
  const controlsDisabled = busy || !ok;
  const idle = data?.idle;
  const chatCfg = data?.chat_cfg;
  const chatNow = data?.chat_model;
  const chatJob = data?.chat_job;
  const job = data?.job;

  const embedModels = models.filter((m) => m.kind === 'embed');
  const chatModels = models.filter((m) => m.kind === 'chat');
  const projectorModels = models.filter((m) => m.kind === 'projector');

  const activeEmbedFile = data?.active_embed_model?.file ?? '';
  const pickedEmbed = activeEmbedFile || idle?.active_model || '';
  const embedDisplay = pickedEmbed
    ? pickedEmbed + (activeEmbedFile ? '' : '（已休眠，待唤醒）')
    : '（未加载）';
  let idleLine = '—';
  if (idle) {
    idleLine = idle.minutes ? `策略：${idle.minutes} 分钟无请求后休眠` : '策略：不自动休眠';
    if (idle.asleep) idleLine += '　· 模型已休眠，下个请求自动唤醒';
    if (idle.waking) idleLine += '　· 正在唤醒…';
    idleLine += idle.auto_wake ? '　· 自动唤醒开' : '　· 自动唤醒关';
    if (idle.inflight) idleLine += `　· 进行中 ${idle.inflight} 个请求`;
  }
  const idleCount = idle
    ? `${idle.idle_sec == null ? '代理未上报' : `已空闲 ${fmtIdle(idle.idle_sec)}`}${idle.requests != null ? `　共 ${idle.requests} 次请求` : ''}`
    : '—';
  const idlePct =
    idle?.limit_sec && idle.idle_sec != null
      ? Math.min(100, Math.round((idle.idle_sec / idle.limit_sec) * 100))
      : 0;

  const chatPort = data?.chat_port ?? 8080;
  const chatDisplay = chatNow?.file
    ? chatNow.file
    : `${chatCfg?.model || chatCfg?.default || '（未启动）'}${chatCfg?.model || chatCfg?.default ? '（待启动）' : ''}`;
  let chatLine = chatNow?.file
    ? `运行中 · 上下文 ${chatNow.ctx ?? '?'} · 端口 ${chatPort}`
    : `未运行 · 启动用 ${chatPort} 端口；选定的对话模型 ${chatCfg?.model || chatCfg?.default || '无'}`;
  if (chatJob?.running) chatLine = `启动中（已 ${Math.round(chatJob.elapsed ?? 0)} 秒）… 大模型加载可能 20~120 秒`;
  else if (chatJob?.last) chatLine += `　· 上次：${chatJob.last}`;

  const jobElapsed = job?.running
    ? Math.max(0, Math.round(Date.now() / 1000 - (job.since ?? 0)))
    : (job?.elapsed ?? 0);

  return (
    <VStack gap={6}>
      <PageHeader
        title="记忆控制台"
        lede="记忆栈与模型的实时状态。启停、换模型、休眠策略都在本页做，不再跳原页。"
        meta={`数据：127.0.0.1:8891 /api/status · build ${data?.build ?? '?'}`}
      />

      {state.kind === 'loading' && <Text color="secondary">正在连接控制台…</Text>}

      {state.kind === 'error' && (
        <Note status="warning" title="读不到控制台状态">
          {`浏览器跨源限制（或控制台没在跑）拦住了这个页面，原因：${state.reason}。先确认 8891 在跑，再点重新读取。`}
        </Note>
      )}

      {notice && (
        <Note status={notice.kind === 'ok' ? 'success' : 'warning'} title="操作结果">
          {notice.text}
        </Note>
      )}

      {ok && job && job.msgs && job.msgs.length > 0 && (
        <Note status="info" title={`${job.running ? '进行中' : '已完成'}：${job.label ?? ''}（${job.running ? `已用 ${jobElapsed} 秒` : `用时 ${jobElapsed} 秒`}）`}>
          <VStack gap={1}>
            <div className="wb-progress" aria-hidden="true">
              <div className={`wb-progress-fill${job.running ? ' wb-progress-fill--run' : ' wb-progress-fill--ok'}`} />
            </div>
            {job.msgs.map((msg, index) => (
              <Text key={index} type="supporting">
                {`· ${msg}`}
              </Text>
            ))}
          </VStack>
        </Note>
      )}

      {ok && data && (
        <>
          <Section title="一键操作" description={`读于 ${data.ts}`}>
            <HStack gap={2} vAlign="center" wrap="wrap">
              <Button size="sm" variant="primary" label="全栈启动" isDisabled={controlsDisabled} onClick={() => void act('start-stack')} />
              <ConfirmButton label="全栈停止" isDisabled={controlsDisabled} onConfirmed={() => void act('stop-stack')} />
              <Button size="sm" label="全栈重启" isDisabled={controlsDisabled} onClick={() => void act('restart-stack')} />
              <Button size="sm" label="立即唤醒嵌入模型" isDisabled={controlsDisabled} onClick={() => void act('wake-embed')} />
            </HStack>
            <HStack gap={2} vAlign="center" wrap="wrap">
              <Button size="sm" label="打开日志目录" isDisabled={controlsDisabled} onClick={() => void act('open-logs')} />
              <Button size="sm" label="打开模型目录" isDisabled={controlsDisabled} onClick={() => void act('open-models')} />
              {data.autostart ? (
                <Button size="sm" label="开机自启：已开启" isDisabled={controlsDisabled} onClick={() => void act('autostart', {options: {on: false}})} />
              ) : (
                <ConfirmButton
                  label="开机自启：未开启"
                  confirmLabel="再点一次确认开启（登录后静默拉起全栈）"
                  isDisabled={controlsDisabled}
                  onConfirmed={() => void act('autostart', {options: {on: true}})}
                />
              )}
            </HStack>
            <Text type="supporting">
              开机自启会在「启动」文件夹写入 kai-mode-memory.vbs，登录后静默拉起全栈（不弹黑框）。不需要时再点一次即可移除。
            </Text>
          </Section>

          <Section title="服务开关" description="8891 不在此处关闭：本页面就挂在它上面。「停全栈」只停记忆栈四件套（8899/8890/8888/8889），不动 8891 和对话后端 8080（对话后端在下方单独开关）。">
            <Card>
              <div>
                {data.services.map((service) => {
                  const actions = SVC_ACTIONS[service.key];
                  return (
                    <div className="wb-svc-row" key={service.key}>
                      <div className="wb-svc-main">
                        <Dot up={service.up} />
                        <div className="wb-setting-text">
                          <Text weight="semibold">
                            {service.name}
                            <span className="wb-svc-port">{` :${service.port}`}</span>
                          </Text>
                          <Text type="supporting">
                            {service.up ? `运行中 · pid ${service.pid ?? '?'}` : '未运行'}
                            {` · ${service.hint}`}
                          </Text>
                        </div>
                      </div>
                      {actions ? (
                        <div className="wb-svc-acts">
                          <Button size="sm" label="启动" isDisabled={controlsDisabled || service.up} onClick={() => void act(actions[0])} />
                          <Button size="sm" variant="destructive" label="停止" isDisabled={controlsDisabled || !service.up} onClick={() => void act(actions[1])} />
                        </div>
                      ) : (
                        <Text type="supporting">本页面</Text>
                      )}
                    </div>
                  );
                })}
              </div>
            </Card>
          </Section>

          <Section title="模型开关与休眠">
            <VStack gap={3}>
              <CurrentRow
                title={`当前嵌入模型：${embedDisplay}`}
                description={idleLine}
                side={idleCount}
              />
              <div className="wb-progress" aria-hidden="true">
                <div
                  className={`wb-progress-fill${idlePct > 70 ? '' : ' wb-progress-fill--ok'}`}
                  style={{width: `${idlePct}%`}}
                />
              </div>
              <SettingRow title="选择嵌入模型" description="切换会自动重启 8899 与 8890；选择会被记住，休眠后唤醒也用它" htmlFor="wb-sel-embed">
                <select
                  id="wb-sel-embed"
                  className="wb-select"
                  aria-label="选择嵌入模型"
                  value={selEmbed}
                  disabled={controlsDisabled}
                  onChange={(event) => setSelEmbed(event.target.value)}
                >
                  {embedModels.length === 0 && <option value="">（无可用嵌入模型）</option>}
                  {embedModels.map((model) => (
                    <option key={model.path} value={model.file}>
                      {`${model.file}  (${model.size_gb} GB)`}
                    </option>
                  ))}
                </select>
              </SettingRow>
              <HStack gap={2} wrap="wrap">
                <Button size="sm" variant="primary" label="加载 / 切换该模型" isDisabled={controlsDisabled || !selEmbed} onClick={() => void act('set-model', {model: selEmbed}, true)} />
                <Button size="sm" label="重启嵌入栈" isDisabled={controlsDisabled || !selEmbed} onClick={() => void act('restart-embed', {model: selEmbed}, true)} />
                <ConfirmButton label="停止嵌入栈" isDisabled={controlsDisabled} onConfirmed={() => void act('stop-embed')} />
              </HStack>
              <SettingRow title="多久没请求就休眠" description="无向量请求超过该时长，看门狗卸载 8899 的模型（约省 1 GB 显存），代理 8890 保持在线" htmlFor="wb-sel-idle">
                <select
                  id="wb-sel-idle"
                  className="wb-select"
                  aria-label="多久没请求就休眠"
                  value={selIdle}
                  disabled={controlsDisabled}
                  onChange={(event) => {
                    setSelIdle(event.target.value);
                    void act('settings', {options: {idle_minutes: parseInt(event.target.value, 10)}});
                  }}
                >
                  {IDLE_OPTIONS.map(([value, label]) => (
                    <option key={value} value={String(value)}>
                      {label}
                    </option>
                  ))}
                </select>
              </SettingRow>
              <SettingRow title="休眠后自动唤醒" description="下一个请求到达时由代理拉起后端，首次请求慢 2–5 秒">
                <Button
                  size="sm"
                  label={idle?.auto_wake ? '开' : '关'}
                  isDisabled={controlsDisabled}
                  onClick={() => void act('settings', {options: {auto_wake: !idle?.auto_wake}})}
                />
              </SettingRow>
              <SettingRow title="多模态投影 (mmproj)" description="给嵌入模型挂视觉投影器；纯文本检索用不到它，只是多占显存">
                <Button
                  size="sm"
                  label={idle?.load_mmproj ? '开' : '关'}
                  isDisabled={controlsDisabled}
                  onClick={() => void act('settings', {options: {load_mmproj: !idle?.load_mmproj}})}
                />
              </SettingRow>
            </VStack>
          </Section>

          <Section title={`llama.cpp 对话后端 :${chatPort}`}>
            <VStack gap={3}>
              <CurrentRow
                title={`当前对话模型：${chatDisplay}`}
                description={chatLine}
                side={chatJob?.running ? '加载中' : ''}
              />
              <SettingRow title="选择对话模型" description="只列 chat 类 GGUF；切换会重启 8080，记忆栈 8899 不受影响" htmlFor="wb-sel-chat">
                <select
                  id="wb-sel-chat"
                  className="wb-select"
                  aria-label="选择对话模型"
                  value={selChat}
                  disabled={controlsDisabled}
                  onChange={(event) => {
                    setSelChat(event.target.value);
                    void act('set-chat-model', {model: event.target.value});
                  }}
                >
                  {chatModels.length === 0 && <option value="">（无可用对话模型）</option>}
                  {chatModels.map((model) => (
                    <option key={model.path} value={model.file}>
                      {`${model.file}  (${model.size_gb} GB)`}
                    </option>
                  ))}
                  {projectorModels.map((model) => (
                    <option key={model.path} value="" disabled>
                      {`${model.file} (投影器，不可作主模型)`}
                    </option>
                  ))}
                </select>
              </SettingRow>
              <SettingRow title="上下文窗口" description="对话后端 -c，改后需重启 8080 生效" htmlFor="wb-sel-ctx">
                <select
                  id="wb-sel-ctx"
                  className="wb-select"
                  aria-label="上下文窗口"
                  value={selCtx}
                  disabled={controlsDisabled}
                  onChange={(event) => {
                    setSelCtx(event.target.value);
                    void act('chat-settings', {options: {chat_ctx: parseInt(event.target.value, 10)}});
                  }}
                >
                  {CTX_OPTIONS.map((ctx) => (
                    <option key={ctx} value={String(ctx)}>
                      {String(ctx)}
                    </option>
                  ))}
                </select>
              </SettingRow>
              <HStack gap={2} wrap="wrap">
                <Button size="sm" variant="primary" label="启动对话后端" isDisabled={controlsDisabled} onClick={() => void act('start-chat', {model: selChat || undefined})} />
                <Button size="sm" label="重启对话后端" isDisabled={controlsDisabled} onClick={() => void act('restart-chat', {model: selChat || undefined})} />
                <ConfirmButton label="停止对话后端" isDisabled={controlsDisabled} onConfirmed={() => void act('stop-chat')} />
              </HStack>
              <SettingRow title="对话多模态投影" description="给对话模型挂 mmproj（视觉输入）；只有配套的 mmproj 文件存在时才生效">
                <Button
                  size="sm"
                  label={chatCfg?.mmproj ? '开' : '关'}
                  isDisabled={controlsDisabled}
                  onClick={() => void act('chat-settings', {options: {chat_mmproj: !chatCfg?.mmproj}})}
                />
              </SettingRow>
            </VStack>
          </Section>

          <Faq question="为什么有两个嵌入模型？">
            <Text color="secondary">
              它们不是两个模型，是一套。embeddinggemma-2-Q8_0.gguf（0.29 GB）是嵌入主模型，把文本编码成 768 维向量，代理再按 MRL 截断到 512 维并做 L2 归一化，所以库里所有向量都是 512 维。
            </Text>
            <Text color="secondary">
              mmproj-embeddinggemma-2-Q8_0.gguf（0.52 GB）是同一个模型的多模态投影器，projector 不是 embedding 模型：它只负责把图片映射进同一个向量空间，不能单独承担嵌入任务。
            </Text>
            <Text color="secondary">
              实测结论：单用它当主模型，llama-server 直接报 CLIP cannot be used as main model, use it with --mmproj instead；用 -m embeddinggemma-2-Q8_0.gguf --mmproj mmproj-embeddinggemma-2-Q8_0.gguf 可以正常加载，嵌入仍是 768 维（代理照旧截到 512）。
            </Text>
            <Text color="secondary">
              所以：主模型不能删；mmproj 删了也不影响纯文本检索，只是失去图片进同一向量空间的能力。库里已存的 512 维向量两者都不受影响。
            </Text>
          </Faq>

          <Section title="模型与显卡" description="本机 llama.cpp 模型目录里的文件与显卡占用。">
            <VStack gap={3}>
              <KeyValue
                rows={[
                  {label: '显卡', value: data.gpu ? `${data.gpu.name} · ${data.gpu.used_mb} / ${data.gpu.total_mb} MB（${data.gpu.pct}%）· 负载 ${data.gpu.util_pct}%` : '未读到 nvidia-smi'},
                  {label: '嵌入出口', value: `${data.health?.proxy?.dim ?? data.proxy_dim ?? '?'} 维 · ${data.health?.proxy?.status ?? '?'}`},
                  {label: '记忆 API', value: `${data.health?.api?.status ?? '?'} · 数据库 ${data.health?.api?.database ?? '?'}`},
                  {label: '任务', value: data.job?.running ? data.job.label : '空闲'},
                  {label: '日志目录', value: data.logs ?? '—'},
                  {label: '模型目录', value: data.models_dir ?? '—'},
                ]}
              />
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
                    {models.map((model) => {
                      // 状态按“实际在跑什么”报：选定但没启动的对话模型只能算待启动，不能标在用。
                      let status = '可用';
                      if (model.kind === 'projector') status = '投影器';
                      else if (model.kind === 'embed' && model.file === data.active_embed_model?.file) status = '在用';
                      else if (model.kind === 'embed' && model.file === idle?.active_model) status = '待唤醒时加载';
                      else if (model.kind === 'chat' && model.file === chatNow?.file) status = '在用';
                      else if (
                        model.kind === 'chat' &&
                        model.file === (chatCfg?.model || chatCfg?.default)
                      )
                        status = '待启动';
                      return (
                        <tr key={model.path}>
                          <td>{model.file}</td>
                          <td>{model.kind}</td>
                          <td>{model.size_gb} GB</td>
                          <td>{status}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </VStack>
          </Section>
        </>
      )}

      <Section title="记忆条目" description="本机记忆服务实际开着的库；四层口径见结构页「记忆四层」。">
        {banks.kind === 'loading' && <Text color="secondary">正在读取记忆库…</Text>}
        {banks.kind === 'error' && (
          <Note status="warning" title="读不到记忆库清单">
            {`记忆服务 ${CONSOLE}/api/banks 取不到（${banks.reason}）。服务状态见上方「服务开关」段。`}
          </Note>
        )}
        {banks.kind === 'ok' && (
          <>
            <Text color="secondary">
              {`bank ${banks.count ?? banks.names.length} 个（8888 /v1/default/banks 代理）`}
              {banks.count !== null && banks.count !== banks.names.length ? `（清单返回 ${banks.names.length} 条）` : ''}。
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

      <HStack gap={3} vAlign="center" wrap="wrap">
        <Link
          href="#"
          onClick={(event) => {
            event.preventDefault();
            setState({kind: 'loading'});
            setNonce((n) => n + 1);
            setBanksNonce((n) => n + 1);
          }}
        >
          重新读取
        </Link>
        <Link href={CONSOLE} target="_blank" rel="noopener">
          原控制台页（新标签）
        </Link>
        <Text type="supporting">
          {`kai-mode 控制台（记忆栈 + llama.cpp） · build ${data?.build ?? '?'} · 改完 memory_console.py 重启控制台后本页会自动刷新`}
        </Text>
      </HStack>
    </VStack>
  );
}
