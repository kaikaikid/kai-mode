#!/usr/bin/env node
// scan-style.mjs（E2/#151）：工作台样式静态扫描（grep 级门禁）。
// 用法：node scripts/scan-style.mjs [workbenchRoot]
// 规则（任一命中即非零退出，逐条打印）:
//   1. --wb-mint* 兼容令牌复活（已收口删除，不许回流）；
//   2. 死类：global.css 定义的 .wb-* 类在 src/**/*.{ts,tsx}（src/data 除外）零引用
//      （白名单前缀见下：动态拼接类）；
//   3. :root 之外出现 rgba( —— 颜色只许在 :root 令牌里声明；
//   4. :root 之外 font-size 写字面量 px —— 字号只许用 --wb-fs-* 令牌。
import {existsSync, readFileSync, readdirSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(process.argv[2] ?? resolve(here, '..'));
const srcDir = join(root, 'src');
const cssPath = join(srcDir, 'global.css');
const violations = [];

// 动态拼接类白名单前缀：ui/blocks.tsx 用 `wb-note--${status}` 拼接，
// 具体后缀（warning/error/success）在源码里不是整词出现，按前缀放行。
const DYNAMIC_CLASS_PREFIXES = ['wb-note--'];

function walk(dir, out = []) {
  for (const entry of readdirSync(dir, {withFileTypes: true})) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name !== 'data' && entry.name !== 'node_modules') walk(full, out);
    } else if (/\.(ts|tsx)$/.test(entry.name)) {
      out.push(full);
    }
  }
  return out;
}

if (!existsSync(cssPath)) {
  console.log(`STYLE_SCAN_FAIL 入口缺失：${cssPath} 不存在`);
  process.exit(1);
}

const css = readFileSync(cssPath, 'utf8');

// 规则 1：mint 兼容令牌不许回流。
if (/--wb-mint/.test(css)) violations.push('--wb-mint* 兼容令牌复活（E2 已收口删除）');

// 规则 2：死类。
const defined = new Set([...css.matchAll(/\.(wb-[a-z0-9_-]+)/g)].map((m) => m[1]));
const referencedText = walk(srcDir).map((f) => readFileSync(f, 'utf8')).join('\n');
const dead = [...defined]
  .filter((cls) => !referencedText.includes(cls))
  .filter((cls) => !DYNAMIC_CLASS_PREFIXES.some((prefix) => cls.startsWith(prefix)))
  .sort();
for (const cls of dead) violations.push(`死类 .${cls}：global.css 有定义但 src 无引用`);

// 规则 3/4：:root 之外不许 rgba( 与 font-size 字面量。
const rootMarker = css.indexOf(':root');
const rootEnd = rootMarker >= 0 ? css.indexOf('\n}\n', rootMarker) : -1;
const rest = rootEnd >= 0 ? css.slice(rootEnd + 3) : css;
const restLines = rest.split('\n');
const linesBeforeRest = rootEnd >= 0 ? css.slice(0, rootEnd + 3).split('\n').length : 1;
restLines.forEach((line, i) => {
  if (/rgba\(/.test(line)) violations.push(`global.css:${linesBeforeRest + i} :root 之外出现 rgba(：${line.trim().slice(0, 80)}`);
  if (/font-size:\s*\d/.test(line)) violations.push(`global.css:${linesBeforeRest + i} :root 之外 font-size 字面量：${line.trim().slice(0, 80)}`);
});

if (violations.length > 0) {
  console.log('STYLE_SCAN_FAIL 工作台样式扫描未通过：');
  for (const v of violations) console.log(`  - ${v}`);
  process.exit(1);
}
console.log(`STYLE_SCAN_OK classes=${defined.size} dead=0 mint=0 rgbaOutsideRoot=0 fontLiteralOutsideRoot=0 root=${root}`);
