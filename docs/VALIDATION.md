# 验收口径（VALIDATION）

本文件是**可复用验收模板**，不是一次已完成的验收报告。每轮验收复制本口径，把 `<...>` 填成本轮真实读数；旧指纹、旧数字不得替新构建背书。所有结论按 **实测 / 推断 / 未验证** 三分标注，无证据或证据非连续原文的格子一律写 `未知`。

项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库，禁止任何 git 命令）。配套规则现读：`.qoder/rules/delivery.md`、`.qoder/rules/product.md`。

---

## 0. 三分口径定义（每轮照此标注）

- **实测**：本轮亲自运行命令 / 打开真实构建产物 / 逐张 Read 截图得到的读数，必须附命令、退出码、原始输出路径或证据文件路径。
- **推断**：由实测读数或代码常量逻辑推导、但未在本轮直接观测的结论，必须写明推导依据与不确定点。
- **未验证**：本轮未执行、无权限执行或环境不具备的检查，必须如实列出原因（例如本机无 Deno、云操作属授权范围）。

> 判定纪律：HTTP 200、发布状态、"应该没问题"都**不是**功能通过。功能通过 = 真实构建产物的浏览器主流程走通 + 证据核对 + 截图目视。

---

## 1. 一键验证骨架（现读，不硬编退出码）

`npm run verify`（== `node scripts/verify.mjs`，Task 13 产物）按固定顺序执行：

`test → typecheck → build → checkDist → run-all`

- 每步用 `spawnSync` 取**真实退出码**（非管道尾部 rc），任一 `rc != 0` 立即停止。
- 写出 `artifacts/<UTC>-verify/manifest.json`（含 `overallRc`、每步 `{name, command, rc, durationMs}`、`e2e` 汇总）与每步 `test.log / typecheck.log / build.log / checkDist.log / run-all.log`。
- e2e（run-all）写出 `artifacts/<UTC>-e2e/<suite>/browser-evidence.json` 与 `artifacts/<UTC>-e2e/run-all-summary.json`；当前 suite 为 `library / matrix / follow-up / states / accessibility`（现读 `run-all-summary.json` 确认，勿凭记忆）。

**真实存在的路径示例（仅示范命名形态，其中数字属该轮，不得抄成本轮结论）：**
`artifacts/20261107T094450Z-verify/manifest.json`、`artifacts/20261107T094450Z-e2e/matrix/browser-evidence.json`。
本轮请 `ls artifacts/` 找到本轮生成的 `*-verify/` 与 `*-e2e/` 目录后引用。

| 步骤 | 本轮命令 | 本轮 rc（实测） | 证据文件 | 判定 |
|---|---|---|---|---|
| test | `node node_modules/vitest/vitest.mjs run` | `<本轮 rc>` | `artifacts/<本轮 UTC>-verify/test.log` | `<实测/推断/未验证>` |
| typecheck | `node node_modules/typescript/bin/tsc --noEmit` | `<本轮 rc>` | `artifacts/<本轮 UTC>-verify/typecheck.log` | `<...>` |
| build | `node scripts/build.mjs` | `<本轮 rc>` | `artifacts/<本轮 UTC>-verify/build.log` | `<...>` |
| checkDist | `node scripts/verify-dist.mjs` | `<本轮 rc>` | `artifacts/<本轮 UTC>-verify/checkDist.log` | `<...>` |
| run-all | `node e2e/run-all.mjs <e2eDir>` | `<本轮 rc>` | `artifacts/<本轮 UTC>-verify/run-all.log` | `<...>` |
| **overall** | `npm run verify` | `<本轮 overallRc>` | `artifacts/<本轮 UTC>-verify/manifest.json` | `<...>` |

---

## 2. 每轮构建指纹表（现读填，禁止硬编过期数字）

每轮构建都要重新采集；`productName`、`APP_VERSION`、`dist` 清单、SHA-256、字节大小逐项现读。首屏资源另记 gzip 大小。`APP_VERSION` 现读 `functions/config.ts`（勿抄本文历史值）。

采集方式：`build` 步骤产出真实 `dist/`；对每个产物计算 SHA-256 与字节数（例如 `sha256sum dist/<file>`、`wc -c dist/<file>`）；首屏 JS/总传输另测 gzip（例如 `gzip -c dist/<file> | wc -c`）。以本轮 `checkDist` / 构建证据为准。

| 项 | 本轮值（实测） | 证据来源 |
|---|---|---|
| productName | `<本轮 productName>` | `<构建产物 / package 现读>` |
| APP_VERSION | `<现读 functions/config.ts>` | `functions/config.ts` |
| dist 清单 | `<本轮 dist 文件列表>` | `artifacts/<本轮 UTC>-verify/build.log` + `ls dist/` |
| 每文件 SHA-256 | `<逐文件 SHA-256>` | `<本轮 sha256sum 输出路径>` |
| 每文件字节 | `<逐文件字节数>` | `<本轮 wc -c 输出>` |
| 首屏初始 JS gzip | `<本轮 gzip 字节>` | `<本轮 gzip 测量>` |
| 首屏总传输 gzip | `<本轮 gzip 字节>` | `<本轮 gzip 测量>` |

**预算口径（现读 `.qoder/rules` 与 brief Global Constraints 确认，不在此硬编为通过结论）：** 首屏初始 JS ≤ 200 KiB gzip、首屏总传输 ≤ 350 KiB gzip。本轮实测值 `<...>` 对照预算判定 `<实测 通过/不通过/未知>`。

---

## 3. 浏览器验收（真实构建产物，非仅存在性）

必须用**本地真实构建产物**做浏览器验收，覆盖以下四面，每面留证据：

| 验收面 | 覆盖要求 | 本轮证据（实测） | 判定 |
|---|---|---|---|
| 桌面尺寸 | 主流程在桌面视口走通 | `artifacts/<本轮 UTC>-e2e/<suite>/browser-evidence.json` + 截图路径 | `<...>` |
| 移动尺寸 | 移动视口无横向溢出、主流程走通 | `<本轮移动证据 / 截图>` | `<...>` |
| 控制台 | console 无未声明错误（`consoleMessages` / `declaredResourceErrors` 现读） | `<本轮 browser-evidence.json 字段>` | `<...>` |
| 截图目视 | **逐张 Read 截图**并目视核对布局/证据抽屉/未知格 | `<本轮截图文件清单，逐张标注已 Read>` | `<...>` |

**完整浏览器回归命令口径（可复用，非本轮数字）：** `npm run build && npm run test:e2e`（== `node scripts/build.mjs && node e2e/run-all.mjs`）在**一次** harness 内跑五 suite（library / matrix / follow-up / states / accessibility）+ 编排层五断言（刷新零重放 / 示例零模型 / 导出真解析 / console 无未解释错误 / 失败无隐藏重试）+ 冻结截图采集。任一 suite / 断言 / 采集 FAIL ⇒ `overallRc=1`。负控自证：把缺陷植回 run-all 真读的断言输入 ⇒ 对应断言 FAILED ⇒ 还原 PASS，三跑各留判定行与真实 RC。

**冻结七面截图集（可复用约定）：** `e2e/capture.mjs` 由同一 harness 调用，在真实 dist 上以**交互**（非深链；本研究版无路由）采集 1440×900 与 390×844 两视口 × 七面（首屏 / 文献库 / 矩阵 / 证据 / 追新 / 429 / 移动抽屉），落 `artifacts/<本轮 UTC>-e2e/capture/<viewport>-<face>.png` + `capture-manifest.json`（每图 path / viewport / face / 触发 / DOM 溢出探针）。**控制器亲自逐张 Read**；390px 横向溢出用 DOM `documentElement.scrollWidth > clientWidth` 探针（像素仪器本机下限 ~500px，<500px 读数不可信）；矩阵宽表在 `.matrix__scroll{overflow-x:auto}` 内滚动 ≠ 页面溢出。本轮填充报告写 `artifacts/<本轮 UTC>-<范围>/VALIDATION-round.md`（§6），本模板保持占位符不填过期数字。

三主流程验收对齐 `.qoder/rules/product.md`（详见 `docs/competition/rehearsal.md`）：
1. 30 秒打开示例并核对摘要证据（示例路径，明确标识；示例应零 compare 调用）。
2. 3 分钟真实检索 → 筛选 → 选 2–4 篇有摘要论文 → 比较 → 导出（真实路径，明确标识）。
3. 复访保留本地状态 + 手动追新只报相对已见集合的新论文。

> 矩阵中无证据 / 证据非连续原文 / 含伪造数字专名的单元格必须为 `未知`；核对时点开非未知单元格看逐字摘要原文抽屉。

---

## 4. 公网验收（仅授权后、未登录）

- 公网版本**只有在当次授权发布后**才验收；未授权则本节整体标 `未验证`，原因写"云发布属 Task 16 授权范围，本轮未执行"。
- 授权发布后，以**未登录浏览器**走真实主流程；HTTP 200 / 发布状态不能替代功能检查。
- 留证：未登录浏览器记录、截图（逐张 Read）、构建指纹与线上一致性核对。

| 项 | 本轮状态 | 证据 / 原因 |
|---|---|---|
| 是否已获发布授权 | `<未验证 / 已授权>` | `<授权记录或"属 Task 16，未执行">` |
| 未登录主流程 | `<未验证 / 实测>` | `<本轮线上证据路径>` |
| 线上指纹 vs 本地 dist | `<未验证 / 实测>` | `<SHA-256 比对>` |

---

## 5. 未执行 / 环境不具备的检查（如实列出，不粉饰）

| 检查 | 状态 | 原因（实测/推断依据） |
|---|---|---|
| Deno 运行时兼容性 | 未验证 | 本机无 Deno，未安装（Global Constraints：不安装 Deno）；云端兼容性验证保留至授权环境 |
| 云端 Edge Function 实跑 | 未验证 | 云资源 / Secret / 公开访问 / 发布属 Task 16 逐项授权范围，本轮未执行 |
| 数据库每日配额在线占用 | `<未验证 / 实测>` | `<在线 QuotaStore 属云端；本地以契约测试覆盖，现读 test 证据>` |
| 真实模型调用 | `<未验证 / 实测>` | 本轮是否执行真实比较；测试路径禁止调真实模型。真实比较口径见 `functions/config.ts`（`GLM_MODEL`、`DAILY_COMPARE_LIMIT` 现读） |

> 资源预算（现读确认，勿抄为结论）：真实比较最多 4 篇、64 KiB 请求体、每篇 6000 摘要字符、temperature 0、1800 output tokens、45 秒超时；公开真实比较默认每日 60 次，数据库占用失败必须 fail closed。常量现读 `functions/config.ts`。

---

## 6. 本轮验收归档

正式验收写入 `artifacts/<本轮 UTC>-<范围>/`，保存：实际命令、退出码、原始输出、构建指纹、浏览器记录、已目视截图、已知限制、未执行检查。**不得把旧证据复制成新一轮通过结论。**

- 本轮证据目录：`<artifacts/本轮 UTC-范围/>`
- 本轮总体判定：`<实测 通过 / 部分通过 / 未通过>`，依据 `<overallRc + 浏览器四面 + 指纹>`
- 已知限制：`<逐条列出未验证项与原因>`