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

// --- A2（#140）回读严格校验工具：禁止「回读非空即成功」。 ---
// MCP 两种回包形态都认：hub 直连回纯 JSON（Accept 含 application/json 时），
// 经网关/代理时回 SSE（逐行 data:）。先按纯 JSON 挖，挖不到再按 SSE 逐行挖。
function extractTexts(msg) {
  const content = msg?.result?.content;
  if (!Array.isArray(content)) return [];
  return content.filter((i) => typeof i?.text === 'string').map((i) => i.text);
}
function rpcText(raw) {
  try {
    const joined = extractTexts(JSON.parse(raw)).join('\n');
    if (joined) return joined;
  } catch {
    // 不是纯 JSON，走 SSE 分支。
  }
  const texts = [];
  for (const line of String(raw).split(/\r?\n/)) {
    if (!line.startsWith('data:')) continue;
    try {
      texts.push(...extractTexts(JSON.parse(line.slice(5).trim())));
    } catch {
      // 非 JSON 的 data 行忽略。
    }
  }
  return texts.length ? texts.join('\n') : String(raw);
}

function parseReadback(text) {
  const versionMatch = text.match(/version (\d+) of (\d+)/);
  const marker = 'index.html:\n';
  const at = text.indexOf(marker);
  const html = at >= 0 ? text.slice(at + marker.length) : '';
  return {
    version: versionMatch ? Number(versionMatch[1]) : null,
    html,
    htmlHash: html ? createHash('sha256').update(html.trim()).digest('hex') : null,
  };
}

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
if (!initRes.ok) throw new Error(`initialize 失败：HTTP ${initRes.status}`);
const sessionId = initRes.headers.get('mcp-session-id');
// 无 session 时后续 tools/call 没有会话归属，明确失败，不继续发。
if (!sessionId) throw new Error('initialize 未返回 mcp-session-id，无法建立发布会话，终止发布');
const headers = {
  'Content-Type': 'application/json',
  Accept: 'application/json, text/event-stream',
  'Mcp-Session-Id': sessionId,
};

await fetch(MCP_URL, {
  method: 'POST',
  headers,
  body: JSON.stringify({jsonrpc: '2.0', method: 'notifications/initialized'}),
}).catch(() => {});

async function callTool(id, name, args) {
  const res = await fetch(MCP_URL, {
    method: 'POST',
    headers,
    body: JSON.stringify({jsonrpc: '2.0', id, method: 'tools/call', params: {name, arguments: args}}),
  });
  const raw = await res.text();
  return {status: res.status, ok: res.ok, raw, text: rpcText(raw)};
}

// 发布前先读当前版本：回读要核对「版本号恰好 +1、本体哈希等于本次构建」；
// 预读失败就终止（fail-closed），不带未知状态去发布。
const pre = await callTool(2, 'magpie-artifacts__read_artifact', {id: ARTIFACT_ID});
if (!pre.ok || /"error"|"isError":true/.test(pre.raw)) {
  throw new Error(`发布前预读失败（HTTP ${pre.status}）：${pre.text.slice(0, 300)}`);
}
const before = parseReadback(pre.text);
if (before.version === null) {
  throw new Error(`发布前预读未解析出版本号，无法严格回读，终止发布。预读片段：${pre.text.slice(0, 200)}`);
}

const pub = await callTool(1, 'magpie-artifacts__publish_artifact', {
  id: ARTIFACT_ID,
  file_path: built,
  label,
  description: 'kai-mode 工作台（三栏：左导航 / 中工作区 / 右监视器）',
});
if (!pub.ok || /"error"|"isError":true/.test(pub.raw)) {
  throw new Error(`发布失败：HTTP ${pub.status} ${pub.text.slice(0, 400)}`);
}
console.log(`      已发布 ${ARTIFACT_ID} · ${label}`);

console.log('[4/4] 回读严格校验');
const post = await callTool(3, 'magpie-artifacts__read_artifact', {id: ARTIFACT_ID});
if (!post.ok || /"error"|"isError":true/.test(post.raw)) {
  throw new Error(`发布后回读失败（HTTP ${post.status}）：${post.text.slice(0, 300)}`);
}
const after = parseReadback(post.text);
const expectedHash = createHash('sha256').update(readFileSync(built, 'utf8').trim()).digest('hex');
const problems = [];
if (after.version !== before.version + 1) {
  problems.push(`版本号不符：期望 v${before.version + 1}，回读 v${after.version ?? '未解析'}`);
}
if (after.htmlHash !== expectedHash) {
  problems.push(
    `本体哈希不符：期望 ${expectedHash.slice(0, 16)}…（本次构建），回读 ${after.htmlHash ? after.htmlHash.slice(0, 16) + '…' : '未解析到本体（无 index.html 段）'}`,
  );
}
if (problems.length > 0) {
  throw new Error(`回读校验不通过（发布可能未生效或读到旧版）：\n${problems.map((p) => `  - ${p}`).join('\n')}`);
}
console.log(`      回读通过：v${before.version} → v${after.version}，本体哈希 ${expectedHash.slice(0, 16)}… 与构建一致`);
console.log(`\n完成：${ARTIFACT_ID} · ${size} B · commit ${source} · v${after.version}`);
