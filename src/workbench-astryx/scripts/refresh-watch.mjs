#!/usr/bin/env node
// refresh-watch.mjs —— 双进程刷新守护。
// 父进程（watchdog）：常驻，盯 refresh-watch.lock / refresh-watch.heartbeat，死了就 detached 拉起 worker。
// worker（-worker）：30 分钟兜底 + fs.watch 真源热监听，变更约 1.5 秒后重建，哈希不变跳过发布。
// 状态写 src/data/daemon-status.json 供工作台页面显示（A1/#139：状态无变化不重写、不进构建哈希）。
// 控制文件：refresh-watch.pause 存在即暂停；refresh-watch.log 记日志。
import {execFileSync, spawn} from 'node:child_process';
import {existsSync, appendFileSync, openSync, readFileSync, writeFileSync, unlinkSync, watch} from 'node:fs';
import {createHash} from 'node:crypto';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, '..');
const pause = join(project, 'refresh-watch.pause');
const log = join(project, 'refresh-watch.log');
const state = join(project, 'refresh-watch.state.json');
const lock = join(project, 'refresh-watch.lock');
const heartbeat = join(project, 'refresh-watch.heartbeat');
const daemonStatus = join(project, 'src', 'data', 'daemon-status.json');
const INTERVAL_MS = Number(process.env.REFRESH_INTERVAL_MS ?? 30 * 60 * 1000);
const WATCHDOG_MS = Number(process.env.WATCHDOG_MS ?? 20 * 1000);
const HEARTBEAT_MS = 10 * 1000;
const DEAD_AFTER_MS = 45 * 1000;
const WATCH_FILES = [
  'registry.json',
  'ui/pages.json',
  'manifests/install-profiles.json',
  'manifests/capability-registry.json',
  'skills/cast-route/references/members.json',
  'skills/warrior/SKILL.md',
  'skills/druid/SKILL.md',
  'skills/hunter/SKILL.md',
  'skills/paladin/SKILL.md',
  'skills/priest/SKILL.md',
  'skills/gold/SKILL.md',
  'skills/staff/SKILL.md',
  'adapters/profiles.json',
  'adapters/role-person-ids.json',
  'logs/sync-alignment.json',
];

function stamp(message) {
  const line = `${new Date().toISOString()} ${message}\n`;
  appendFileSync(log, line);
  process.stdout.write(line);
}

function readLockPid() {
  try {
    return Number(readFileSync(lock, 'utf8').trim());
  } catch {
    return 0;
  }
}

function alive(pid) {
  if (!pid) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

function lastHash() {
  try {
    return JSON.parse(readFileSync(state, 'utf8')).hash;
  } catch {
    return null;
  }
}

function writeHeartbeat() {
  try {
    writeFileSync(heartbeat, String(Date.now()));
  } catch {
    // 下一次 tick 会记失败。
  }
}

function readHeartbeat() {
  try {
    return Number(readFileSync(heartbeat, 'utf8').trim());
  } catch {
    return 0;
  }
}

function writeDaemonStatus(aliveFlag, pid, note = '') {
  // A1（#139）：守护状态是运行时状态，不进构建哈希。状态无变化时不重写文件、
  // checkAt 保持上次状态变化时刻——否则 watchdog 每 20 秒写新时间戳，下一轮
  // tick 构建产物字节必变，哈希永远对不上，无源变化也会空发版。
  // 新鲜度口径：页面显示的 checkAt = 守护状态最后一次变化时刻（启停/状态变化），
  // 不是最后一轮巡检时刻；alive/pid 只在启停时变化，所以显示值不会过期撒谎。
  let build = {};
  try {
    build = JSON.parse(readFileSync(state, 'utf8'));
  } catch {
    build = {};
  }
  const next = {
    alive: aliveFlag,
    pid: pid ?? null,
    lastHash: build.hash ?? '',
    lastBuiltAt: build.at ?? '',
    watched: WATCH_FILES,
    checkAt: new Date().toISOString(),
    note,
  };
  try {
    const prev = JSON.parse(readFileSync(daemonStatus, 'utf8'));
    const same =
      prev.alive === next.alive &&
      prev.pid === next.pid &&
      (prev.lastHash ?? '') === next.lastHash &&
      (prev.lastBuiltAt ?? '') === next.lastBuiltAt &&
      prev.note === next.note;
    if (same && prev.checkAt) return;
    // 状态确实变了：checkAt 用当前时刻（next 已是 now），下面的写盘自然更新新鲜度。
  } catch {
    // 旧文件缺失/损坏：按新状态写一份（checkAt 用当前时刻）。
  }
  try {
    writeFileSync(daemonStatus, JSON.stringify(next, null, 2) + '\n', 'utf8');
  } catch {
    // 状态文件写失败不影响守护主流程，下一次状态变化会重试。
  }
}

function worker() {
  // refresh-watch.lock 只能有一个持有者；抢锁失败就退出，避免多个 worker 同时重建发布。
  let lockFd;
  try {
    lockFd = openSync(lock, 'wx');
  } catch {
    stamp(`worker exit: lock held by another worker pid=${readLockPid() || 'unknown'}`);
    process.exit(0);
  }
  writeFileSync(lockFd, String(process.pid));
  writeHeartbeat();
  const release = () => {
    try {
      if (readLockPid() === process.pid) unlinkSync(lock);
    } catch {
      // 锁已不在，无需处理。
    }
    writeDaemonStatus(false, process.pid, 'worker exited');
  };
  process.on('exit', release);
  process.on('SIGINT', () => process.exit(0));
  process.on('SIGTERM', () => process.exit(0));

  const beat = () => writeHeartbeat();
  setInterval(beat, HEARTBEAT_MS);

  const tick = () => {
    if (existsSync(pause)) {
      stamp('paused (refresh-watch.pause)');
      beat();
      return;
    }
    try {
      execFileSync('node', ['scripts/gen-data.mjs'], {cwd: project, stdio: 'pipe'});
      execFileSync('node', ['scripts/gen-structure.mjs'], {cwd: project, stdio: 'pipe'});
      execFileSync('node', ['scripts/gen-live.mjs'], {cwd: project, stdio: 'pipe'});
      execFileSync('node', ['node_modules/vite/bin/vite.js', 'build'], {cwd: project, stdio: 'pipe'});
      const hash = createHash('sha256').update(readFileSync(join(project, 'dist', 'index.html'))).digest('hex');
      if (hash === lastHash()) {
        stamp('no change, skip');
        beat();
        return;
      }
      execFileSync('node', ['scripts/publish.mjs'], {cwd: project, stdio: 'pipe'});
      writeFileSync(state, JSON.stringify({hash, at: new Date().toISOString()}, null, 2));
      stamp(`published ${hash.slice(0, 16)}`);
      beat();
    } catch (error) {
      stamp(`failed: ${String(error.message ?? error).slice(0, 300)}`);
      beat();
    }
  };

  stamp(`worker start interval=${INTERVAL_MS}ms pid=${process.pid}`);
  writeDaemonStatus(true, process.pid);
  tick();
  setInterval(tick, INTERVAL_MS);

  let pending = null;
  const schedule = (reason) => {
    if (pending) clearTimeout(pending);
    pending = setTimeout(() => {
      pending = null;
      stamp(`source changed: ${reason}`);
      tick();
    }, 1500);
  };
  const kaiMode = resolve(project, '..', '..');
  for (const rel of WATCH_FILES) {
    const target = join(kaiMode, rel);
    if (!existsSync(target)) continue;
    try {
      watch(target, () => schedule(rel));
    } catch (error) {
      stamp(`watch failed: ${rel} ${String(error.message ?? error).slice(0, 120)}`);
    }
  }
  stamp(`watching ${WATCH_FILES.length} source files`);
}

function watchdog() {
  const lockPid = readLockPid();
  const lastBeat = readHeartbeat();
  // 锁文件存在且进程还活着就认定 worker 在干活；心跳可能因为长构建而滞后。
  if (alive(lockPid)) {
    writeDaemonStatus(true, lockPid, lastBeat > 0 && Date.now() - lastBeat > DEAD_AFTER_MS ? 'worker alive, heartbeat stale' : 'watchdog ok');
    return;
  }
  stamp(`watchdog: restarting worker (pid=${lockPid || 'none'} alive=${alive(lockPid)} beatAge=${lastBeat ? Date.now() - lastBeat : 'none'}ms)`);
  writeDaemonStatus(false, lockPid || null, 'restarting');
  const child = spawn(process.execPath, [fileURLToPath(import.meta.url), '-worker'], {
    cwd: project,
    detached: true,
    stdio: 'ignore',
  });
  child.unref();
}

if (process.argv.includes('-worker')) {
  worker();
} else {
  stamp(`watchdog start interval=${WATCHDOG_MS}ms deadAfter=${DEAD_AFTER_MS}ms pid=${process.pid}`);
  watchdog();
  setInterval(watchdog, WATCHDOG_MS);
}
