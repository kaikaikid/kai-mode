// 被动刷新：定期 HEAD 自身地址，版本变化就重载；顶栏手动刷新按钮调 refreshNow。
const CHECK_MS = 60_000;

async function currentVersion(): Promise<string | null> {
  try {
    const res = await fetch(window.location.href, {method: 'HEAD', cache: 'no-store'});
    return res.headers.get('etag') ?? res.headers.get('last-modified');
  } catch {
    return null;
  }
}

export function startPassiveRefresh(): () => void {
  let baseline: string | null = null;
  let stopped = false;

  const tick = async () => {
    if (stopped) return;
    const version = await currentVersion();
    if (version && baseline && version !== baseline) {
      window.location.reload();
      return;
    }
    if (version && !baseline) baseline = version;
  };

  void tick();
  const timer = window.setInterval(tick, CHECK_MS);
  return () => {
    stopped = true;
    window.clearInterval(timer);
  };
}

export async function refreshNow(): Promise<'latest' | 'reloaded' | 'unknown'> {
  const version = await currentVersion();
  if (!version) return 'unknown';
  window.location.reload();
  return 'reloaded';
}
