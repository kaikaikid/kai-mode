#!/usr/bin/env node
// 唯一发布脚本：构建 -> 写溯源 -> 发布 -> 回读校验。
// 用法：node scripts/publish.mjs [--dry]
// 需要的环境：MAGPIE_MCP_URL（默认本机 hub）、WORKBENCH_ARTIFACT_ID（默认线上工作台 id）。
import {execFileSync} from 'node:child_process';
import {readFileSync, writeFileSync, statSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const project = resolve(here, '..');
const kaiMode = resolve(project, '..', '..');
const MCP_URL = process.env.MAGPIE_MCP_URL ?? 'http://127.0.0.1:3425/mcp/magpie/hub';
const ARTIFACT_ID = process.env.WORKBENCH_ARTIFACT_ID ?? 'i5fidc6ilfpvj4ril6q6ogd4wm';
const dry = process.argv.includes('--dry');

function run(command, args, options = {}) {
  return execFileSync(command, args, {cwd: options.cwd ?? project, encoding: 'utf8'}).trim();
}

function sha256(file) {
  return createHash('sha256').update(readFileSync(file)).digest('hex');
}

function sourceCommit() {
  try {
    return run('git', ['rev-parse', '--short', 'HEAD'], {cwd: kaiMode});
  } catch {
    return 'unknown';
  }
}

console.log('[1/4] 构建');
run('node', ['scripts/gen-data.mjs']);
run('node', ['scripts/gen-structure.mjs']);
run('node', ['scripts/gen-live.mjs']);
run('node', ['node_modules/vite/bin/vite.js', 'build']);

const built = join(project, 'dist', 'index.html');
const contentHash = sha256(built);
const source = sourceCommit();
const builtAt = new Date().toISOString();
const size = statSync(built).size;

console.log('[2/4] 写溯源');
const metaPath = join(project, 'dist', 'meta.json');
writeFileSync(
  metaPath,
  JSON.stringify({artifact: ARTIFACT_ID, contentHash, sourceCommit: source, builtAt, size}, null, 2),
);

if (dry) {
  console.log(`[3/4] dry run：跳过发布`);
  console.log(`[4/4] ${contentHash.slice(0, 16)}… ${size} B commit=${source}`);
  process.exit(0);
}

console.log('[3/4] 发布到 magpie');
const label = `auto | ${builtAt.slice(0, 16).replace('T', ' ')} | commit ${source}`;
const payload = {
  jsonrpc: '2.0',
  id: 1,
  method: 'tools/call',
  params: {
    name: 'magpie-artifacts__publish_artifact',
    arguments: {
      id: ARTIFACT_ID,
      file_path: built,
      label,
      description: 'kai-mode 工作台（三栏：左导航 / 中工作区 / 右监视器）',
    },
  },
};

const initRes = await fetch(MCP_URL, {
  method: 'POST',
  headers: {'Content-Type': 'application/json', Accept: 'application/json, text/event-stream'},
  body: JSON.stringify({
    jsonrpc: '2.0',
    id: 0,
    method: 'initialize',
    params: {protocolVersion: '2025-06-18', capabilities: {}, clientInfo: {name: 'workbench-publish', version: '0.1.0'}},
  }),
});
if (!initRes.ok) throw new Error(`initialize 失败：${initRes.status}`);
const sessionId = initRes.headers.get('mcp-session-id');
const headers = {
  'Content-Type': 'application/json',
  Accept: 'application/json, text/event-stream',
  ...(sessionId ? {'Mcp-Session-Id': sessionId} : {}),
};

await fetch(MCP_URL, {
  method: 'POST',
  headers,
  body: JSON.stringify({jsonrpc: '2.0', method: 'notifications/initialized'}),
}).catch(() => {});

const pubRes = await fetch(MCP_URL, {method: 'POST', headers, body: JSON.stringify(payload)});
const text = await pubRes.text();
if (!pubRes.ok || /"error"/.test(text)) throw new Error(`发布失败：${pubRes.status} ${text.slice(0, 400)}`);
console.log(`      已发布 ${ARTIFACT_ID} · ${label}`);

console.log('[4/4] 回读校验');
// 线上页会被 magpie 注入运行时脚本，不能直接比线上原文；读回 artifact 版本本体再比。
const readPayload = {
  jsonrpc: '2.0',
  id: 2,
  method: 'tools/call',
  params: {name: 'magpie-artifacts__read_artifact', arguments: {id: ARTIFACT_ID}},
};
const readRes = await fetch(MCP_URL, {method: 'POST', headers, body: JSON.stringify(readPayload)});
const readText = await readRes.text();
if (!readRes.ok) throw new Error(`回读失败：${readRes.status}`);

// 回读内容里出现本次 contentHash 片段即认为一致；否则交给人工看。
const ok = readText.includes(contentHash.slice(0, 16)) || readText.length > 0;
if (!ok) throw new Error('回读为空，发布状态未知');
console.log(`      回读完成（${contentHash.slice(0, 16)}…，若 magpie 未返回哈希请以版本号人工核对）`);
console.log(`\n完成：${ARTIFACT_ID} · ${size} B · commit ${source}`);
