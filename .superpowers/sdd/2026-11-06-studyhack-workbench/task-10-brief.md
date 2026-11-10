# Task 10 brief — 课题复访、追新和本地多课题

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Project root: D:/AIC智能体互联/code/yanban-studyhack
Base snapshot: task-9-fix-1-head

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

### Task 10: 课题复访、追新和本地多课题

**Files:**
- Create: `src/components/FollowUp.tsx`, `src/components/ProjectSwitcher.tsx`
- Modify: `src/App.tsx`
- Test: `e2e/follow-up.mjs`

**Interfaces:**
- Consumes: `applyCheck`、`createProjectStore`、`GET /search`。

- [ ] **Step 1: 写复访失败测试**

首次 mock 返回三篇，第二次 mock 返回同样三篇加第四篇。断言第一次显示 3 篇新文献，第二次只显示第四篇；第三次相同结果不重复报新。模拟完全失败时 `lastCheckedAt` 和已见集合不变。

- [ ] **Step 2: 实现手动追新**

FollowUp 明示“不会自动推送，点击时检查”。成功后用 `applyCheck` 更新全部已见键，列表最多展示 12 条并显示 `另有 N 篇`；部分失败显示来源名称和“结果可能不完整”。

- [ ] **Step 3: 实现本地课题切换**

支持新建、切换和删除当前课题；删除使用确认对话框，默认焦点在取消。切换和刷新只恢复状态，不自动发出检索/比较请求。

- [ ] **Step 4: 验证**

Run: `npm run build && node e2e/follow-up.mjs`  
Expected: 差分、失败原子性、排除不重现、无刷新重放全部 PASS。

---

## 附录：控制器裁决 1–8（派发原文，2026-11-07 补录）

**补录说明**：以下八条裁决随 Task 10 派发提示词发出并被实施者落实（task-10-report.md 与 e2e/follow-up.mjs 头注均引用），但当时未写入本简报文件，独立评审因此标记了出处缺口（task-10-review.md ⚠️ 1）。2026-11-07 控制器从会话转录中逐字恢复派发原文补录于此——这是**恢复的原件，不是事后重构**。自本日起的流程规则：所有派发裁决必须在派发前写入任务简报文件。

派发前置要求（原文摘录）：新测试文件 e2e/follow-up.mjs 的 evidenceDir 必须是全新独立目录 `artifacts/2026-11-07-task-10`（不得复用旧目录）。

控制器裁决（必须落实）：

1. **F6**：恢复的 localStorage matrixCache 目前仅形状校验即展示。store.ts 不在你的可改清单 → 在 App.tsx 的恢复/展示路径对缓存矩阵做语义再校验（用 validateMatrixPayload/validateCell 对着当前 papers/columns），伪造格展示为「未知」。在 e2e/follow-up.mjs 加负控场景：预置被篡改的 localStorage 缓存格（伪造数字/专名），断言 UI 显示未知格文案且不崩溃。
2. **文件清单裁决**：简报清单为 Create src/components/FollowUp.tsx、src/components/ProjectSwitcher.tsx、e2e/follow-up.mjs；Modify src/App.tsx。控制器追加允许：src/globals.css 仅追加两个新组件所需样式段（沿用现有命名风格，不改既有规则）。其余文件一律不动（functions/core/*、src/lib/*、既有组件、既有 e2e 均只读）。
3. 删除课题用原生 dialog 确认、默认焦点在取消（参考 EvidenceDrawer 的 showModal/焦点还原模式）；切换课题与刷新只恢复状态，零自动 search/compare 请求（e2e 断言调用计数）。
4. FollowUp 文案明示「不会自动推送，点击时检查」；成功列表最多 12 条 + 「另有 N 篇」；部分失败显示来源名称 + 「结果可能不完整」；完全失败时 lastCheckedAt 与 seenKeys 不变（原子性负控）。
5. TDD：先写 e2e/follow-up.mjs 全部场景，对当前构建跑一次捕获 RED（缺控件/缺行为），把 RED 输出存证；再实现到 GREEN。RED 与 GREEN 证据分目录：RED 用 `artifacts/2026-11-07-task-10-red`，GREEN 用 `artifacts/2026-11-07-task-10`（实现完成后把 evidenceDir 切到 GREEN 目录再跑；RED 目录保留不覆盖）。
6. 验证序列：npm run build && node e2e/follow-up.mjs（GREEN）；npm test；npm run typecheck。不要跑 e2e/library.mjs / e2e/matrix.mjs（它们的 evidenceDir 指向历史证据目录，回归由控制器收尾时统一安排）。首屏 JS gzip ≤200 KiB、总 ≤350 KiB（用 node zlib 实测 dist 三件并记录 SHA-256/raw/gzip）。
7. 截图：follow-up e2e 至少落桌面 1440x1000 与移动 390x844 的追新结果态、课题切换器态、删除确认 dialog 态 PNG；控制器之后亲自目视。
8. 测试禁调真实模型/真实文献源：仅同源 route mock。

**评审后的解释性裁决（2026-11-07，见 progress.md「Task 10 independent review adjudication」）**：裁决 4 的「完全失败时 lastCheckedAt 与 seenKeys 不变」绑定一切完全失败形态，不限于 HTTP 500 信封；服务端可达的 HTTP 200 + papers=[] + 全部三个 live 来源 failed 的退化形态同样适用（I1，修复轮 1 处理）。

