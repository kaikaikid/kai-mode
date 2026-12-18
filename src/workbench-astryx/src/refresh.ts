// 被动刷新：定期 HEAD 自身地址；版本变化只提示（回调），不强制重载——
// 正在填的表单（如造 agent）不会被后台发布冲掉。顶栏手动刷新按钮调 refreshNow 仍立即重载。
const CHECK_MS = 60_000;

async function currentVersion(): Promise<string | null> {
  try {
    const res = await fetch(window.location.href, {method: 'HEAD', cache: 'no-store'});
    return res.headers.get('etag') ?? res.headers.get('last-modified');
  } catch {
    return null;
  }
}

export function startPassiveRefresh(onUpdateAvailable?: () => void): () => void {
  let baseline: string | null = null;
  let stopped = false;
  let checking = false;
  let notified = false;

  const tick = async () => {
    if (stopped || checking) return;
    checking = true;
    try {
      const version = await currentVersion();
      if (stopped || !version) return;
      if (!baseline) {
        baseline = version;
        return;
      }
      if (version !== baseline && !notified) {
        notified = true;
        onUpdateAvailable?.();
      }
    } finally {
      checking = false;
    }
  };

  void tick();
  const timer = window.setInterval(() => void tick(), CHECK_MS);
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
