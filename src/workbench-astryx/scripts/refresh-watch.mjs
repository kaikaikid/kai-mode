#!/usr/bin/env node
// 低频刷新守护：30 分钟跑一次 build:publish，内容没变就跳过（哈希相同不重复发版）。
// 与 kmm-hotupdate 分开：不共享 git 清洁状态，不碰结构快照。
// 控制文件：refresh-watch.pause 存在即暂停；refresh-watch.log 记日志。
import {execFileSync} from 'node:child_process';
import {existsSync, appendFileSync, readFileSync, writeFileSync, unlinkSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, '..');
const pause = join(project, 'refresh-watch.pause');
const log = join(project, 'refresh-watch.log');
const state = join(project, 'refresh-watch.state.json');
const lock = join(project, 'refresh-watch.lock');
const INTERVAL_MS = Number(process.env.REFRESH_INTERVAL_MS ?? 30 * 60 * 1000);

// 单实例：已有活着的守护就退出，避免两个进程同时发版。
if (existsSync(lock)) {
  const other = Number(readFileSync(lock, 'utf8').trim());
  let alive = false;
  if (other) {
    try {
      process.kill(other, 0);
      alive = true;
    } catch {
      alive = false;
    }
  }
  if (alive) {
    console.log(`refresh-watch already running (pid ${other}), exit`);
    process.exit(0);
  }
}
writeFileSync(lock, String(process.pid));
const release = () => {
  try {
    if (Number(readFileSync(lock, 'utf8').trim()) === process.pid) unlinkSync(lock);
  } catch {
    // 锁已不在，无需处理。
  }
};
process.on('exit', release);
process.on('SIGINT', () => process.exit(0));
process.on('SIGTERM', () => process.exit(0));

function stamp(message) {
  const line = `${new Date().toISOString()} ${message}\n`;
  appendFileSync(log, line);
  process.stdout.write(line);
}

function lastHash() {
  try {
    return JSON.parse(readFileSync(state, 'utf8')).hash;
  } catch {
    return null;
  }
}

function tick() {
  if (existsSync(pause)) {
    stamp('paused (refresh-watch.pause)');
    return;
  }
  try {
    execFileSync('node', ['scripts/gen-data.mjs'], {cwd: project, stdio: 'pipe'});
    execFileSync('node', ['scripts/gen-live.mjs'], {cwd: project, stdio: 'pipe'});
    execFileSync('node', ['node_modules/vite/bin/vite.js', 'build'], {cwd: project, stdio: 'pipe'});
    const hash = createHash('sha256').update(readFileSync(join(project, 'dist', 'index.html'))).digest('hex');
    if (hash === lastHash()) {
      stamp('no change, skip');
      return;
    }
    execFileSync('node', ['scripts/publish.mjs'], {cwd: project, stdio: 'pipe'});
    writeFileSync(state, JSON.stringify({hash, at: new Date().toISOString()}, null, 2));
    stamp(`published ${hash.slice(0, 16)}`);
  } catch (error) {
    stamp(`failed: ${String(error.message ?? error).slice(0, 300)}`);
  }
}

stamp(`start interval=${INTERVAL_MS}ms project=${project}`);
tick();
setInterval(tick, INTERVAL_MS);
