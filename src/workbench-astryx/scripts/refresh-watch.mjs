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
  'apps/skills/cast-route/references/members.json',
  'skills/gold/playbooks/feature.md',
  'skills/gold/playbooks/design.md',
  'skills/gold/playbooks/ops.md',
  'skills/gold/playbooks/audit.md',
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
  // A3（#141）：锁文件在但 PID 已死 = 上任 worker 异常退出留下的死锁，摘掉重抢；
  // PID 还活着才是真占用，后启动者干净退出，watchdog 不会被双 worker 来回拉起。
  let lockFd = null;
  for (let attempt = 0; attempt < 2 && lockFd === null; attempt++) {
    try {
      lockFd = openSync(lock, 'wx');
    } catch {
      const holder = readLockPid();
      if (attempt === 0 && holder && !alive(holder)) {
        stamp(`worker: stealing stale lock from dead pid=${holder}`);
        try { unlinkSync(lock); } catch { /* 摘锁失败就走下面的退出分支。 */ }
        continue;
      }
      stamp(`worker exit: lock held by another worker pid=${holder || 'unknown'}`);
      process.exit(0);
    }
  }
  if (lockFd === null) {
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

  // A3（#141）：interval、debounce、queued 三路触发共用一把串行闸。
  // tick 本体是同步构建（占满事件循环），真正的重入风险在闸外：publish.mjs 会
  // 重新构建一遍、耗时数秒，期间的触发必须合并成至多一次补跑，而不是排队连发。
  let tickBusy = false;
  let tickAgain = false;
  const doTick = () => {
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
      const hashOfDist = () =>
        createHash('sha256').update(readFileSync(join(project, 'dist', 'index.html'))).digest('hex');
      // 发布前二次核对：重读一遍刚构建的产物哈希，和跳过判据用的哈希对上才发布。
      const hash = hashOfDist();
      if (hash === lastHash()) {
        stamp('no change, skip');
        beat();
        return;
      }
      execFileSync('node', ['scripts/publish.mjs'], {cwd: project, stdio: 'pipe'});
      // publish.mjs 内部会再构建一次，实际发出去的是它那次构建的产物。
      // 状态文件必须记发布后复算的哈希（真正上线那份），否则下一轮拿发布前哈希
      // 对比必不相等，同内容连发第二轮。复算后若已是已记录哈希，说明无新内容。
      const publishedHash = hashOfDist();
      if (publishedHash === lastHash()) {
        stamp(`no change after publish rebuild, skip state update ${publishedHash.slice(0, 16)}`);
        beat();
        return;
      }
      writeFileSync(state, JSON.stringify({hash: publishedHash, at: new Date().toISOString()}, null, 2));
      stamp(`published ${publishedHash.slice(0, 16)}${publishedHash !== hash ? ' (post-publish rebuild differed from pre-hash)' : ''}`);
      beat();
    } catch (error) {
      // 失败留痕：日志记失败原因（截断保留），状态文件不更新，下轮 interval 重试。
      stamp(`failed: ${String(error.message ?? error).slice(0, 300)}`);
      beat();
    }
  };

  const tick = (reason = 'interval') => {
    if (tickBusy) {
      tickAgain = true;
      stamp(`tick coalesced (${reason}): a tick is already running, will rerun at most once`);
      return;
    }
    tickBusy = true;
    try {
      doTick();
    } finally {
      tickBusy = false;
      if (tickAgain) {
        tickAgain = false;
        tick('queued');
      }
    }
  };

  stamp(`worker start interval=${INTERVAL_MS}ms pid=${process.pid}`);
  writeDaemonStatus(true, process.pid);
  tick('startup');
  setInterval(() => tick('interval'), INTERVAL_MS);

  let pending = null;
  const schedule = (reason) => {
    if (pending) clearTimeout(pending);
    pending = setTimeout(() => {
      pending = null;
      stamp(`source changed: ${reason}`);
      tick(`watch:${reason}`);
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
