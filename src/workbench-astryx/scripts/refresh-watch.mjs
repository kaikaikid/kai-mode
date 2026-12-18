#!/usr/bin/env node
// refresh-watch.mjs —— 双进程刷新守护。
// 父进程（watchdog）：常驻，盯 refresh-watch.lock / refresh-watch.heartbeat，死了就 detached 拉起 worker。
// worker（-worker）：30 分钟兜底 + fs.watch 真源热监听，变更约 1.5 秒后重建，哈希不变跳过发布。
// 状态写 src/data/daemon-status.json 供工作台页面显示。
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
  try {
    const build = JSON.parse(readFileSync(state, 'utf8'));
    writeFileSync(
      daemonStatus,
      JSON.stringify(
        {
          alive: aliveFlag,
          pid: pid ?? null,
          lastHash: build.hash ?? '',
          lastBuiltAt: build.at ?? '',
          watched: WATCH_FILES,
          checkAt: new Date().toISOString(),
          note,
        },
        null,
        2,
      ) + '\n',
      'utf8',
    );
  } catch {
    writeFileSync(daemonStatus, JSON.stringify({alive: aliveFlag, pid: pid ?? null, watched: WATCH_FILES, checkAt: new Date().toISOString(), note}, null, 2) + '\n', 'utf8');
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
