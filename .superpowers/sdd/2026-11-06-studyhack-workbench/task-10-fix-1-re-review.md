# Task 10 Fix round 1 re-review（I1 + M1/M5，2026-11-07）

- 评审对象：`task-10-fix-1-review-package.diff`（base = `task-10-head/` 快照，target = 活树）+ 实施报告附录「## Fix round 1」
- 评审方式：逐行读 diff 全文；Read 活文件核对 hunk 上下文（src/lib/api.ts 全文、src/App.tsx reducer/effect/渲染段、e2e/follow-up.mjs 夹具与探针段、functions/core/diff.ts、src/components/FollowUp.tsx 只读）；从项目根跑 `sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-10-head.sha256` 实测越界面；读 RED/GREEN run.log、unit-tests.log、typecheck.log、dist-fingerprint.json 原件核对报告声称。未重跑任何测试套件（控制器已独立复跑全套）。

## Finding Verdicts

### I1. HTTP 200 + 零篇 + 全源失败的退化形态绕过完全失败原子性 — **ADDRESSED**

- 判定落在追新 effect（裁决 3 要求的位置）：`src/App.tsx:754–758` —— `outcome.kind === 'ok'` 分支（else 链隐含）内，`outcome.result.papers.length === 0 && LIVE_SOURCES.every(source => outcome.result.failedSources.includes(source))` → dispatch `followup/failure`（code `all_sources_failed`），不再进入 `followup/success`/`applyCheck`，`lastCheckedAt` 与 `seenKeys` 不被触碰（`followup/failure` reducer `src/App.tsx:591–595` 只动 followUp，原子性由既有代码保证）。
- 常量与文案按裁决 1/2 落地：`src/lib/api.ts:39` `LIVE_SOURCES = ['crossref','openalex','arxiv']`（不含 'sample'，未复用私有 SOURCES）；`:28–29` 联合成员；`:212` `SEARCH_ERROR_TEXT.all_sources_failed = '所有文献来源均未返回，无法确认是否有新文献'`。**STABLE_CODES 未增项**（`src/lib/api.ts:42–44` 原样四项），客户端合成码不会污染服务端信封白名单。
- 失败回执复用既有原子文案（`src/App.tsx:888`）+ role=alert（`src/App.tsx:969` → FollowUp.tsx:45，组件未动）。
- 边界正确：零篇 + 零失败（真无结果）仍走 success（场景 1 第三查正对照绿）；2-of-3 失败 + 零篇走 success + 诚实回执（场景 10）；`parseSearchResult` 对空 papers 的放行语义未动（api.ts:92–99），判定只在 effect 层。
- 覆盖测试：e2e 场景 9（`e2e/follow-up.mjs:656–715`）断言 alert 文案、原子回执、页面不含「检查完成：没有新文献。」、localStorage `lastCheckedAt`/`seenKeys` 与 seed 逐值相等、search 恰 1 次。RED 原件失败原因正是缺陷本身（`artifacts/2026-11-07-task-10-fix-1-red/run.log`：「receipt was: 检查完成：没有新文献。」），GREEN 12/12（`artifacts/2026-11-07-task-10-fix-1/run.log`）。缺陷形态已不存在。

### M1. 部分失败警告 reload 后丢失 — **ADDRESSED**

- `src/App.tsx:971`：`failedSources={fu.result?.failedSources ?? state.failedSources}`，与裁决 5 逐字一致。`state.failedSources` 在 init（`src/App.tsx:679`）、switch（:608）、delete（:640）均从 `project.lastCheckFailedSources` 恢复；`applyCheck` 持久化该字段（functions/core/diff.ts:26，未动）。空数组不是 nullish，会话内 `fu.result.failedSources=[]` 不会误回退。
- 合并风险（过期警告）由 M5 的 `search/success` 重置一并消除（见下）：检索成功同时写 `state.failedSources` 与 `project.lastCheckFailedSources`（src/App.tsx:377/387），回退值永远是最近一次成功更新的来源。
- 覆盖测试：场景 11（`e2e/follow-up.mjs:757–801`）断言 reload 后警告仍点名 arXiv + 「结果可能不完整」、时间戳不变、search 调用数不变（零重放）、fresh 列表不复活、持久化字段逐值相等；seedInit 只在空 store 时注入（:96–100），reload 不被夹具重置。RED 失败于「the persisted arXiv warning must survive a reload」，GREEN 通过。

### M5. 追新回执在新检索下仅靠排序侥幸存活 — **ADDRESSED**

- `src/App.tsx:388–391`：`search/success` 返回态追加 `followUp: { ...EMPTY_FOLLOWUP }`（EMPTY_FOLLOWUP = request:null/nextId:0/result:null/failure:null，:79），旧 fresh 列表与警告确定性作废，不再依赖 dispatch 顺序。
- 在途竞态闭合：followRequest 变 null → effect cleanup（src/App.tsx:764–767）置 `cancelled` 并 abort；迟到答案先被 cancelled 闸丢弃（:751），即使 dispatch 也被 reducer 的 `fu.request === null` 守卫拒收（:579/592）。nextId 归零后的 id 复用不构成串答：cancelled 闸是每 effect 闭包永久 true。`search/submit` 按裁决不清 followUp（检索失败时旧回执保留，语义正确——文库未被更新）。
- 覆盖测试：场景 12（`e2e/follow-up.mjs:805–846`）断言 FU_A 从追新区域消失、fresh count=0、status 回默认提示（与 src/App.tsx:886 逐字一致）、警告点名本次检索的 OpenAlex、search 恰 2 次且 q 参数分别为 A/B、`lastCheckFailedSources=['openalex']`。RED 失败于「the old FU_A fresh list must be invalidated」，GREEN 通过。

## New Breakage in the Fix Diff

- **Minor（非阻塞，绑定设计的固有残留）**：`src/App.tsx:971` 的回退在「检索成功(无失败) → 追新成功(部分失败) → 再次追新失败」的会话内序列下会短暂丢警告：`followup/success`（src/App.tsx:577–589，裁决 3 明令语义不变）只写 `project.lastCheckFailedSources`，不同步顶层 `state.failedSources`；第三次追新失败后 `fu.result=null`，回退读到的是旧检索的 `[]` 而非最近成功追新的 `['arxiv']`（reload 后由持久化字段恢复正确）。实现逐字执行裁决 5 的指定行，根因在未触碰的 reducer 字段同步，且相对 base（该状态下警告本来就全丢）是严格改善；不构成回归。建议 Task 11 或后续轮让 `followup/success` 同步 `state.failedSources`，本轮不阻塞。
- 控制器仪器修正（e2e/follow-up.mjs:296、:530、:694 的 `await sleep(300)`）：实测恰 3 处，各紧跟唯一的 390px `setViewportSize`（:294/:529/:693），位于既有 `expectUntilVisible`/断言之前；纯 settling 延时，未删改任何断言、未动场景逻辑。第三处落在新增场景 9 内。合规。
- 其余：无。白名单合规实测——`sha256sum -c task-10-head.sha256` 仅 `e2e/follow-up.mjs`、`src/App.tsx`、`src/lib/api.ts` 三项 FAILED，其余全 OK（FollowUp.tsx、functions/**、tests/**、其余 src/e2e 字节未动）。既有 8 场景除两处 sleep 外一字未动（diff 全文核对）。新场景全部同源 route mock，compare 回调 throw 负控，finish 的 blocked/pageerror/console/requestFailures 预算沿用。无新增网络面、无 Secret/原始上游错误暴露路径。

## Out-of-Scope Observations

- 顶部检索 status 行的部分来源提示（src/App.tsx:797–798）也读顶层 `state.failedSources`，与上述 Minor 同源：追新部分失败后该行不反映追新的失败来源。fix 未触碰该段，留待整库评审。
- 报告 §7 限制 2 如实声明：「在途追新 × 新检索」重叠窗口无专设 e2e 腿，靠机制推理 + 场景 7 abort 实测背书。本评审读码确认该机制闭合（cancelled 闸 + null-request 守卫），接受该限制。
- GREEN 套件 `mobile-390x844-follow-up.png` 的禁用按钮空白伪影：报告以像素探针 + 两次定向重拍排除产品缺陷，控制器已加 sleep(300) 仪器修正并复跑 12/12；原始捕获诚实保留。处理得当。

## 证据核对（报告声称 vs 原件）

- RED：`artifacts/2026-11-07-task-10-fix-1-red/run.log` 实测 8/12、FAIL 恰为场景 9–12、四条失败原文与报告 §2 逐字一致；既有 8 场景全 PASS。
- GREEN：`artifacts/2026-11-07-task-10-fix-1/run.log` 实测 12/12 PASS、7.9s。
- 单测：`unit-tests.log` 尾部实测「Test Files 13 passed (13) / Tests 167 passed (167)」，含 tests/app-reducer.test.ts 2 项。
- 类型：`typecheck.log` 为 `tsc --noEmit` 无错误输出。
- 指纹：`dist-fingerprint.json` 与报告 §4 表逐值一致（JS gzip 72426 B = 70.73 KiB ≤ 200；总 73.30 KiB ≤ 350；三件 SHA-256 相同）。
- 控制器独立复跑（build/follow-up×2/npm test/typecheck/matrix 11/11/library 9/10 唯一失败为已裁决的过时 R10-1）由控制器背书，本评审未重跑。

## Verdict

**Fix round: All findings addressed, no new Critical/Important breakage.** I1、M1、M5 全部 ADDRESSED；唯一新发现为 Minor 级绑定设计残留（会话内失败后警告回退值可能过期，reload 自愈），不阻塞。无开放发现。