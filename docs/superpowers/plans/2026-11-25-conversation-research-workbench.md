# Conversation Research Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把研伴中栏改成 Qoder 式对话研究工作台：底部发送研究问题，Agent 返回真实检索与推荐，文献详情进入回答，用户确认后才比较。

**Architecture:** 从现有 Project、论文、矩阵与决策日志派生会话，不新增消息存储。推荐为确定性本地排序；现有 search/compare、隐私确认、配额、BYO、缓存和证据校验全部复用。

**Tech Stack:** React 19、TypeScript、Vitest、Playwright、Vite、Qoder Sites。

**Spec:** `docs/superpowers/specs/2026-11-25-conversation-research-workbench-design.md`

## Global Constraints

- 摘要证据规则不变：无连续摘要原文的格子必须为 `未知`。
- 每个课题仍是同一 `localStorage` 条目；不新增消息持久化键、账号或云同步。
- 推荐不调用模型；采用推荐不得直接发送模型请求。
- 每次比较仍为 2–4 篇有摘要且未撤稿论文；示例与真实结果分标。
- 测试禁止真实模型；云端真实调用只在既有授权验收范围内。
- 不修改旧仓 `D:/AIC智能体互联/code/yanban/`。
- 不主动 commit/push；当前工作树保留给用户。

---

### Task 1: 确定性论文推荐器

**Files:**
- Create: `functions/core/recommend.ts`
- Test: `tests/recommend.test.ts`

**Interfaces:**
- Produces: `recommendPapers(papers: Paper[], query: string): Paper[]`，最多返回 4 篇。

- [ ] **Step 1: 写失败测试**

```ts
const papers = [excluded, retracted, noAbstract, lowRelevance, highRelevance]
expect(recommendPapers(papers, 'agent tools').map(p => p.id)).toEqual(['high', 'low'])
expect(recommendPapers(papers, 'agent tools')).toHaveLength(2)
```

- [ ] **Step 2: 运行 RED**

Run: `npx vitest run tests/recommend.test.ts`
Expected: 模块不存在而 FAIL。

- [ ] **Step 3: 实现纯函数**

```ts
export function recommendPapers(papers: Paper[], query: string): Paper[] {
  return papers
    .filter(p => p.abstract !== '' && p.retracted !== true && p.status !== 'excluded')
    .sort((a, b) => relevanceScore(b, query) - relevanceScore(a, query))
    .slice(0, MAX_COMPARE_PAPERS)
}
```

- [ ] **Step 4: 运行 GREEN 与边界**

Run: `npx vitest run tests/recommend.test.ts`
Expected: 资格、相关度顺序、4 篇上限、空集全部 PASS。

---

### Task 2: 底部 composer 与发送语义

**Files:**
- Modify: `src/components/TopicSearch.tsx`
- Modify: `src/App.tsx`
- Modify: `src/shell-v4.css`
- Test: `e2e/conversation.mjs`

**Interfaces:**
- 保留 `TopicSearch({ loading, statusText, onSubmit, initialQuery })`。
- 提交按钮文字改为 `发送`；输入 accessible name 保持 `课题关键词`。

- [ ] **Step 1: 写失败浏览器测试**

```js
await page.getByRole('button', { name: '发送', exact: true }).click()
assert(searchCalls === 1)
const composerBottom = await page.locator('.composer').evaluate(el => el.getBoundingClientRect().bottom)
const threadBottom = await page.locator('.conversation__thread').evaluate(el => el.getBoundingClientRect().bottom)
assert(composerBottom >= threadBottom)
```

- [ ] **Step 2: 运行 RED**

Run: `node e2e/conversation.mjs`
Expected: 因缺少「发送」与 `.conversation__thread` 而 FAIL。

- [ ] **Step 3: 最小实现**

将输入改为 textarea；Enter 提交、Shift+Enter 换行；空输入禁用发送。将 `.composer` 放到会话流之后，ExportMenu 保持在 composer 内并复用现有下载回调。

- [ ] **Step 4: 运行 GREEN**

Run: `node e2e/conversation.mjs`
Expected: 发送一次、Enter/Shift+Enter、底部布局、390px 无溢出 PASS。

---

### Task 3: 派生会话与 Agent 回答

**Files:**
- Create: `src/components/ConversationThread.tsx`
- Modify: `src/App.tsx`
- Modify: `src/shell-v4.css`
- Test: `e2e/conversation.mjs`

**Interfaces:**
- `ConversationThread` 只渲染，不联网。
- Props 包含 `project`、`loading`、`statusText`、`failureContent`、`recommendations`、`matrix`、`onAdopt`、`onOpenMatrix`、`library`。

- [ ] **Step 1: 写失败测试**

提交 `conversation research` 后断言：

```js
assert(await page.locator('.message--user').innerText() === 'conversation research')
assert(await page.locator('.message--agent').innerText()).includes('检索')
assert(await page.locator('.conversation > #library').count() === 0)
assert(await page.locator('.message--agent details').count() === 1)
```

- [ ] **Step 2: 运行 RED**
Expected: 会话消息尚不存在。

- [ ] **Step 3: 实现派生视图**

用户课题来自 `lastQuery/pendingQuery/project.query`；Agent 状态来自现有 `statusText`、失败、缓存和 matrix。将现有 PaperLibrary 作为 `library` 传入并放入 Agent 回答的原生 details，不在下方重复挂载。

- [ ] **Step 4: 运行 GREEN 与恢复测试**
Expected: 进度、成功、失败、缓存恢复均可见；刷新/切题零重放。

---

### Task 4: 推荐采用与证据入口

**Files:**
- Modify: `src/App.tsx`
- Modify: `src/components/ConversationThread.tsx`
- Test: `e2e/conversation.mjs`

**Interfaces:**
- `onAdopt` 用推荐 key 替换当前选择并打开 `#matrix`。
- 下一轮通过 `shortcutsRef.current.compare()` 调用现有 `handleCompare`，从而只打开既有隐私确认，不直接 fetch。

- [ ] **Step 1: 写失败测试**

mock 两篇合格论文与一条 provider 路由；点击「采用推荐并比较」后：

```js
assert(await page.locator('#matrix').evaluate(el => el.open))
assert(await page.getByRole('alertdialog').count() === 1)
assert(providerCalls === 0)
```

点击确认后 provider 才可返回合法矩阵；Agent 回答出现 `填入 2 / 8 格，未知 6 格`。

- [ ] **Step 2: 运行 RED**
Expected: 推荐采用动作不存在。

- [ ] **Step 3: 实现**

先取消不在推荐集中的已选项，再选择推荐项；打开矩阵 details；下一任务通过当前 shortcuts ref 调用比较。若无摘要/撤稿/排除，推荐器已在 Task 1 排除。

- [ ] **Step 4: 运行 GREEN 与负控**
Expected: 采用推荐零模型、确认后一次 mock、摘要回执进入会话；篡改绕过确认的负控会红，字节还原后绿。

---

### Task 5: 视觉、完整验证与发布

**Files:**
- Modify: `src/shell-v4.css`
- Modify: 受影响 e2e/dev 定位器
- Modify: `.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md`

**Interfaces:**
- 保留三栏、右侧折叠卡、任务历史、设置与既有导出函数。

- [ ] **Step 1: 更新旧测试的操作前提**

将旧「检索」按钮定位改为「发送」；旧功能测试通过 `openToolCards` 展开工具。新会话套件继续验证默认布局，不通过测试后门绕过。

- [ ] **Step 2: 视觉与可访问性**

缩小空状态 hero；会话流可滚动、composer 底部可达；用户/Agent 不仅靠颜色区分；移动 390px、深色/浅色、44px 触控与 axe serious/critical=0。

- [ ] **Step 3: 完整验证**

Run: `npm run verify`
Expected: manifest overallRc=0，六步 rc=0；记录 vitest/e2e/capture 的真实读数，逐张 Read 新增会话截图。

- [ ] **Step 4: 发布与匿名验收**

复用既有 Project/Site、functions、Secret 引用与 schema，新 actionId 发布。匿名 headed 验收入口字节、空状态、发送一次、推荐与隐私边界、示例恢复、右栏独立折叠、移动无溢出、0 console/0 failed request。

- [ ] **Step 5: ledger 与限制**

追加 DECISION/EVIDENCE/LIMITATION；不把派生会话称为独立聊天数据库，不宣称自由研究 Agent，不把 mock 推荐/比较写成真实模型质量结果。
