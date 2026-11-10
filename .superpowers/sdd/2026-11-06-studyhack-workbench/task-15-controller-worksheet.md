# Task 15 控制器验收工作单（Step 3/4 + VALIDATION，子代理返回后执行）

子代理 owns `e2e/run-all.mjs` + `e2e/capture.mjs` + 回归 + 负控（ageneral-purpose-d0d373577f2d4c7e，运行中）。
控制器 owns 本工作单所列：Design Workbench 注册、逐张目视冻结截图、VALIDATION 填真实读数。文件不相交。
**不轮询子代理；不并行起浏览器/dev server 与其抢占资源。** 完成通知到达后再执行下列步骤。

## A. Design Workbench 注册（Step 3，R15-4）

前置：子代理 `npm run build` 已证明 dist 可构建（dev server 可运行）。两工具现读 live：
`mcp__plugin_sites_qoder_sites__open_design_workbench` / `update_design_workbench`。

`open_design_workbench` 入参（schema 现读 mcp_get 确认）：
- `projectPath` = `D:/AIC智能体互联/code/yanban-studyhack`（站点目录，**非工作区父目录 D:/AIC智能体互联**）
- `name` = `研伴`
- `design` =
  ```json
  {
    "version": 1,
    "pages": [
      { "id": "home", "path": "/", "title": "研伴 · 课题跟踪工作台", "width": 1440, "height": 900 }
    ],
    "capabilities": ["appearance", "radius", "spacing", "typography", "motion"]
  }
  ```
  - 单页 SPA（main.tsx 渲染单个 `<App/>`，无路由）⇒ 只注册**首页一个 artboard**；七面是区块/对话框截图，不是独立路由页。
  - `path` 约定若被工具拒（local path vs URL path），按工具响应改 `index.html` 重试，不猜别名硬试。
  - 五 capabilities 全部 REAL（现读 `src/globals.css`）：appearance=--site-bg/fg/accent/surface/muted/border/danger；radius=--site-radius:14px；spacing=--site-space；typography=--site-type+--site-font；motion=--site-motion+prefers-reduced-motion。
  - `designStyle` 可选，无现成 id ⇒ 省略。
- **绝不手写 `.研伴.qoder.site`**（工具生成）。工具不发布、不另开浏览器标签。

浏览器 QA 用独立临时页面；结束后 `close_page` 并核结果，保留既有/用户要求保留的页。
`update_design_workbench(status:'completed')` **仅在关闭本任务临时页之后**；任一目视/注册失败 ⇒ `status:'failed'`。
**授权边界：** `completed` 只标记源码开发完成，**不发布**（工具描述明确）。发布属 sites-hosting（prepare_site/publish_site）= Task 16 逐项授权，**本任务绝不调用**。

## B. 逐张目视冻结截图（Step 4，R15-5；Global Constraint「代理目视截图」）

子代理 capture.mjs 落 `artifacts/<本轮 UTC>-e2e/capture/<viewport>-<face>.png` + `capture-manifest.json`。
**控制器亲自 Read 每一张**（两视口 1440×900 / 390×844 × 七面 = 14 张），逐张记：证明了什么 / 没证明什么 / 缺陷或无。

| 面 | 触发（R15-7 交互，非深链） | 目视判据 |
|---|---|---|
| 首屏 | 加载 `/` | 标题/品牌/模式徽章可见；无空白未绘制；示例/真实标识 |
| 文献库 | 定位 PaperLibrary 区块（先 seed 示例/检索） | 论文卡标题/摘要/DOI 无截断；状态控件可达；排除理由输入 |
| 矩阵 | 定位 ComparisonMatrix 区块 | 表头/单元格对齐；无证据格=`未知`（不伪造数字专名）；宽表在自身 scroll 容器内不撑破页 |
| 证据 | 点击矩阵单元格开 EvidenceDrawer | 抽屉逐字摘要原文 mark 高亮连续；非连续原文不得伪装证据 |
| 追新 | 定位 FollowUp 区块 | 只报相对已见集合的新论文；时间戳/来源可见 |
| 429 | suite 既有配额负控 route fixture | 诚实报错；缓存保留不冒充新结果；无隐藏重试 |
| 移动抽屉 | 390px 视口开抽屉 | 抽屉 max-width 适配；触控目标≥44px；焦点环可见 |

逐张查：文本截断 / 对比度 / 溢出 / 焦点环 / 空白未绘制 / 布局破裂。
**整页空白先证 DOM 有内容再记缺陷**（headless 绘制管线问题≠产品缺陷，rendered-artifact-visual-verification 纪律）。

### 移动横向溢出（390px 仪器下限）
像素仪器 `png_right_edge.py` 本机 headless Edge 最小可靠宽度 ~500px ⇒ **<500px 读数不可信**。
390px 溢出改用 **DOM 探针**：在真实 390 视口 `document.documentElement.scrollWidth > clientWidth`（及 body）量，写进结论。
正对照须在同一仪器开火且与被测物可区分；探针带量失真区。判读行明写「≥500px 可靠区间未测到溢出；<500px 用 DOM 探针量得 X / 或记未测」。
矩阵宽表本就在 `.matrix__scroll{overflow-x:auto}` 内（globals.css:147）⇒ 表内滚动≠页面溢出，探针须量 documentElement 而非表容器。

## C. VALIDATION.md 填真实读数（R15-6；控制器 owns，子代理不碰）

现读模板 116 行，填 `<...>` 为本轮真实值，**不重抄过期数字**：
- §1 一键验证骨架表：本轮 `npm run verify`（或 `npm run build && npm run test:e2e`）真实 overallRc + 每步 rc + 证据路径（`ls artifacts/` 找本轮 `*-verify/`、`*-e2e/`）。
- §2 构建指纹表：productName / APP_VERSION（现读 `functions/config.ts`，勿抄历史值）/ dist 清单 / 逐文件 SHA-256+字节 / 首屏 JS gzip + 总传输 gzip 对照预算（≤200 / ≤350 KiB）。
- §3 浏览器四面表：桌面/移动/控制台/截图目视四面，引本轮 `browser-evidence.json` + **冻结截图集 `artifacts/<本轮 UTC>-e2e/capture/`** + 逐张已 Read 标注；移动面引 DOM 探针读数。
- §6 归档：本轮证据目录 + 总体判定（overallRc + 四面 + 指纹）+ 已知限制逐条。
- 新增/更新一条完整浏览器回归命令口径：`npm run build && npm run test:e2e`。
- §4 公网 / §5 Deno·云·Secret·真实模型：保持 `未验证`（Task 16 授权范围），不粉饰。

## D. 已知陷阱（勿重蹈）
- **R15-7：** 旧研伴 `?page=<route>&dark=1` 深链假设对本研究版**无效**（无路由单页）。rendered-artifact-visual-verification 技能里那条深链备注指旧项目，勿据此驱动 capture/Workbench。
- `searchCalls` 是 URL 数组（用 `.length`），`compareCalls` 才是数字；求和 searchCalls 会拼接字符串。
- 负控植入须落在 run-all 真读的 evidence/断言输入路径，非树外副本；三跑（PASS→植入 FAILED→还原 PASS）各留判定行 + 真实 RC。

## E. 评审与冻结（子代理返回 + 控制器 Step 3/4 完成后）
- 评审包：`git diff --no-index <frozen task-14-head>/e2e/run-all.mjs <live>/e2e/run-all.mjs`（修改）+ `git diff --no-index /dev/null <live>/e2e/capture.mjs`（新建）+ 控制器产物（.研伴.qoder.site 由工具生成、VALIDATION.md 修改）。纯文件比较，EXACTLY TWO paths，无 repo 改动。
- 独立 task reviewer（read-only，no subagents）：VERDICT A spec + VERDICT B quality；输入 = brief + report + review package + Global Constraints verbatim。
- Approved（P1=0）⇒ 冻结 task-15-head（78 base + capture.mjs + .研伴.qoder.site = 80？现数为准）+ manifest + live/frozen 双验 RC=0 → 关闭台账 → #27 complete。
- **STOP at Task 16**：向用户提出逐项云授权请求。不标 goal complete（Task 16/17 依赖用户授权 + 真实学生）。

## F. §18 完成审计清单（现读 spec 500–517；最终完成判据，逐项须真实证据）

状态记号：✅已有真实证据 / 🔄Task 15 进行中补齐 / ⛔需用户授权或真实学生（Task 16/17，不可自主）。

1. ✅ 独立项目未改旧仓、未复制旧数据库/凭据（Task 1–14 冻结快照 + 白名单自检）。
2. 🔄 示例 30 秒 / 真实 3 分钟 / 复访差分三路径浏览器实测（QA 已走通；Task 15 冻结七面截图 + 五断言）。
3. 🔄 非未知矩阵格均有可点击连续摘要证据、负控会失败（Task 9 + Task 15 断言/负控）。
4. 🔄 刷新恢复 / 排除恢复 / 已见差分 / 导出一致性（Task 10 + Task 15 五断言）。
5. 🔄 移动 / 键盘 / 错误 / 降级视觉+功能验收（Task 11 + Task 15 控制器逐张 Read + DOM 探针）。
6. 🔄 类型/单元/契约/构建/资源/浏览器门全过（verify RC=0 + Task 15 回归）。
7. ⛔ Deno/云端 Function、公开访问、每日配额并发负控实测 → **Task 16**（本机无 Deno；云操作须授权）。
8. ⛔ 公开真实 AI 每日硬上限 + 服务商费用上限（否则该臂未公开）→ **Task 16**（费用上限由用户核实）。
9. 🔄→⛔ 两个 Skill 可发现可调用且实际执行 QA/发布：QA ✅（studyhack-qa 实调 PASS）；**发布流程 ⛔ Task 16**。
10. ⛔ Repo Wiki / 作品帖 / 截图 / Qoder 过程证据与当前版本一致 → **Task 17**（Wiki 仅建计划未生成；作品帖须发帖授权）。
11. ⛔ 5 名学生测试及处置记录 → **Task 17**（用户邀请真实学生）。
12. ⛔ 公网链接 + 论坛作品帖截止前提交 + 大学生认证由用户核实 → **Task 17**（发帖授权 + 用户核实认证）。
13. ⛔ 发布后至决赛未登录检查 + 冻结路演材料 → **Task 17**（发布后）。

**结论：13 项中 ≥6 项（7/8/10/11/12/13，及 9 的发布半）⛔ 需用户授权或真实学生 ⇒ goal 不可自主标 complete。** 自主 frontier = Task 15 关闭（补齐 2–6 + 9 的 QA 半）。

## G. §19 授权边界（现读 spec 518–528；下列每项操作前单独请求确认）
创建/改 Sites 云项目·Functions·数据库·Storage｜设置/换 Secret｜开 QCA 及 QODER_PAT｜任何公网发布·访问策略变更·线上写｜装 Deno 或系统级依赖｜git commit·push·论坛发帖·对外发送｜调旧线上研伴真实模型任务或改共享生产机。
本次批准仅覆盖：本地设计·独立工程·规则·Skill·脚本·测试·本地依赖安装。