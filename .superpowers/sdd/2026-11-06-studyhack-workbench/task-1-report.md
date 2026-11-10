# Task 1 实施报告：精简工程骨架与项目规则

日期：2026-11-06  
状态：DONE  
项目根目录：`D:/AIC智能体互联/code/yanban-studyhack/`  
证据检查点：`D:/AIC智能体互联/code/yanban-studyhack/artifacts/2026-11-06-task-1-foundation/`

## 1. 实施内容

- 按 brief 创建最小 React 19 / Vite 8 / TypeScript 5.9 工程，保留指定依赖版本与 npm scripts。
- 提供共享身份接口：`productName: string`（`研伴`）和 `APP_VERSION: string`（`0.1.0`）。
- 创建最小中文首屏、严格 TypeScript 配置、Vite dev/preview 同源 Function 代理和生产构建脚本。
- 定义并消费全部 `--site-*` 设计变量，包含焦点样式、窄视口样式与 reduced-motion 处理。
- 写入项目专属 `AGENTS.md`、产品规则和交付规则；两条 Qoder 规则均使用 `trigger: always_on`。
- 创建 `.gitignore`，覆盖依赖、构建、证据、环境文件和设计目录。
- `npm install` 生成 `package-lock.json`；`npm ls --depth=0` 实测所有顶层依赖版本与 brief 一致。
- 未改写 `docs/` 中既有规格或计划。

## 2. 文件变更

相对项目根目录：

- `package.json`
- `package-lock.json`（npm install 生成）
- `tsconfig.json`
- `vite.config.ts`
- `index.html`
- `src/main.tsx`
- `src/App.tsx`
- `src/config.ts`
- `src/globals.css`
- `tests/smoke.test.ts`
- `scripts/build.mjs`
- `AGENTS.md`
- `.qoder/rules/product.md`
- `.qoder/rules/delivery.md`
- `.gitignore`
- `artifacts/2026-11-06-task-1-foundation/`（命令输出、脚本、JSON、截图和检查点）
- `.superpowers/sdd/2026-11-06-studyhack-workbench/task-1-report.md`

唯一超出 brief 展示片段的产品源码修改是 `index.html` 中的 `<link rel="icon" href="data:," />`：真实 Edge 验收先捕获 `/favicon.ico` 404 控制台错误，定位后做此单行根因修复，未忽略或过滤错误。

## 3. TDD：RED → GREEN 证据

### RED

在 `src/config.ts` 尚不存在时执行：

```text
npm test
退出码：1
```

实测失败：`Error: Cannot find module '../src/config' imported from .../tests/smoke.test.ts`。测试未跳过、未使用 mock，失败原因正是实现缺失。  
原始输出：`artifacts/2026-11-06-task-1-foundation/red-npm-test.log`。

### GREEN

写入 brief 指定的 `src/config.ts` 最小实现后执行：

```text
npm test
退出码：0
```

实测：1 个测试文件、1 个测试全部通过。  
原始输出：`artifacts/2026-11-06-task-1-foundation/green-npm-test.log`。

该 smoke test 直接导入真实模块，用手写独立字面量核对共享产品名与 `0.1.x` 版本契约；错误产品名或版本会使其失败。

## 4. 最终测试、类型检查与构建

最终重新执行：

```text
npm test && npm run typecheck && npm run build
退出码：0
```

结果：

- `npm test`：通过；`Test Files 1 passed (1)`，`Tests 1 passed (1)`。
- `npm run typecheck`：通过；`tsc --noEmit` 无错误。
- `npm run build`：通过；Vite `8.0.16`，16 个模块，生成真实 `dist/index.html`、JS 和 CSS。

最终原始输出：`artifacts/2026-11-06-task-1-foundation/final-verification.log`。  
安装核对：`artifacts/2026-11-06-task-1-foundation/npm-ls.log`（退出码 0）。

### 构建指纹与预算

`capture-build.mjs` 直接从最终 `dist` 复算 SHA-256、原始字节和 gzip 字节，退出码 0：

| 产物 | 原始字节 | gzip 字节 | SHA-256 |
|---|---:|---:|---|
| `dist/index.html` | 457 | 332 | `d7291df2e0adda05e29270cd26c8ddb60a10a958661b5511657d981e3027fde3` |
| `dist/assets/index-B5SmAuEO.js` | 191,212 | 59,790 | `0f34dfdb41d159da15c8aa645ce99f7f26ce79557c2873058cf3b606161033b4` |
| `dist/assets/index-xGKTGKJm.css` | 1,231 | 497 | `6075548193c67ff34d81508d18cfb0a7f0a651c98a428e96268db8d3d9ad8724` |

- 初始 JS gzip：59,790 / 204,800 字节，PASS。
- 首屏总 gzip：60,619 / 358,400 字节，PASS。
- 最终重跑构建后的哈希与浏览器验收时相同。

完整证据：`artifacts/2026-11-06-task-1-foundation/build-fingerprint.json`。

## 5. 真实生产产物浏览器验收

通过 `npm run preview -- --port 43179 --strictPort` 服务真实 `dist`，使用项目内 `playwright-core 1.65.0` 驱动已安装 Edge `149.0.4022.98`，未调用任何外部 Function。

最终命令：

```text
node artifacts/2026-11-06-task-1-foundation/browser-smoke.mjs
退出码：0
```

| 场景 | 视口 | 实测结果 | 截图 |
|---|---|---|---|
| Desktop | 1440×1000 | HTTP 200；中文 title/H1 正确；两个按钮可见；无横向溢出 | `D:/AIC智能体互联/code/yanban-studyhack/artifacts/2026-11-06-task-1-foundation/desktop.png` |
| Mobile | 390×844 | HTTP 200；中文 title/H1 正确；两个按钮可见；无横向溢出 | `D:/AIC智能体互联/code/yanban-studyhack/artifacts/2026-11-06-task-1-foundation/mobile.png` |

两种场景均为：

- `consoleErrors: []`
- `pageErrors: []`
- `requestFailures: []`
- 仅请求本地同源 HTML/JS/CSS，无 `/functions/v1/app` 请求。

结构化记录：`artifacts/2026-11-06-task-1-foundation/browser-smoke.json`。  
命令输出：`artifacts/2026-11-06-task-1-foundation/browser-smoke-command.log`。

两张截图均已逐张目视检查：中文无方框，标题和按钮完整，无遮挡、横向裁切或异常配色；桌面和移动浅色首屏符合最小骨架预期。

### 浏览器失败与修复留痕

- 初次执行退出码 1：捕获控制台 404，见 `browser-smoke-initial-failure.log`。
- 诊断复跑退出码 1：location 明确为 `http://127.0.0.1:43179/favicon.ico`，见 `browser-smoke-diagnostic.log`。
- 单行 favicon 修复后重建并复测，最终两场景 PASS；没有放宽断言。

### 进程清理

验收后停止后台预览任务。发现其已核对的 `node.exe` 子进程 PID 12424 仍监听 43179，仅清理该任务启动的 Vite preview 进程；最终 curl 包装检查退出码 0，端口不可访问。证据：`preview-cleanup.log`。

## 6. 自审

- 逐项对照 brief：要求的 14 个源码/配置/规则文件均已创建，指定版本、接口、内容和 frontmatter 得到保留；`package-lock.json` 是批准安装命令的自然产物。
- 检查 CSS：bg/fg/accent/on-accent/surface/muted/border/font/radius/space/type/motion 均既有定义也有实际消费。
- 检查规则：三条主流程、2–4 篇、手动追新、范围禁止项、构建指纹、浏览器/截图、公网未登录和证据目录规则均已覆盖。
- 检查测试：严格先 RED 后 GREEN；真实模块、无 mock、无跳过、无真实模型调用。
- 检查范围：未初始化 Git、未提交/推送、未访问或修改旧仓、未访问云服务、未配置 Secret/PAT、未安装 Deno 或系统依赖、未派发子代理。
- 最终验证在 favicon 修复之后重新执行；最终构建哈希与已验收浏览器产物一致。

## 7. 已知限制与 concerns

本任务范围内无未解决 concern。以下属于明确的未验证范围，不作为已完成功能宣称：

- 两个首屏按钮的业务行为由后续任务实现，本轮未测试课题闭环。
- 未测深色、打印、键盘交互和完整业务流程；仅覆盖桌面/移动浅色首屏。
- 未执行 Deno/云端兼容性、公网未登录验收，未调用真实模型或外部 Function；这些需要后续任务及相应授权。

完整检查点说明：`D:/AIC智能体互联/code/yanban-studyhack/artifacts/2026-11-06-task-1-foundation/checkpoint.md`。

## 8. Fix report：隔离 SDD 快照的测试发现范围

控制者在独立评审通过后重新执行 `npm test && npm run typecheck && npm run build`，发现 Vitest 同时收集了项目测试与 `task-1-head/tests/smoke.test.ts`：

```text
Test Files  2 passed (2)
Tests       2 passed (2)
```

这证明快照会被后续回归重复收集，并非预期的单份项目测试。根因是测试发现范围未限定，而 SDD 快照位于项目根目录内。

最小修复：`vite.config.ts` 增加 Vitest 类型引用，并设置 `test.include: ['tests/**/*.test.ts']`。未删除测试、未跳过测试、未修改断言。修复后重新执行同一命令，退出码 0：

```text
Test Files  1 passed (1)
Tests       1 passed (1)
tsc --noEmit：无错误
vite build：16 modules，built successfully
```

修复后的 `vite.config.ts` 已同步到 `task-1-head` 快照并重新生成 SHA-256 manifest；最终完整差异见 `task-1-review-final.md`。
