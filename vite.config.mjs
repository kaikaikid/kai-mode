/* kai-mode UI 构建配置
 * 目标：把 ui/app 下的 React 源码打成「单个 HTML」，与现有 Python 构建链共存。
 * 约束：
 *   1. outDir 固定 ui/dist/app，且只清自己这一层，不得碰 scripts/build_ui.py 产出的 dist 三件套；
 *   2. 一切资源内联（singlefile），产物必须能 file:// 双击直开，不依赖本地服务；
 *   3. 令牌唯一来源仍是 ui/tokens.css，这里只做 Tailwind 主题映射，不新增色值。
 */
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

export default defineConfig({
  root: 'ui/app',
  plugins: [react(), tailwindcss(), viteSingleFile()],
  build: {
    outDir: '../dist/app',
    emptyOutDir: true,
    target: 'es2020',
    assetsInlineLimit: 100000000,
    cssCodeSplit: false,
    reportCompressedSize: false
  }
});
