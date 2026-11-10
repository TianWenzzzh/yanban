# Task 1 brief — 精简工程骨架与项目规则

Source plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md

## Global Constraints

- 项目根目录是 `D:/AIC智能体互联/code/yanban-studyhack/`，所有相对路径均从该目录解析。
- 旧仓 `D:/AIC智能体互联/code/yanban/` 只读；不得复制数据库、日志、内部笔记或凭据。
- 无证据、证据非连续原文、伪造数字/专名的矩阵格必须为 `未知`。
- 示例和真实结果必须有明确标识；测试不得调用真实模型。
- 论文状态与完整课题仅保存浏览器；数据库只保存每日配额槽。
- Function 不安装 npm 依赖，不接受任意上游 URL，不向浏览器返回 Secret 或原始上游错误。
- 真实比较最多 4 篇、64 KiB 请求体、每篇 6000 摘要字符、temperature 0、1800 output tokens、45 秒超时。
- 公开真实比较默认每日 60 次，数据库占用失败必须 fail closed。
- 首屏初始 JS 不超过 200 KiB gzip，首屏总传输不超过 350 KiB gzip。
- UI 完成必须包含真实构建产物的浏览器验收和代理目视截图。
- 不自动 `git commit`、`git push`、论坛发帖或公网发布；检查点只保存证据。
- 创建 Sites/Functions/数据库、设置 Secret、改变公开访问、云端发布均须逐步取得用户授权。
- 不开启 QCA/QODER_PAT，不安装 Deno；没有 Deno 时如实保留云端兼容性验证。

## Task 1: 精简工程骨架与项目规则

**Files:**
- Create: `package.json`, `tsconfig.json`, `vite.config.ts`, `index.html`
- Create: `src/main.tsx`, `src/App.tsx`, `src/config.ts`, `src/globals.css`
- Create: `tests/smoke.test.ts`, `scripts/build.mjs`
- Create: `AGENTS.md`, `.qoder/rules/product.md`, `.qoder/rules/delivery.md`
- Create: `.gitignore`

**Interfaces:**
- Produces: `productName: string`、`APP_VERSION: string`；后续页头与构建证据共用。
- Produces: `npm test`、`npm run typecheck`、`npm run build`、`npm run preview`。

### Step 1: 写最小配置和失败 smoke test

`package.json` 使用已核对兼容性的版本：

```json
{
  "name": "yanban-studyhack",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "engines": { "node": ">=24.0.0" },
  "scripts": {
    "dev": "vite --host 127.0.0.1",
    "build": "node scripts/build.mjs",
    "preview": "vite preview --host 127.0.0.1",
    "test": "vitest run",
    "test:watch": "vitest",
    "typecheck": "tsc --noEmit"
  },
  "dependencies": {
    "react": "19.2.6",
    "react-dom": "19.2.6"
  },
  "devDependencies": {
    "@types/node": "26.6.6",
    "@types/react": "19.2.14",
    "@types/react-dom": "19.2.3",
    "@vitejs/plugin-react": "6.0.2",
    "playwright-core": "1.65.0",
    "typescript": "5.9.3",
    "vite": "8.0.16",
    "vitest": "5.1.0"
  }
}
```

`tests/smoke.test.ts`：

```ts
import { describe, expect, it } from 'vitest'
import { APP_VERSION, productName } from '../src/config'

describe('project identity', () => {
  it('uses the StudyHack product identity', () => {
    expect(productName).toBe('研伴')
    expect(APP_VERSION).toMatch(/^0\.1\./)
  })
})
```

### Step 2: 安装本地依赖并确认测试因实现缺失而失败

Run: `npm install && npm test`
Expected: 安装成功；测试 FAIL，原因是 `src/config.ts` 尚不存在。不得用跳过测试掩盖。

### Step 3: 写最小可运行实现

`src/config.ts`：

```ts
export const productName = '研伴'
export const APP_VERSION = '0.1.0'
```

`src/App.tsx`：

```tsx
export default function App() {
  return (
    <main>
      <p>StudyHack · 课题跟踪工作台</p>
      <h1>不只找到论文，更让课题接着走。</h1>
      <button type="button">打开示例课题</button>
      <button type="button">输入我的课题</button>
    </main>
  )
}
```

`src/main.tsx`：

```tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './globals.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode><App /></React.StrictMode>,
)
```

`vite.config.ts`：

```ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: { host: '127.0.0.1', proxy: { '/functions/v1/app': 'http://127.0.0.1:8000' } },
  preview: { host: '127.0.0.1', proxy: { '/functions/v1/app': 'http://127.0.0.1:8000' } },
  build: { outDir: 'dist' },
})
```

`scripts/build.mjs`：

```js
process.env.NODE_ENV = 'production'
const { build } = await import('vite')
await build({ mode: 'production' })
```

`tsconfig.json` 开启 `strict`、`noEmit`、`ES2022`、`Bundler`、`react-jsx`，包含 `src`、`functions/core`、`functions/providers`、`functions/handler.ts`、`functions/quota.ts`、`tests` 和 `vite.config.ts`：

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "strict": true,
    "noEmit": true,
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "react-jsx",
    "types": ["node", "vite/client"],
    "skipLibCheck": true
  },
  "include": ["src", "functions/core", "functions/providers", "functions/handler.ts", "functions/quota.ts", "tests", "vite.config.ts"],
  "exclude": ["node_modules", "dist", "functions/index.ts", "functions/platform", "dev"]
}
```

`index.html` 设置中文语言、viewport、`研伴 · 课题跟踪工作台` 标题和 `<div id="root"></div>`。`globals.css` 定义并消费 `--site-bg/fg/accent/on-accent/surface/muted/border/font/radius/space/type/motion`，包含：

```css
:root {
  --site-bg: #f5f7f4; --site-fg: #17221b; --site-accent: #176b4d;
  --site-on-accent: #fff; --site-surface: #fff; --site-muted: #647168;
  --site-border: #d8dfd9; --site-font: system-ui, sans-serif;
  --site-radius: 14px; --site-space: 1; --site-type: 1; --site-motion: 1;
}
body { margin: 0; color: var(--site-fg); background: var(--site-bg); font-family: var(--site-font); }
button { border-radius: var(--site-radius); padding: calc(10px * var(--site-space)); }
h1 { font-size: calc(40px * var(--site-type)); }
:focus-visible { outline: 3px solid var(--site-accent); outline-offset: 3px; }
@media (prefers-reduced-motion: reduce) { * { scroll-behavior: auto !important; transition: none !important; } }
```

### Step 4: 写项目专属边界规则

`AGENTS.md` 只写本项目约束：旧仓只读；示例/真实必须标识；无证据必未知；测试禁止真实模型；UI 必须浏览器与截图验收；云资源/Secret/发布/PAT 单独授权；实测与未验证分开报告。

`.qoder/rules/product.md` 使用 frontmatter：

```yaml
---
trigger: always_on
---
```

正文固定三条主流程、2–4 篇比较、手动追新、禁止 PDF/账号/长篇综述/QCA 范围回潮。`.qoder/rules/delivery.md` 使用相同触发方式，固定构建指纹、浏览器验收、未登录公网验收和证据目录规则。

`.gitignore` 至少包含 `node_modules/`、`dist/`、`artifacts/`、`.env*`、`!.env.example`、`.qoder/design/`。

### Step 5: 验证并记录检查点

Run: `npm test && npm run typecheck && npm run build`
Expected: 全部 PASS，`dist/index.html` 存在。保存命令与退出码到首个 `artifacts/` 检查点；不提交 Git。

## Controller adaptations

- This standalone directory is not a Git repository. Do not initialize Git and do not create commits.
- Follow TDD: preserve the RED command/output before creating `src/config.ts`, then preserve GREEN output.
- Save the first evidence checkpoint under `artifacts/` with actual commands, exit codes, outputs and known limitations.
- Do not dispatch any subagent.
