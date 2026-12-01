# 路演排练模板（competition / rehearsal）

本文件是**可复用路演排练模板**＋**2026-11-30 当前亮点页滚动修复发布 backing**，不是已完成的人工演练记录。当前 action 已验资产身份、亮点页滚动及定义明确的完整公网主流程；历史 T15 完整业务运行另列为历史，不能冒充当前版验收。每次排练把 `<...>` 填成本轮真实读数与证据路径；无证据的格子写 `未知`，不编数字/排名。机器墙钟、agent Read 与用户人工秒表/逐帧 verdict 必须分开。

口径来源：`.qoder/rules/product.md`、`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md` 第 1 节、`docs/VALIDATION.md`。项目根：`D:/AIC智能体互联/code/yanban-studyhack/`。

---

## 当前亮点页滚动修复发布实证 backing（2026-11-30）

> **当前版本**：`APP_VERSION=0.2.1-roadshow`；入口 `/assets/index-Bi4MwXxQ.js`（432380 B，SHA `757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927`），action `d45b463b-9aeb-4f67-b8c1-4f94daac12cd`／publish operation `01a22baa-6fe7-77f5-8b2d-b985a0ab214b`；公网 `https://yanban-studyhack-4yv4jmtng37.qoder.zone/`。当前回执 `artifacts/20261130T155000Z-highlights/release-receipt.json`，公网指纹 `public-fingerprint.json` 证明入口与本地 dist 逐字节一致。
> **发布字节与预算**：首屏 JS 133167 B gzip、总 147892 B gzip，dist 21 文件。
> **发布前闸**：`artifacts/20261130T083804Z-verify/manifest.json` overallRc=0；949/949（86 文件）、216/216×22 suites、Deno 9/9、编排断言 5/5、capture 40。
> **当前公网验收范围**：完整主流程 `artifacts/cloud/20261130T090950Z/evidence.json` 与补验 `artifacts/cloud/20261130T091423Z/evidence.json` 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新增 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0。亮点页滚动专项 `artifacts/20261130T155000Z-highlights/result.json` 另证 8 sections、3/3 图、wheelDelta=344、返回可用、errors=[]；修复前 wheelDelta=0 的 RED 保留。
> **当前资产一致性**：`artifacts/20261130T155000Z-highlights/public-fingerprint.json` 证明当前线上入口与本地 dist 逐字节一致；业务结论以两份完整业务 evidence 的原始步骤、Function 回执和导出文件为准。
> **历史 T15 完整业务运行（非当前）**：action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`，入口 `/assets/index-BOz3e-sa.js`；`artifacts/20261129T114931Z-verify/manifest.json` 为 889/889（77 文件）、215/215×22 suites。`artifacts/cloud/20261129T125434Z/evidence.json` 与 `artifacts/cloud/20261129T132120Z/evidence.json` 的检索、比较、导出、刷新、追新读数均只属于 T15 历史运行，不得写成当前亮点页发布版成绩。
> **历史 T15 人工签收（仍不能代替当前版）**：`artifacts/20261129T125940Z-v5-t15-signoff/` 的 58 帧已由 agent 逐张 Read，58 项 `humanVerdict=pending_user_signoff`，freeze 业务门 BLOCKED；71 文件离线包也只属于 T15，且 Function 非发布时快照。历史人工 verdict 未闭，更不能替代当前版复验或签收。
> **当前版视觉/彩排/离线材料**：当前版的 58 帧签收材料、专门彩排/录像/离线包均未重出；当前公网验收为 5 张亮点页专项图＋8 张主流程＋4 张补验截图，均已逐张 Read。不得把 T15 58 帧或 71 文件包称为当前版材料或当前离线包；11-26 的 3/3、91.96 s 与 61 文件同样只作历史。
> **更早 pre-grip 画布发布（历史）**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`，入口 `/assets/index-DxsVdVew.js`；仅保留发布身份，不承载当前结论。
> **历史故障**：`artifacts/cloud/20261129T101700Z/evidence.json` 曾因 Function 缺 `bundle.eszip` 失败；`artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json` 与 T15 `20261129T125434Z` 回执属于历史恢复链。
> **Phase 0 / T14**：Phase 0 `artifacts/20261130T161018Z-model-diagnosis/` 为 PARTIAL 16/144、12 failed；`glm-4-flash` 已有成功，`glm-4-plus` 多轮 `upstream_rate_limited`，未完成两臂各两遍、不出主结论。T14 第二回退臂 `artifacts/prompt-evolve-20261130T121518Z/result.json` 为 COMPLETE：`glm-4-flash` 3 次比较，三变体均 5/8、fillRate=0.625、macroPrecision=1.000，winner=base、未采纳；无运行时 RSI。

| 主流程 | 当前发布证据 / 状态 | 历史 T15 完整业务运行证据（非当前） | 当前仍待执行 |
|---|---|---|---|
| 1 示例 30s | 当前主流程已公网复验：3 篇示例、8/12、未知 4、证据抽屉、示例写作稿导出 | `20261129T125434Z`：同路径历史 3 篇、8/12、未知 4；T15 本地 e2e sample zero-model PASS | 人工 30s 计时；当前版 58 帧签收未重出 |
| 2 真实检索→比较→导出 | 当前两轮均 12 篇、空摘要 1；4 篇比较 10/16、未知 6；真实 CSV/项目包未知格 6/6 | 主流程比较 5/16、未知 11；补验另一次比较 7/16、未知 9，真实 CSV/项目包 4 行、未知格 9/9 一致 | 人工 3min 计时；当前两轮与历史读数均不合并 |
| 3 复访 + 追新 | 主流程刷新恢复 12 篇、手动追新 0 新、3 并发 compare 3/3 HTTP 200；补验排除 1 篇后“新增 0 · 仍可见 12 · 已排除 1” | 主流程刷新恢复 12 篇、手动追新 0 新、3 并发 3/3；补验排除 1 篇后“新增 0 · 仍可见 12 · 已排除 1” | 人工计时；自动推送仍明确不实现 |

**横切读数**：当前亮点页滚动专项 8 sections、3/3 图、wheelDelta=344、返回可用、errors=[]，5 张截图逐张 Read；两份完整业务 evidence 均 console/request failure=0，13 张业务截图逐张 Read；public-fingerprint 证明当前入口与本地 dist 逐字节一致。移动端当前无新增公网证据，不把 T15 或本地历史 accessibility 结论改写成当前亮点页发布版实测。

**排练状态**：当前版资产身份、亮点页滚动与完整业务主流程/补验已通过；当前版专门机器彩排或录像尚未重出；人工口播秒表彩排×3、5 名学生邀测与离线回退仍待用户执行。引文探索当前真实样本 27 行已验；429 已完成源同版本地生产路由负控，但未耗尽公网配额，数据库故障路径仍未复验。

---

## 主流程 1：30 秒打开示例并核对摘要证据（示例路径）

目标：评委 30 秒内打开示例课题，看到比较矩阵，点开一个非 `未知` 单元格核对逐字摘要原文。

| 步 | 动作 | 预期 | 当前亮点页发布证据 / 状态 | 历史 T15 证据（非当前） |
|---|---|---|---|---|
| 1 | 打开示例课题 | 直接呈现冻结比较矩阵与“冻结示例”标识 | 当前主流程已公网复验 | 3 篇示例、8/12、未知 4 |
| 2 | 确认零真实 compare 调用 | 示例不调用真实模型 | 当前主流程 sample-flow 已核；真实调用仅后续真实路径 | sample-flow 与 T15 本地 e2e sample zero-model PASS |
| 3 | 点开一个非未知单元格 | 弹出逐字摘要证据抽屉 | 当前主流程 drawerHasAudit=true | 证据抽屉可打开，含“摘要级核对”边界 |
| 4 | 指认 `未知` 格 | 无证据格显示 `未知` | 当前主流程 8/12、未知 4 | 示例未知 4；T15 本地矩阵契约回归 PASS |

- 证据口径：当前 `artifacts/cloud/20261130T090950Z/evidence.json` 主流程与截图已证示例路径；T15 读数仅作历史对照。
- 默认四列：方法／数据／指标／局限（现读产品口径，最多两个自定义问题列）。
- 计时：`<本轮实测秒数>`；判定 `<实测达标/未达标/未知>`。
- 话术：“这是**示例课题**，矩阵来自冻结证据，不触发真实模型；点这一格可以看到摘要原文逐字依据，没有依据的格子我们标 `未知`。当前公网主流程已实测 3 篇、8/12、未知 4，历史 T15 读数只作对照。”

---

## 主流程 2：3 分钟真实检索 → 筛选 → 比较 → 导出（真实路径）

目标：评委 3 分钟内无需注册、无需 API Key，完成真实检索、比较与导出；不要把示例或历史轮成绩说成当前结果。

| 步 | 动作 | 预期 | 当前亮点页发布证据 / 状态 | 历史 T15 证据（非当前） |
|---|---|---|---|---|
| 1 | 真实检索关键词 | 返回真实论文，标来源与摘要可用性 | 当前两轮均 12 篇、空摘要 1；`status=full`、`data_integrity=complete`、`degraded=false` | 主流程 12 篇、空摘要 5、degraded/partial |
| 2 | 筛选 + 设状态 | 已读/收藏/已排除；排除写理由可恢复 | 当前补验已公网排除首篇并保存理由，追新未重现该标题；其他状态与恢复仅以本地 e2e 为证 | 补验已公网排除首篇并保存理由；其他状态与恢复仅以 T15 本地 e2e 为证 |
| 3 | 选 2–4 篇比较 | HTTP 200，未知格保持未知 | 当前两轮各 4 篇、10/16、未知 6 | 主流程 4 篇、5/16、未知 11；补验另一次 4 篇、7/16、未知 9 |
| 4 | 核对非未知格证据 | 每格可回点摘要连续原文 | 当前原始 Function 回执已重算：非未知格 evidence 均非空、未知格 evidence 为空；未逐格人工核验 | 历史真实比较回执含 evidence；未逐格人工核验 |
| 5 | 导出 | Markdown/CSV 可下载，保留人工写作边界 | 当前主流程示例写作稿 `humanBoundary=true`；补验下载真实矩阵 CSV 与项目包 JSON，4 行、未知格 6/6 | 主流程为示例写作稿；补验真实 CSV/项目包 4 行、未知格 9/9 |

- 证据口径：当前两轮 evidence 的步骤、Function 回执和真实导出文件均已核对；两条当前运行不合并，历史 T15 读数只作对照。
- 资源口径（现读产品常量）：每次比较 2–4 篇有摘要论文；真实比较最多 4 篇、64 KiB 请求体、每篇 6000 摘要字符、temperature 0、1800 output tokens、45 秒超时；公开真实比较默认每日 60 次，数据库占用失败 fail closed（`functions/config.ts`）。
- 计时：`<本轮实测秒数>`；判定 `<实测达标/未达标/未知>`。
- 话术：“这是产品设计的**真实检索**路径，无需注册、无需 API Key。当前两轮均返回 12 篇、空摘要 1、status=full、data_integrity=complete、degraded=false；真实比较均为 10/16、未知 6；真实 CSV 与项目包未知格 6/6。没有连续原文依据的格标未知，我们不为填格率补数字，也不把不同轮次拼接成结果。”

---

## 主流程 3：复访保留本地状态 + 手动追新

目标：刷新或再次打开后，论文状态、排除理由、矩阵、已见集合仍在；手动检查追新只报告相对已见集合的新论文。

| 步 | 动作 | 预期 | 当前亮点页发布证据 / 状态 | 历史 T15 证据（非当前） |
|---|---|---|---|---|
| 1 | 刷新 / 重开浏览器 | 恢复本机课题结果 | 当前主流程刷新后恢复 12 篇 | 主流程刷新后 12 篇；矩阵恢复由 T15 截图确认 |
| 2 | 切换 / 删除 / 清空课题 | 本地多课题管理正常，损坏/旧版本数据不被覆盖 | 当前公网未逐步验收；以本地 e2e 为证 | T15 本地 e2e 覆盖；当时公网未逐步验收 |
| 3 | 手动触发“检查新文献” | 仅用户主动触发，按 DOI/归一化标题差分 | 当前主流程手动追新完成，返回 0 新 | 主流程手动追新完成，返回 0 新 |
| 4 | 核对追新结果 | 只报相对已见集合的新论文，无自动推送 | 当前补验排除 1 篇后显示“新增 0 · 仍可见 12 · 已排除 1”，被排除标题未进入新文献列表 | 补验排除 1 篇后显示相同差分，被排除标题未进入新文献列表 |

- 证据口径：当前刷新、追新与排除后追新已公网复验；多课题切换/删除/清空仍只有本地 e2e，不冒充公网逐步验收。
- 持久化口径：论文状态与完整课题仅保存浏览器；数据库只保存每日配额槽。
- 话术：“刷新后状态设计上仍在本机，追新必须由用户主动点。当前已实测刷新恢复 12 篇、追新 0 新；排除 1 篇后显示‘新增 0 · 仍可见 12 · 已排除 1’，被排除标题未重现。人工计时仍未执行。”

---

## 未登录自测清单（每次排练必过）

- [x] 当前亮点页发布版全程未登录、未提供 API Key，并实际走通真实检索路径：`artifacts/cloud/20261130T090950Z/evidence.json`、`artifacts/cloud/20261130T091423Z/evidence.json`。
- [ ] 示例与真实路径明确标识，未把示例或历史 T15 结果说成当前实时结果。
- [ ] 三条主流程在当前版各自由人工计时并记录实测秒数与证据路径。
- [ ] 桌面＋移动视口走通；当前公网证据覆盖桌面亮点页与完整业务主流程，移动端仍待当前版实测。
- [x] 当前亮点页滚动专项 PASS、0 console error／0 request failure，5 张截图逐张 Read：`artifacts/20261130T155000Z-highlights/result.json`。
- [x] 当前完整主流程 8 图与补验 4 图逐张 Read，真实比较 10/16、未知 6，真实导出未知格 6/6，排除后追新增 0/已排除 1：`artifacts/cloud/20261130T090950Z/evidence.json`、`artifacts/cloud/20261130T091423Z/evidence.json`。
- [x] 当前发布前闸 overallRc=0：949/949（86 文件）、216/216×22 suites、Deno 9/9、断言 5/5、capture 40：`artifacts/20261130T083804Z-verify/manifest.json`。
- [ ] 历史 T15 58 帧签收 PDF（`artifacts/20261129T125940Z-v5-t15-signoff/signoff/visual-review-pending.pdf`）仍待用户复看；58 项全 pending、freeze BLOCKED，且不能代替当前版签收。
- [ ] 当前亮点页发布版 58 帧签收材料、专门彩排/录像/离线包重出并完成当前版人工 verdict；不得自动 approved。
- [x] 当前版非未知格原始回执 evidence 均非空、未知格 evidence 为空；无证据格为 `未知`；未逐格人工复核。
- [x] 用户侧三人认证、作者信息与论坛发帖已留痕；5 名学生邀测、人工彩排×3与离线回退仍未闭。
- [ ] 公网未执行项标 `未验证`，不拿 T15/B9/11-26/Bf/pre-grip 历史结果顶替。

本轮自测结论：`<通过/不通过>`，遗留项 `<逐条>`。

---

## 已知限制话术

| 限制 | 路演话术 | 依据 |
|---|---|---|
| 验收覆盖边界 | “当前亮点页发布版已验资产身份、亮点页滚动与完整公网主流程/补验：示例 8/12，真实检索 12 篇、空摘要 1、full/complete，真实比较 10/16、未知 6，真实导出未知格 6/6，引文探索 27 行，刷新/追新/排除后追新已验。429 源同版本地生产路由负控 PASS，但公网真实配额耗尽未验证。” | `artifacts/20261130T155000Z-highlights/result.json`；`artifacts/cloud/20261130T090950Z/evidence.json`；`artifacts/cloud/20261130T091423Z/evidence.json`；`artifacts/20261130T112300Z-429-negative-control/result.json` |
| 证据是摘要级 | “模型接收标题和摘要，但每格证据只认摘要里的逐字连续原文；标题只识别论文，不做全文解析。” | `.qoder/rules/product.md`、`functions/core/export.ts` |
| 填格率分运行陈述 | “当前冻结示例 8/12；当前两轮真实比较均为 10/16、未知 6，不合并。历史 T15 的 5/16、7/16 只作历史对照，也不是当前成绩。” | 当前 `artifacts/cloud/20261130T090950Z/evidence.json`、`artifacts/cloud/20261130T091423Z/evidence.json` |
| 单源失败会漏检 | “当前两轮真实检索均为 full/complete、degraded=false；但产品在单源失败时仍会披露降级，该源独有论文可能漏掉。不能把未来或历史的降级结果写成完整。” | 当前两份 cloud evidence 的 Function 回执；`functions/providers/search.ts` |
| 发布与验收边界 | “当前发布入口与本地 dist 逐字节一致；业务主流程另由原始步骤、Function 回执和真实导出文件验证，不用 published=true 代替功能通过。” | 当前 `public-fingerprint.json`、`release-receipt.json`、两份完整业务 evidence |
| 429 配额负控 | “当前源同版本地生产路由负控 PASS：基线 RC=0、植入 200 后 RC=1、原字节还原后 RC=0，源码 SHA 前后一致。未耗尽共享公网配额，不宣称公网真实配额耗尽已复验。” | `artifacts/20261130T112300Z-429-negative-control/result.json` |
| 当前版视觉材料 | “当前 18 张公网验收截图已逐张 Read：5 张亮点页＋8 张主流程＋4 张补验；58 帧签收材料未重出。历史 T15 58 帧虽由 agent 逐张 Read、PDF 58/58 校验通过，但人工 verdict 全 pending、freeze BLOCKED，不能自动 approved 或代替当前版。” | 当前 highlights evidence 与两份 cloud evidence；历史 `20261129T125940Z-v5-t15-signoff/` |
| 当前版彩排/录像/离线包 | “当前亮点页发布版专门彩排、录像与离线包未重出。T15 71 文件包是历史包，Function 非发布时快照，不能称为当前离线包；人工离线回退未执行。” | 历史 T15 signoff/roadshow-pack；11-26 材料亦只作历史 |
| 用户侧待办 | “三人认证、作者信息与论坛发帖已留痕；5 名学生、人工口播彩排×3与离线回退仍未闭。机器 Read 和 agent 自测不能代替人工验证。” | `docs/competition/user-actions-v5.md` |
| Phase 0 / T14 | “Phase 0 为 PARTIAL 16/144、12 failed，尚未跨足 3 个 UTC 日期，不出主结论。T14 第二回退臂 COMPLETE，三变体均 5/8、macroPrecision=1，winner=base、未采纳；两者都不是运行时 RSI。” | `artifacts/20261130T161018Z-model-diagnosis/summary.md`；`artifacts/prompt-evolve-20261130T121518Z/result.json` |

---

## Q&A 预案 14 问

> 以下功能解释以当前亮点页发布版的真实验收为界；历史读数均标明 T15 或更早轮次，不并入当前 action。

1. **为什么很多格是「未知」？** 摘要里找不到连续原文可核验依据就标未知，不编数字；这是设计。当前两轮真实比较均为 10/16、未知 6，原始回执中未知格 evidence 为空、非未知格 evidence 非空。指针：`.qoder/rules/product.md`、`functions/core/matrix.ts validateCell`。
2. **配额怎么防刷？** 服务端每日 60 fail-closed，数据库唯一 (day,slot) 约束；基线缺失记未知不记 0。当前源同版本地生产路由负控 PASS，但未耗尽公网配额；`[200,429,429]` 仅指历史 limit-2 负控。指针：`functions/platform/quota-store.ts`、`artifacts/20261130T112300Z-429-negative-control/result.json`。
3. **撤稿论文怎么处理？** 产品设计为 OpenAlex `is_retracted`→禁选＋红徽标＋导出列；Crossref 无字段标“未核验”。当前真实检索链路已复验，但本次样本未逐步覆盖撤稿分支。指针：`parsers.ts`、`papers-retract.json`。
4. **摘要回填免 key 是真的吗？** 当前两轮真实检索均返回 12 篇、空摘要 1、status=full、data_integrity=complete、degraded=false；这证明免 key 路径可运行。单源失败会降级而不是伪报完整的机制由测试与历史运行另行证明。指针：当前 `20261130T090950Z`、`20261130T091423Z` evidence.functionCalls。
5. **原创性？用了开源吗？** 机制级移植均注明出处与许可证，代码自研。指针：`docs/competition/oss-survey-20261113.md`。
6. **数据存在哪？** 课题/状态/排除理由仅浏览器 localStorage；数据库只存配额槽；不向浏览器返回 Secret。当前公网已验证刷新恢复 12 篇；多课题切换/删除/清空仍以本地 e2e 为证。指针：`src/lib/store.ts`、e2e 单条目断言。
7. **和裸模型差异？** 裸模型可能补数字/过度概括；研伴有逐格证据闸门、未知留空和本机可续状态。对照为构造示例；五名学生真人对照仍待用户执行。指针：`ContrastDemo`、历史 ReAct `findings.md`。
8. **成本多少？** 百炼 `glm-5.2-fast-preview`，双调用 worst-case ≤¥16.8/天（60 比较×≤2 call）；G1 历史两轮 A/B P1/P2/P3 PASS、flag on，P4 call2 增量未知。首调失败最多重试一次，单次比较硬上限仍 2 次。指针：历史 `COST-evidence.md`、G1 §6.1、T12 负控。
9. **局限有哪些？** 当前完整主流程与引文探索 27 行已验，429 源同版本地生产路由负控 PASS，但公网真实配额耗尽与数据库故障路径未验证；58 帧、专门彩排/录像/离线包未重出；历史 T15 58 帧人工签收仍 pending、freeze BLOCKED，不能自动 approved；5 名学生、人工彩排×3与离线回退未闭；Phase 0 仍 PARTIAL 16/144、12 failed，T14 第二回退臂已完成但未采纳，均无运行时 RSI。
10. **决赛后路线？** 全文/PDF、云同步、长综述明确不做；先深化证据与可用性。指针：`.qoder/rules/product.md`。
11. **团队分工？** 【待用户本人提供】，不代编。
12. **Qoder 怎么用的？** brainstorming→writing-plans→子代理 SDD（一实施一评审）→TDD RED/GREEN 分文件→浏览器 QA 与用户目视签收分开→Sites 逐项授权发布。当前亮点页发布版完整业务回执与历史 T15 签收分开。指针：`qoder-evidence.md`、历史 B3 红绿负控。
13. **能不能离线演示？** 当前亮点页发布版离线包未重出，不能把 T15 71 文件包称为当前离线包；该历史包 manifest 曾校验通过，但 Function 非发布时快照。冻结示例设计为零网络，当前版离线回退仍待人工执行；真实检索/比较需联网。
14. **现场网络挂了怎么办？** 优先展示当前公网验收截图（证明当前亮点页与完整主流程）或明确标注轮次的冻结示例；T15 业务截图、58 帧和 71 文件包只能作为历史备选并明确标注，Function 快照限制须披露。11-26 headed WebM 是历史真实操作录屏，无口播、无烧字幕 MP4；当前版录像未重出，人工 Plan B 回退未执行。

> 排练中任何未实测项，统一以“本轮未执行／尚未验证＋原因”陈述，不得用 HTTP 200、published:true、资产指纹 PASS 或历史轮成绩冒充当前功能通过。

---

## 历史轮次 backing（T15、pre-grip、11-26／Bf 及更早；全部非当前亮点页发布版成绩）

- **2026-11-29 T15 完整业务运行（历史）**：入口 `/assets/index-BOz3e-sa.js`，action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`；`artifacts/20261129T114931Z-verify/manifest.json` 为 889/889（77 文件）、215/215×22 suites、Deno 9/9、断言 5/5、capture 40，首屏/总 gzip 121800/134794 B，dist 18。`artifacts/cloud/20261129T125434Z/evidence.json`：示例 8/12、未知 4、证据抽屉、示例导出、真实检索 12 篇（空摘要 5、degraded/partial、OpenAlex 未返回）、4 篇真实比较 5/16、未知 11、刷新恢复 12 篇、手动追新 0 新、3 并发 3/3 HTTP 200。`artifacts/cloud/20261129T132120Z/evidence.json` 是另一次运行：真实检索 12 篇、4 篇比较 7/16、未知 9、真实 CSV/项目包 4 行与未知格 9/9 一致、排除后追新增 0/已排除 1；两轮不合并。`artifacts/20261129T125940Z-v5-t15-signoff/` 含 58 帧 pending JSON、58 页 PDF、freeze manifest、71 文件离线包；58 帧已由 agent 逐张 Read，人工 verdict 全 pending、freeze BLOCKED，Function 非发布时快照。历史人工签收未闭，也不能代替当前版。
- **更早 pre-grip 画布发布（历史）**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`，入口 `/assets/index-DxsVdVew.js`。仅作画布交互演进身份，不作为当前亮点页发布版验收或完整业务证据。
- **2026-11-29 D4 故障与恢复（历史）**：`artifacts/cloud/20261129T101700Z/evidence.json` 为 Function 缺 `bundle.eszip` 的失败轮；`artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json` 与 T15 `20261129T125434Z` 回执证明历史恢复。恢复轮真实检索 12 篇、degraded/partial，4 篇真实比较 5/16、未知 11，不冒充当前拖拽版全流程通过。
- **2026-11-29 B9（历史）**：入口 `/assets/index-B9PV6lrU.js`，action `259940b4-0242-4b72-a7e9-f8622ccaf49b`，publish operation `01a22690-047a-74f2-86f0-1ac594873326`；878/878、215/215×22、120977/133944 B gzip。`artifacts/cloud/20261129T091028Z/evidence.json` 的真实检索 12 篇、比较 5/16、3 并发只对应 B9，不是当前拖拽发布。
- **2026-11-26 发布**：入口 `/assets/index-CBIGiyax.js`，SHA `06863837d484422bd5b354be76e312a4b0f73f567271b12b75b6f00204ec77f6`；action `b7db14da-b99d-40f1-b86f-f646c40cb5cf`，publish operation `01a21491-2a8e-7250-bd29-509f73224244`。发布闸 762/762、工具后闸 769/769、e2e 160/160×14，105428/115668 B gzip。
- **2026-11-26 acceptance/彩排/录像**：`artifacts/cloud/20261125T211514Z-blank-abstract-release/acceptance.json` 14/14、零模型真实检索；`artifacts/20261125T212606Z-rehearsal/rehearsal.json` 3/3、14641/15030/15281 ms、比较均 5/8；`artifacts/demo-video-20261125T213141Z/` 91.96 s、6/8、导出 21142 B。三组分运行，不合并。
- **2026-11-26 52 帧/离线包**：`artifacts/20261125T213148Z-b16-final/` 为 acceptance 6＋capture 34＋post 12；frameSetSha256 `e8adbfae7c5e619b3bc622b03b6e4d9c459b97005b22a3423bbf5bc83129fd04`；PDF 7174916 B、52/52 页；`artifacts/roadshow-pack-20261125T214149Z/` 61 文件、8/8。只作历史。
- **Bf 身份与绿轮**：入口 `/assets/index-BfUIrr7C.js`，SHA `b3742445ffaa29abebce6acd1e3baa62286d1c44d256dcaab6e85171093ac97b`，323906 B；action `6a0350f4-15b5-4db9-98dc-0d12b59e16bf`，publish operation `01a20cd7-617e-77e9-9f1a-1d5c989c7716`。`artifacts/20261124T090923Z-verify/manifest.json`：672/672、Deno 9/9、e2e 113/113×12、capture 34，99714/108588 B gzip。
- **Bf 公网/53 帧/彩排/视频/离线包**：`artifacts/cloud/20261124T072100Z-v4-ui-acceptance/`、`artifacts/cloud/20261124T092300Z-visual-signoff/`、`artifacts/20261124T014534Z-rehearsal/`、`artifacts/demo-video-20261124T020050Z/`、`artifacts/roadshow-pack-20261124T092242Z/`；历史 PDF 54 页、9190182 B、SHA `2bf5727ca368f0f793724876901ec4cde3e98d9a10f0f7a49538eb7b291ed2f4`。不合并、不挑最好值。
- **更早轮次**：`20261123T194000Z-v5-final-acceptance/` 3/8、19320 B、quota 27；`20261123T100500Z-real-topic-react/` 2/8；`20261123T163328Z-v5-b3/freeze/` 均为历史。真实课题 4 张配图来自 `20261123T192700Z`、入口 `/assets/index-3VJX_0YR.js`、4/8，不是当前 acceptance。

---

## 亮点全景汇报段（评分对照·PPT 级，2026-11-30 增补）

> 目的：把项目全部优点"敲到好处"，按评分方向排进 3 分钟口播，做到无懈可击、全面领先。
>  master 参考：`artifacts/20261130T154500Z-strengths/strengths-scoring-audit.md`。每条优点附落点；不编数字、不虚构官方权重。
> 右栏工具落点：`src/components/ToolWorkspace.tsx:4-21`、`src/App.tsx:1869-1988`。

### 3 分钟口播 beat sheet（亮点显式化）

| 时间 | 口播要点 | 演示动作 | 评分方向 | 证据/落点 |
|---|---|---|---|---|
| 0:00–0:20 | 一句话定位：免安装 Web 课题跟踪工作台，"不只找到论文，更让课题接着走" | 打开公开站首屏 | 完整+30秒看懂 | 公开 URL；cloud 090950Z/091423Z |
| 0:20–0:50 | 示例 30s：冻结矩阵 8/12、未知 4；点格回点摘要原文 | 示例课题→点非未知格 | 可信/诚实 | sample-flow；diagnose.ts |
| 0:50–1:30 | 真实检索 12 篇→排除→4 篇比较 10/16/未知 6→CSV/项目包未知 6/6→复访追新 | 真实路径≤5步 | 完整/实用 | cloud 090950Z＋091423Z；export.ts |
| 1:30–2:00 | **右栏特色工具巡礼**：筛选计数/比较矩阵/追新/写作导航/科研助手/执行轨迹/看板/故事线/导图/对照/概览（11 板块，slim 图标条+单面板，键盘循环） | 依次点 rail 3–4 个代表面板 | 创新/效率/体验 | ToolWorkspace.tsx:28-39；App.tsx:1869-1988 |
| 2:00–2:20 | **效率创新**：专用阅读窗（点标题进#/read，字号/翻译/批注）、三栏拖拽调宽、独立导出中心、本地长期记忆、快捷键 | 点论文标题进阅读窗→返回 | 创新/效率 | ReadingView.tsx；shell-v4.css；store.ts |
| 2:20–2:40 | **诚实品牌**：引句命中≠语义蕴含；失败保留配额槽 fail-closed；透明页公开未知率不挑两头 | 打开 /#/evidence | 可信/差异化 | diagnose.ts unsupportedReason；handler.ts；TransparencyView |
| 2:40–3:00 | 工程过程：TDD 红绿+负控、子代理一实施一评审、verify 全绿、发布三方对账+未登录验收 | 指透明页闸门版本 | Qoder 过程分 | verify manifest；release-identity |

### 亮点×评分方向对照（汇报用）

- **文献整理与综述**（赛道鼓励）：比较矩阵＋证据 grounded 综述草稿（科研助手），逐句可回点原文。App.tsx:1941。
- **科研 Copilot**（赛道鼓励）：多轮导师对话＋前瞻方向（证据/推测二态）＋学习路径＋课题递进图。assistant/assistant-llm.ts。
- **多模态应用**（赛道鼓励）：本机图片预览/视觉解读（点击前披露）＋阅读窗翻译/批注。ReadingView.tsx。
- **Agent 工作流**（赛道鼓励）：检索→排除理由→比较→导出→复访追新闭环；追新仅手动、只报未见。App.tsx:1920。
- **效率/体验领先**：11 工具单面板＋键盘循环；阅读窗 100dvh 内滚；三栏拖拽（上限 1/3）；导出中心；本地单条目存储（UTF-8 字节预算）；44px 触达/axe 0 serious。
- **可信/诚实差异化**：未知强制、保守语义守卫、fail-closed 配额、透明页全表。
- **工程过程**：949 单测＋Deno 9/9＋e2e 216/216×22＋负控会红＋发布三方对账；取数 `artifacts/20261130T092907Z-verify/manifest.json`。

### 增补 Q&A（15–20，覆盖右栏与效率创新）

15. **右栏为什么是 slim 图标条＋单面板？** 降低认知负荷、避免多面板堆叠；键盘方向键/Home/End 循环聚焦，role=tablist 无障碍。ToolWorkspace.tsx:28-39。
16. **阅读窗和侧边画布有何不同？** 阅读窗是独立全屏路由 #/read，专注精读/翻译/批注，不展示评判卡来源行；固定 100dvh 内部滚动解决整页锁滚下不能下滚的问题。ReadingView.tsx；shell-v4.css。
17. **追新会不会推送骚扰？** 仅手动触发，按已见集合差分只报新论文；被排除标题不重现。App.tsx:1920；cloud 补验。
18. **导出会不会把未知洗成已知？** 不会；CSV/RIS/项目包复用 validateCell，未知格保持未知。export.ts。
19. **本地存储会不会爆/串课题？** 单条目 localStorage＋UTF-8 字节预算（TextEncoder），超限警示；多课题隔离。store.ts。
20. **效率提升有真人证据吗？** 5 名学生邀测待用户回收；当前不编造 usability 数字。usability-study-kit.md。

> 口播纪律：任何未实测项说"本轮未执行/尚未验证＋原因"；右栏工具与效率创新均为已实现并有本地/公网证据的功能，可现场演示；usability 真人数字未回收前不报。

### 增补 Q&A（21–23，证据可信度与无障碍）

21. **你们怎么确定截图证据不是假绿？** 现在的答案是"三层"，不是一句"我们等了动画"。① 所有证据帧（含新接入的 20 处元素级截图）必须过同一个仪器：入场落定 ＋ 全局无 running 动画/过渡（装饰类按**具名白名单**豁免，只有骨架 `sk-pulse`）＋ 被断言元素按**主体覆盖率 ≥0.9** 进画且 opacity=1 ＋ 快门前一帧再采样一次；② 仪器会自报看不见动效的情况——页面若被 `prefers-reduced-motion` 或 `--site-motion:0` 关掉动效，该帧直接拒拍（除非显式声明 `staticByDesign`），run-all 汇总 `inertFrames`，冻结门遇到非零直接不通过；③ 承重性用开关证：`YANBAN_CAPTURE_NO_SETTLE=1` 下 18 个使用仪器的 suite 有 16 个变红且全部归因到动画签名（旧口径只有 6 个 suite 被跑过）。这轮改造本身是被对抗评审查出两个洞才补齐的：发布帧以前是"动画全关"下拍的（判据恒真），静态门以前按字面 token 匹配（20 个真实裸截图站点零命中）。
22. **无障碍只跑 axe 够吗？** 不够。axe 不测焦点圈定与可见焦点环：我们实测到隐私弹窗打开后按 Tab，焦点跑到背景按钮上（`focusVisible:false`、`outlineStyle:none`），已在产品侧给 alertdialog 加 Tab/Shift+Tab 焦点圈定，并补键盘路径帧（「确认发送并比较」有 3px 可见描边）。axe 0 serious/critical 与这条是互补证据，不是同一件事。
23. **这条修复上线了吗？** 没有。线上仍是已提交构建（入口 `index-Bi4MwXxQ.js`，作品帖正文也写着这个哈希），修复在本地全量验证并留痕；是否在初筛修改意见窗（12-01–07）一并重发由队长决定，我们不擅自改动评委正在看的交付物。
# 路演排练模板（competition / rehearsal）

本文件是**可复用路演排练模板**＋**2026-11-30 当前亮点页滚动修复发布 backing**，不是已完成的人工演练记录。当前 action 已验资产身份、亮点页滚动及定义明确的完整公网主流程；历史 T15 完整业务运行另列为历史，不能冒充当前版验收。每次排练把 `<...>` 填成本轮真实读数与证据路径；无证据的格子写 `未知`，不编数字/排名。机器墙钟、agent Read 与用户人工秒表/逐帧 verdict 必须分开。

口径来源：`.qoder/rules/product.md`、`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md` 第 1 节、`docs/VALIDATION.md`。项目根：`D:/AIC智能体互联/code/yanban-studyhack/`。

---

## 当前亮点页滚动修复发布实证 backing（2026-11-30）

> **当前版本**：`APP_VERSION=0.2.1-roadshow`；入口 `/assets/index-Bi4MwXxQ.js`（432380 B，SHA `757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927`），action `d45b463b-9aeb-4f67-b8c1-4f94daac12cd`／publish operation `01a22baa-6fe7-77f5-8b2d-b985a0ab214b`；公网 `https://yanban-studyhack-4yv4jmtng37.qoder.zone/`。当前回执 `artifacts/20261130T155000Z-highlights/release-receipt.json`，公网指纹 `public-fingerprint.json` 证明入口与本地 dist 逐字节一致。
> **发布字节与预算**：首屏 JS 133167 B gzip、总 147892 B gzip，dist 21 文件。
> **发布前闸**：`artifacts/20261130T083804Z-verify/manifest.json` overallRc=0；949/949（86 文件）、216/216×22 suites、Deno 9/9、编排断言 5/5、capture 40。
> **当前公网验收范围**：完整主流程 `artifacts/cloud/20261130T090950Z/evidence.json` 与补验 `artifacts/cloud/20261130T091423Z/evidence.json` 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新增 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0。亮点页滚动专项 `artifacts/20261130T155000Z-highlights/result.json` 另证 8 sections、3/3 图、wheelDelta=344、返回可用、errors=[]；修复前 wheelDelta=0 的 RED 保留。
> **当前资产一致性**：`artifacts/20261130T155000Z-highlights/public-fingerprint.json` 证明当前线上入口与本地 dist 逐字节一致；业务结论以两份完整业务 evidence 的原始步骤、Function 回执和导出文件为准。
> **历史 T15 完整业务运行（非当前）**：action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`，入口 `/assets/index-BOz3e-sa.js`；`artifacts/20261129T114931Z-verify/manifest.json` 为 889/889（77 文件）、215/215×22 suites。`artifacts/cloud/20261129T125434Z/evidence.json` 与 `artifacts/cloud/20261129T132120Z/evidence.json` 的检索、比较、导出、刷新、追新读数均只属于 T15 历史运行，不得写成当前亮点页发布版成绩。
> **历史 T15 人工签收（仍不能代替当前版）**：`artifacts/20261129T125940Z-v5-t15-signoff/` 的 58 帧已由 agent 逐张 Read，58 项 `humanVerdict=pending_user_signoff`，freeze 业务门 BLOCKED；71 文件离线包也只属于 T15，且 Function 非发布时快照。历史人工 verdict 未闭，更不能替代当前版复验或签收。
> **当前版视觉/彩排/离线材料**：当前版的 58 帧签收材料、专门彩排/录像/离线包均未重出；当前公网验收为 5 张亮点页专项图＋8 张主流程＋4 张补验截图，均已逐张 Read。不得把 T15 58 帧或 71 文件包称为当前版材料或当前离线包；11-26 的 3/3、91.96 s 与 61 文件同样只作历史。
> **更早 pre-grip 画布发布（历史）**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`，入口 `/assets/index-DxsVdVew.js`；仅保留发布身份，不承载当前结论。
> **历史故障**：`artifacts/cloud/20261129T101700Z/evidence.json` 曾因 Function 缺 `bundle.eszip` 失败；`artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json` 与 T15 `20261129T125434Z` 回执属于历史恢复链。
> **Phase 0 / T14**：Phase 0 `artifacts/20261130T161018Z-model-diagnosis/` 为 PARTIAL 16/144、12 failed；`glm-4-flash` 已有成功，`glm-4-plus` 多轮 `upstream_rate_limited`，未完成两臂各两遍、不出主结论。T14 第二回退臂 `artifacts/prompt-evolve-20261130T121518Z/result.json` 为 COMPLETE：`glm-4-flash` 3 次比较，三变体均 5/8、fillRate=0.625、macroPrecision=1.000，winner=base、未采纳；无运行时 RSI。

| 主流程 | 当前发布证据 / 状态 | 历史 T15 完整业务运行证据（非当前） | 当前仍待执行 |
|---|---|---|---|
| 1 示例 30s | 当前主流程已公网复验：3 篇示例、8/12、未知 4、证据抽屉、示例写作稿导出 | `20261129T125434Z`：同路径历史 3 篇、8/12、未知 4；T15 本地 e2e sample zero-model PASS | 人工 30s 计时；当前版 58 帧签收未重出 |
| 2 真实检索→比较→导出 | 当前两轮均 12 篇、空摘要 1；4 篇比较 10/16、未知 6；真实 CSV/项目包未知格 6/6 | 主流程比较 5/16、未知 11；补验另一次比较 7/16、未知 9，真实 CSV/项目包 4 行、未知格 9/9 一致 | 人工 3min 计时；当前两轮与历史读数均不合并 |
| 3 复访 + 追新 | 主流程刷新恢复 12 篇、手动追新 0 新、3 并发 compare 3/3 HTTP 200；补验排除 1 篇后“新增 0 · 仍可见 12 · 已排除 1” | 主流程刷新恢复 12 篇、手动追新 0 新、3 并发 3/3；补验排除 1 篇后“新增 0 · 仍可见 12 · 已排除 1” | 人工计时；自动推送仍明确不实现 |

**横切读数**：当前亮点页滚动专项 8 sections、3/3 图、wheelDelta=344、返回可用、errors=[]，5 张截图逐张 Read；两份完整业务 evidence 均 console/request failure=0，13 张业务截图逐张 Read；public-fingerprint 证明当前入口与本地 dist 逐字节一致。移动端当前无新增公网证据，不把 T15 或本地历史 accessibility 结论改写成当前亮点页发布版实测。

**排练状态**：当前版资产身份、亮点页滚动与完整业务主流程/补验已通过；当前版专门机器彩排或录像尚未重出；人工口播秒表彩排×3、5 名学生邀测与离线回退仍待用户执行。引文探索当前真实样本 27 行已验；429 已完成源同版本地生产路由负控，但未耗尽公网配额，数据库故障路径仍未复验。

---

## 主流程 1：30 秒打开示例并核对摘要证据（示例路径）

目标：评委 30 秒内打开示例课题，看到比较矩阵，点开一个非 `未知` 单元格核对逐字摘要原文。

| 步 | 动作 | 预期 | 当前亮点页发布证据 / 状态 | 历史 T15 证据（非当前） |
|---|---|---|---|---|
| 1 | 打开示例课题 | 直接呈现冻结比较矩阵与“冻结示例”标识 | 当前主流程已公网复验 | 3 篇示例、8/12、未知 4 |
| 2 | 确认零真实 compare 调用 | 示例不调用真实模型 | 当前主流程 sample-flow 已核；真实调用仅后续真实路径 | sample-flow 与 T15 本地 e2e sample zero-model PASS |
| 3 | 点开一个非未知单元格 | 弹出逐字摘要证据抽屉 | 当前主流程 drawerHasAudit=true | 证据抽屉可打开，含“摘要级核对”边界 |
| 4 | 指认 `未知` 格 | 无证据格显示 `未知` | 当前主流程 8/12、未知 4 | 示例未知 4；T15 本地矩阵契约回归 PASS |

- 证据口径：当前 `artifacts/cloud/20261130T090950Z/evidence.json` 主流程与截图已证示例路径；T15 读数仅作历史对照。
- 默认四列：方法／数据／指标／局限（现读产品口径，最多两个自定义问题列）。
- 计时：`<本轮实测秒数>`；判定 `<实测达标/未达标/未知>`。
- 话术：“这是**示例课题**，矩阵来自冻结证据，不触发真实模型；点这一格可以看到摘要原文逐字依据，没有依据的格子我们标 `未知`。当前公网主流程已实测 3 篇、8/12、未知 4，历史 T15 读数只作对照。”

---

## 主流程 2：3 分钟真实检索 → 筛选 → 比较 → 导出（真实路径）

目标：评委 3 分钟内无需注册、无需 API Key，完成真实检索、比较与导出；不要把示例或历史轮成绩说成当前结果。

| 步 | 动作 | 预期 | 当前亮点页发布证据 / 状态 | 历史 T15 证据（非当前） |
|---|---|---|---|---|
| 1 | 真实检索关键词 | 返回真实论文，标来源与摘要可用性 | 当前两轮均 12 篇、空摘要 1；`status=full`、`data_integrity=complete`、`degraded=false` | 主流程 12 篇、空摘要 5、degraded/partial |
| 2 | 筛选 + 设状态 | 已读/收藏/已排除；排除写理由可恢复 | 当前补验已公网排除首篇并保存理由，追新未重现该标题；其他状态与恢复仅以本地 e2e 为证 | 补验已公网排除首篇并保存理由；其他状态与恢复仅以 T15 本地 e2e 为证 |
| 3 | 选 2–4 篇比较 | HTTP 200，未知格保持未知 | 当前两轮各 4 篇、10/16、未知 6 | 主流程 4 篇、5/16、未知 11；补验另一次 4 篇、7/16、未知 9 |
| 4 | 核对非未知格证据 | 每格可回点摘要连续原文 | 当前原始 Function 回执已重算：非未知格 evidence 均非空、未知格 evidence 为空；未逐格人工核验 | 历史真实比较回执含 evidence；未逐格人工核验 |
| 5 | 导出 | Markdown/CSV 可下载，保留人工写作边界 | 当前主流程示例写作稿 `humanBoundary=true`；补验下载真实矩阵 CSV 与项目包 JSON，4 行、未知格 6/6 | 主流程为示例写作稿；补验真实 CSV/项目包 4 行、未知格 9/9 |

- 证据口径：当前两轮 evidence 的步骤、Function 回执和真实导出文件均已核对；两条当前运行不合并，历史 T15 读数只作对照。
- 资源口径（现读产品常量）：每次比较 2–4 篇有摘要论文；真实比较最多 4 篇、64 KiB 请求体、每篇 6000 摘要字符、temperature 0、1800 output tokens、45 秒超时；公开真实比较默认每日 60 次，数据库占用失败 fail closed（`functions/config.ts`）。
- 计时：`<本轮实测秒数>`；判定 `<实测达标/未达标/未知>`。
- 话术：“这是产品设计的**真实检索**路径，无需注册、无需 API Key。当前两轮均返回 12 篇、空摘要 1、status=full、data_integrity=complete、degraded=false；真实比较均为 10/16、未知 6；真实 CSV 与项目包未知格 6/6。没有连续原文依据的格标未知，我们不为填格率补数字，也不把不同轮次拼接成结果。”

---

## 主流程 3：复访保留本地状态 + 手动追新

目标：刷新或再次打开后，论文状态、排除理由、矩阵、已见集合仍在；手动检查追新只报告相对已见集合的新论文。

| 步 | 动作 | 预期 | 当前亮点页发布证据 / 状态 | 历史 T15 证据（非当前） |
|---|---|---|---|---|
| 1 | 刷新 / 重开浏览器 | 恢复本机课题结果 | 当前主流程刷新后恢复 12 篇 | 主流程刷新后 12 篇；矩阵恢复由 T15 截图确认 |
| 2 | 切换 / 删除 / 清空课题 | 本地多课题管理正常，损坏/旧版本数据不被覆盖 | 当前公网未逐步验收；以本地 e2e 为证 | T15 本地 e2e 覆盖；当时公网未逐步验收 |
| 3 | 手动触发“检查新文献” | 仅用户主动触发，按 DOI/归一化标题差分 | 当前主流程手动追新完成，返回 0 新 | 主流程手动追新完成，返回 0 新 |
| 4 | 核对追新结果 | 只报相对已见集合的新论文，无自动推送 | 当前补验排除 1 篇后显示“新增 0 · 仍可见 12 · 已排除 1”，被排除标题未进入新文献列表 | 补验排除 1 篇后显示相同差分，被排除标题未进入新文献列表 |

- 证据口径：当前刷新、追新与排除后追新已公网复验；多课题切换/删除/清空仍只有本地 e2e，不冒充公网逐步验收。
- 持久化口径：论文状态与完整课题仅保存浏览器；数据库只保存每日配额槽。
- 话术：“刷新后状态设计上仍在本机，追新必须由用户主动点。当前已实测刷新恢复 12 篇、追新 0 新；排除 1 篇后显示‘新增 0 · 仍可见 12 · 已排除 1’，被排除标题未重现。人工计时仍未执行。”

---

## 未登录自测清单（每次排练必过）

- [x] 当前亮点页发布版全程未登录、未提供 API Key，并实际走通真实检索路径：`artifacts/cloud/20261130T090950Z/evidence.json`、`artifacts/cloud/20261130T091423Z/evidence.json`。
- [ ] 示例与真实路径明确标识，未把示例或历史 T15 结果说成当前实时结果。
- [ ] 三条主流程在当前版各自由人工计时并记录实测秒数与证据路径。
- [ ] 桌面＋移动视口走通；当前公网证据覆盖桌面亮点页与完整业务主流程，移动端仍待当前版实测。
- [x] 当前亮点页滚动专项 PASS、0 console error／0 request failure，5 张截图逐张 Read：`artifacts/20261130T155000Z-highlights/result.json`。
- [x] 当前完整主流程 8 图与补验 4 图逐张 Read，真实比较 10/16、未知 6，真实导出未知格 6/6，排除后追新增 0/已排除 1：`artifacts/cloud/20261130T090950Z/evidence.json`、`artifacts/cloud/20261130T091423Z/evidence.json`。
- [x] 当前发布前闸 overallRc=0：949/949（86 文件）、216/216×22 suites、Deno 9/9、断言 5/5、capture 40：`artifacts/20261130T083804Z-verify/manifest.json`。
- [ ] 历史 T15 58 帧签收 PDF（`artifacts/20261129T125940Z-v5-t15-signoff/signoff/visual-review-pending.pdf`）仍待用户复看；58 项全 pending、freeze BLOCKED，且不能代替当前版签收。
- [ ] 当前亮点页发布版 58 帧签收材料、专门彩排/录像/离线包重出并完成当前版人工 verdict；不得自动 approved。
- [x] 当前版非未知格原始回执 evidence 均非空、未知格 evidence 为空；无证据格为 `未知`；未逐格人工复核。
- [x] 用户侧三人认证、作者信息与论坛发帖已留痕；5 名学生邀测、人工彩排×3与离线回退仍未闭。
- [ ] 公网未执行项标 `未验证`，不拿 T15/B9/11-26/Bf/pre-grip 历史结果顶替。

本轮自测结论：`<通过/不通过>`，遗留项 `<逐条>`。

---

## 已知限制话术

| 限制 | 路演话术 | 依据 |
|---|---|---|
| 验收覆盖边界 | “当前亮点页发布版已验资产身份、亮点页滚动与完整公网主流程/补验：示例 8/12，真实检索 12 篇、空摘要 1、full/complete，真实比较 10/16、未知 6，真实导出未知格 6/6，引文探索 27 行，刷新/追新/排除后追新已验。429 源同版本地生产路由负控 PASS，但公网真实配额耗尽未验证。” | `artifacts/20261130T155000Z-highlights/result.json`；`artifacts/cloud/20261130T090950Z/evidence.json`；`artifacts/cloud/20261130T091423Z/evidence.json`；`artifacts/20261130T112300Z-429-negative-control/result.json` |
| 证据是摘要级 | “模型接收标题和摘要，但每格证据只认摘要里的逐字连续原文；标题只识别论文，不做全文解析。” | `.qoder/rules/product.md`、`functions/core/export.ts` |
| 填格率分运行陈述 | “当前冻结示例 8/12；当前两轮真实比较均为 10/16、未知 6，不合并。历史 T15 的 5/16、7/16 只作历史对照，也不是当前成绩。” | 当前 `artifacts/cloud/20261130T090950Z/evidence.json`、`artifacts/cloud/20261130T091423Z/evidence.json` |
| 单源失败会漏检 | “当前两轮真实检索均为 full/complete、degraded=false；但产品在单源失败时仍会披露降级，该源独有论文可能漏掉。不能把未来或历史的降级结果写成完整。” | 当前两份 cloud evidence 的 Function 回执；`functions/providers/search.ts` |
| 发布与验收边界 | “当前发布入口与本地 dist 逐字节一致；业务主流程另由原始步骤、Function 回执和真实导出文件验证，不用 published=true 代替功能通过。” | 当前 `public-fingerprint.json`、`release-receipt.json`、两份完整业务 evidence |
| 429 配额负控 | “当前源同版本地生产路由负控 PASS：基线 RC=0、植入 200 后 RC=1、原字节还原后 RC=0，源码 SHA 前后一致。未耗尽共享公网配额，不宣称公网真实配额耗尽已复验。” | `artifacts/20261130T112300Z-429-negative-control/result.json` |
| 当前版视觉材料 | “当前 18 张公网验收截图已逐张 Read：5 张亮点页＋8 张主流程＋4 张补验；58 帧签收材料未重出。历史 T15 58 帧虽由 agent 逐张 Read、PDF 58/58 校验通过，但人工 verdict 全 pending、freeze BLOCKED，不能自动 approved 或代替当前版。” | 当前 highlights evidence 与两份 cloud evidence；历史 `20261129T125940Z-v5-t15-signoff/` |
| 当前版彩排/录像/离线包 | “当前亮点页发布版专门彩排、录像与离线包未重出。T15 71 文件包是历史包，Function 非发布时快照，不能称为当前离线包；人工离线回退未执行。” | 历史 T15 signoff/roadshow-pack；11-26 材料亦只作历史 |
| 用户侧待办 | “三人认证、作者信息与论坛发帖已留痕；5 名学生、人工口播彩排×3与离线回退仍未闭。机器 Read 和 agent 自测不能代替人工验证。” | `docs/competition/user-actions-v5.md` |
| Phase 0 / T14 | “Phase 0 为 PARTIAL 16/144、12 failed，尚未跨足 3 个 UTC 日期，不出主结论。T14 第二回退臂 COMPLETE，三变体均 5/8、macroPrecision=1，winner=base、未采纳；两者都不是运行时 RSI。” | `artifacts/20261130T161018Z-model-diagnosis/summary.md`；`artifacts/prompt-evolve-20261130T121518Z/result.json` |

---

## Q&A 预案 14 问

> 以下功能解释以当前亮点页发布版的真实验收为界；历史读数均标明 T15 或更早轮次，不并入当前 action。

1. **为什么很多格是「未知」？** 摘要里找不到连续原文可核验依据就标未知，不编数字；这是设计。当前两轮真实比较均为 10/16、未知 6，原始回执中未知格 evidence 为空、非未知格 evidence 非空。指针：`.qoder/rules/product.md`、`functions/core/matrix.ts validateCell`。
2. **配额怎么防刷？** 服务端每日 60 fail-closed，数据库唯一 (day,slot) 约束；基线缺失记未知不记 0。当前源同版本地生产路由负控 PASS，但未耗尽公网配额；`[200,429,429]` 仅指历史 limit-2 负控。指针：`functions/platform/quota-store.ts`、`artifacts/20261130T112300Z-429-negative-control/result.json`。
3. **撤稿论文怎么处理？** 产品设计为 OpenAlex `is_retracted`→禁选＋红徽标＋导出列；Crossref 无字段标“未核验”。当前真实检索链路已复验，但本次样本未逐步覆盖撤稿分支。指针：`parsers.ts`、`papers-retract.json`。
4. **摘要回填免 key 是真的吗？** 当前两轮真实检索均返回 12 篇、空摘要 1、status=full、data_integrity=complete、degraded=false；这证明免 key 路径可运行。单源失败会降级而不是伪报完整的机制由测试与历史运行另行证明。指针：当前 `20261130T090950Z`、`20261130T091423Z` evidence.functionCalls。
5. **原创性？用了开源吗？** 机制级移植均注明出处与许可证，代码自研。指针：`docs/competition/oss-survey-20261113.md`。
6. **数据存在哪？** 课题/状态/排除理由仅浏览器 localStorage；数据库只存配额槽；不向浏览器返回 Secret。当前公网已验证刷新恢复 12 篇；多课题切换/删除/清空仍以本地 e2e 为证。指针：`src/lib/store.ts`、e2e 单条目断言。
7. **和裸模型差异？** 裸模型可能补数字/过度概括；研伴有逐格证据闸门、未知留空和本机可续状态。对照为构造示例；五名学生真人对照仍待用户执行。指针：`ContrastDemo`、历史 ReAct `findings.md`。
8. **成本多少？** 百炼 `glm-5.2-fast-preview`，双调用 worst-case ≤¥16.8/天（60 比较×≤2 call）；G1 历史两轮 A/B P1/P2/P3 PASS、flag on，P4 call2 增量未知。首调失败最多重试一次，单次比较硬上限仍 2 次。指针：历史 `COST-evidence.md`、G1 §6.1、T12 负控。
9. **局限有哪些？** 当前完整主流程与引文探索 27 行已验，429 源同版本地生产路由负控 PASS，但公网真实配额耗尽与数据库故障路径未验证；58 帧、专门彩排/录像/离线包未重出；历史 T15 58 帧人工签收仍 pending、freeze BLOCKED，不能自动 approved；5 名学生、人工彩排×3与离线回退未闭；Phase 0 仍 PARTIAL 16/144、12 failed，T14 第二回退臂已完成但未采纳，均无运行时 RSI。
10. **决赛后路线？** 全文/PDF、云同步、长综述明确不做；先深化证据与可用性。指针：`.qoder/rules/product.md`。
11. **团队分工？** 【待用户本人提供】，不代编。
12. **Qoder 怎么用的？** brainstorming→writing-plans→子代理 SDD（一实施一评审）→TDD RED/GREEN 分文件→浏览器 QA 与用户目视签收分开→Sites 逐项授权发布。当前亮点页发布版完整业务回执与历史 T15 签收分开。指针：`qoder-evidence.md`、历史 B3 红绿负控。
13. **能不能离线演示？** 当前亮点页发布版离线包未重出，不能把 T15 71 文件包称为当前离线包；该历史包 manifest 曾校验通过，但 Function 非发布时快照。冻结示例设计为零网络，当前版离线回退仍待人工执行；真实检索/比较需联网。
14. **现场网络挂了怎么办？** 优先展示当前公网验收截图（证明当前亮点页与完整主流程）或明确标注轮次的冻结示例；T15 业务截图、58 帧和 71 文件包只能作为历史备选并明确标注，Function 快照限制须披露。11-26 headed WebM 是历史真实操作录屏，无口播、无烧字幕 MP4；当前版录像未重出，人工 Plan B 回退未执行。

> 排练中任何未实测项，统一以“本轮未执行／尚未验证＋原因”陈述，不得用 HTTP 200、published:true、资产指纹 PASS 或历史轮成绩冒充当前功能通过。

---

## 历史轮次 backing（T15、pre-grip、11-26／Bf 及更早；全部非当前亮点页发布版成绩）

- **2026-11-29 T15 完整业务运行（历史）**：入口 `/assets/index-BOz3e-sa.js`，action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`；`artifacts/20261129T114931Z-verify/manifest.json` 为 889/889（77 文件）、215/215×22 suites、Deno 9/9、断言 5/5、capture 40，首屏/总 gzip 121800/134794 B，dist 18。`artifacts/cloud/20261129T125434Z/evidence.json`：示例 8/12、未知 4、证据抽屉、示例导出、真实检索 12 篇（空摘要 5、degraded/partial、OpenAlex 未返回）、4 篇真实比较 5/16、未知 11、刷新恢复 12 篇、手动追新 0 新、3 并发 3/3 HTTP 200。`artifacts/cloud/20261129T132120Z/evidence.json` 是另一次运行：真实检索 12 篇、4 篇比较 7/16、未知 9、真实 CSV/项目包 4 行与未知格 9/9 一致、排除后追新增 0/已排除 1；两轮不合并。`artifacts/20261129T125940Z-v5-t15-signoff/` 含 58 帧 pending JSON、58 页 PDF、freeze manifest、71 文件离线包；58 帧已由 agent 逐张 Read，人工 verdict 全 pending、freeze BLOCKED，Function 非发布时快照。历史人工签收未闭，也不能代替当前版。
- **更早 pre-grip 画布发布（历史）**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`，入口 `/assets/index-DxsVdVew.js`。仅作画布交互演进身份，不作为当前亮点页发布版验收或完整业务证据。
- **2026-11-29 D4 故障与恢复（历史）**：`artifacts/cloud/20261129T101700Z/evidence.json` 为 Function 缺 `bundle.eszip` 的失败轮；`artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json` 与 T15 `20261129T125434Z` 回执证明历史恢复。恢复轮真实检索 12 篇、degraded/partial，4 篇真实比较 5/16、未知 11，不冒充当前拖拽版全流程通过。
- **2026-11-29 B9（历史）**：入口 `/assets/index-B9PV6lrU.js`，action `259940b4-0242-4b72-a7e9-f8622ccaf49b`，publish operation `01a22690-047a-74f2-86f0-1ac594873326`；878/878、215/215×22、120977/133944 B gzip。`artifacts/cloud/20261129T091028Z/evidence.json` 的真实检索 12 篇、比较 5/16、3 并发只对应 B9，不是当前拖拽发布。
- **2026-11-26 发布**：入口 `/assets/index-CBIGiyax.js`，SHA `06863837d484422bd5b354be76e312a4b0f73f567271b12b75b6f00204ec77f6`；action `b7db14da-b99d-40f1-b86f-f646c40cb5cf`，publish operation `01a21491-2a8e-7250-bd29-509f73224244`。发布闸 762/762、工具后闸 769/769、e2e 160/160×14，105428/115668 B gzip。
- **2026-11-26 acceptance/彩排/录像**：`artifacts/cloud/20261125T211514Z-blank-abstract-release/acceptance.json` 14/14、零模型真实检索；`artifacts/20261125T212606Z-rehearsal/rehearsal.json` 3/3、14641/15030/15281 ms、比较均 5/8；`artifacts/demo-video-20261125T213141Z/` 91.96 s、6/8、导出 21142 B。三组分运行，不合并。
- **2026-11-26 52 帧/离线包**：`artifacts/20261125T213148Z-b16-final/` 为 acceptance 6＋capture 34＋post 12；frameSetSha256 `e8adbfae7c5e619b3bc622b03b6e4d9c459b97005b22a3423bbf5bc83129fd04`；PDF 7174916 B、52/52 页；`artifacts/roadshow-pack-20261125T214149Z/` 61 文件、8/8。只作历史。
- **Bf 身份与绿轮**：入口 `/assets/index-BfUIrr7C.js`，SHA `b3742445ffaa29abebce6acd1e3baa62286d1c44d256dcaab6e85171093ac97b`，323906 B；action `6a0350f4-15b5-4db9-98dc-0d12b59e16bf`，publish operation `01a20cd7-617e-77e9-9f1a-1d5c989c7716`。`artifacts/20261124T090923Z-verify/manifest.json`：672/672、Deno 9/9、e2e 113/113×12、capture 34，99714/108588 B gzip。
- **Bf 公网/53 帧/彩排/视频/离线包**：`artifacts/cloud/20261124T072100Z-v4-ui-acceptance/`、`artifacts/cloud/20261124T092300Z-visual-signoff/`、`artifacts/20261124T014534Z-rehearsal/`、`artifacts/demo-video-20261124T020050Z/`、`artifacts/roadshow-pack-20261124T092242Z/`；历史 PDF 54 页、9190182 B、SHA `2bf5727ca368f0f793724876901ec4cde3e98d9a10f0f7a49538eb7b291ed2f4`。不合并、不挑最好值。
- **更早轮次**：`20261123T194000Z-v5-final-acceptance/` 3/8、19320 B、quota 27；`20261123T100500Z-real-topic-react/` 2/8；`20261123T163328Z-v5-b3/freeze/` 均为历史。真实课题 4 张配图来自 `20261123T192700Z`、入口 `/assets/index-3VJX_0YR.js`、4/8，不是当前 acceptance。

---

## 亮点全景汇报段（评分对照·PPT 级，2026-11-30 增补）

> 目的：把项目全部优点"敲到好处"，按评分方向排进 3 分钟口播，做到无懈可击、全面领先。
>  master 参考：`artifacts/20261130T154500Z-strengths/strengths-scoring-audit.md`。每条优点附落点；不编数字、不虚构官方权重。
> 右栏工具落点：`src/components/ToolWorkspace.tsx:4-21`、`src/App.tsx:1869-1988`。

### 3 分钟口播 beat sheet（亮点显式化）

| 时间 | 口播要点 | 演示动作 | 评分方向 | 证据/落点 |
|---|---|---|---|---|
| 0:00–0:20 | 一句话定位：免安装 Web 课题跟踪工作台，"不只找到论文，更让课题接着走" | 打开公开站首屏 | 完整+30秒看懂 | 公开 URL；cloud 090950Z/091423Z |
| 0:20–0:50 | 示例 30s：冻结矩阵 8/12、未知 4；点格回点摘要原文 | 示例课题→点非未知格 | 可信/诚实 | sample-flow；diagnose.ts |
| 0:50–1:30 | 真实检索 12 篇→排除→4 篇比较 10/16/未知 6→CSV/项目包未知 6/6→复访追新 | 真实路径≤5步 | 完整/实用 | cloud 090950Z＋091423Z；export.ts |
| 1:30–2:00 | **右栏特色工具巡礼**：筛选计数/比较矩阵/追新/写作导航/科研助手/执行轨迹/看板/故事线/导图/对照/概览（11 板块，slim 图标条+单面板，键盘循环） | 依次点 rail 3–4 个代表面板 | 创新/效率/体验 | ToolWorkspace.tsx:28-39；App.tsx:1869-1988 |
| 2:00–2:20 | **效率创新**：专用阅读窗（点标题进#/read，字号/翻译/批注）、三栏拖拽调宽、独立导出中心、本地长期记忆、快捷键 | 点论文标题进阅读窗→返回 | 创新/效率 | ReadingView.tsx；shell-v4.css；store.ts |
| 2:20–2:40 | **诚实品牌**：引句命中≠语义蕴含；失败保留配额槽 fail-closed；透明页公开未知率不挑两头 | 打开 /#/evidence | 可信/差异化 | diagnose.ts unsupportedReason；handler.ts；TransparencyView |
| 2:40–3:00 | 工程过程：TDD 红绿+负控、子代理一实施一评审、verify 全绿、发布三方对账+未登录验收 | 指透明页闸门版本 | Qoder 过程分 | verify manifest；release-identity |

### 亮点×评分方向对照（汇报用）

- **文献整理与综述**（赛道鼓励）：比较矩阵＋证据 grounded 综述草稿（科研助手），逐句可回点原文。App.tsx:1941。
- **科研 Copilot**（赛道鼓励）：多轮导师对话＋前瞻方向（证据/推测二态）＋学习路径＋课题递进图。assistant/assistant-llm.ts。
- **多模态应用**（赛道鼓励）：本机图片预览/视觉解读（点击前披露）＋阅读窗翻译/批注。ReadingView.tsx。
- **Agent 工作流**（赛道鼓励）：检索→排除理由→比较→导出→复访追新闭环；追新仅手动、只报未见。App.tsx:1920。
- **效率/体验领先**：11 工具单面板＋键盘循环；阅读窗 100dvh 内滚；三栏拖拽（上限 1/3）；导出中心；本地单条目存储（UTF-8 字节预算）；44px 触达/axe 0 serious。
- **可信/诚实差异化**：未知强制、保守语义守卫、fail-closed 配额、透明页全表。
- **工程过程**：949 单测＋Deno 9/9＋e2e 216/216×22＋负控会红＋发布三方对账；取数 `artifacts/20261130T092907Z-verify/manifest.json`。

### 增补 Q&A（15–20，覆盖右栏与效率创新）

15. **右栏为什么是 slim 图标条＋单面板？** 降低认知负荷、避免多面板堆叠；键盘方向键/Home/End 循环聚焦，role=tablist 无障碍。ToolWorkspace.tsx:28-39。
16. **阅读窗和侧边画布有何不同？** 阅读窗是独立全屏路由 #/read，专注精读/翻译/批注，不展示评判卡来源行；固定 100dvh 内部滚动解决整页锁滚下不能下滚的问题。ReadingView.tsx；shell-v4.css。
17. **追新会不会推送骚扰？** 仅手动触发，按已见集合差分只报新论文；被排除标题不重现。App.tsx:1920；cloud 补验。
18. **导出会不会把未知洗成已知？** 不会；CSV/RIS/项目包复用 validateCell，未知格保持未知。export.ts。
19. **本地存储会不会爆/串课题？** 单条目 localStorage＋UTF-8 字节预算（TextEncoder），超限警示；多课题隔离。store.ts。
20. **效率提升有真人证据吗？** 5 名学生邀测待用户回收；当前不编造 usability 数字。usability-study-kit.md。

> 口播纪律：任何未实测项说"本轮未执行/尚未验证＋原因"；右栏工具与效率创新均为已实现并有本地/公网证据的功能，可现场演示；usability 真人数字未回收前不报。

### 增补 Q&A（21–23，证据可信度与无障碍）

21. **你们怎么确定截图证据不是假绿？** 现在的答案是"三层"，不是一句"我们等了动画"。① 所有证据帧（含新接入的 20 处元素级截图）必须过同一个仪器：入场落定 ＋ 全局无 running 动画/过渡（装饰类按**具名白名单**豁免，只有骨架 `sk-pulse`）＋ 被断言元素按**主体覆盖率 ≥0.9** 进画且 opacity=1 ＋ 快门前一帧再采样一次；② 仪器会自报看不见动效的情况——页面若被 `prefers-reduced-motion` 或 `--site-motion:0` 关掉动效，该帧直接拒拍（除非显式声明 `staticByDesign`），run-all 汇总 `inertFrames`，冻结门遇到非零直接不通过；③ 承重性用开关证：`YANBAN_CAPTURE_NO_SETTLE=1` 下 18 个使用仪器的 suite 有 16 个变红且全部归因到动画签名（旧口径只有 6 个 suite 被跑过）。这轮改造本身是被对抗评审查出两个洞才补齐的：发布帧以前是"动画全关"下拍的（判据恒真），静态门以前按字面 token 匹配（20 个真实裸截图站点零命中）。
22. **无障碍只跑 axe 够吗？** 不够。axe 不测焦点圈定与可见焦点环：我们实测到隐私弹窗打开后按 Tab，焦点跑到背景按钮上（`focusVisible:false`、`outlineStyle:none`），已在产品侧给 alertdialog 加 Tab/Shift+Tab 焦点圈定，并补键盘路径帧（「确认发送并比较」有 3px 可见描边）。axe 0 serious/critical 与这条是互补证据，不是同一件事。
23. **这条修复上线了吗？** 没有。线上仍是已提交构建（入口 `index-Bi4MwXxQ.js`，作品帖正文也写着这个哈希），修复在本地全量验证并留痕；是否在初筛修改意见窗（12-01–07）一并重发由队长决定，我们不擅自改动评委正在看的交付物。

### 增补 Q&A（24–26，仪器自证、植入与不达标项）

24. **有没有哪条闸门是你们自己后来发现不咬人的？** 有，两条都写进证据而不是藏着。① 我在按评审建议拆分"测量/判定"时，把有界重臂（最多 3×200ms）写在了开关判断**之外**，于是 `NO_SETTLE` 变成"隐式等 600ms"而不是"关掉等待"——负控矩阵首跑里 `follow-up` 从旧轮的 4 条红变成全绿，这个与既有证据矛盾的读数把我引回代码；改成重臂与开关同侧后，同一 suite 重新 rc=1、`captured mid-animation` ×4，与旧轮同数。② `skeleton` 守卫首版把 `[hidden]` 面板里的骨架也数进去，导致一张实际画好的帧被判红——over-strict 同样是缺陷，因为它制造日后"偷偷放宽"的压力；谓词改成"可见骨架"后恢复。
25. **reveal 那段你说关掉也全绿，怎么证明它承重？** 不假装语料能证明：实测 `NO_REVEAL` 在 18 个使用仪器的 suite 里 17 个仍绿（因为各场景在操作时已把目标滚进视野）。所以我们改做**植入自证**：把快门目标指到 1440×900 视口下方 `y=1320` 的最后一个文献条目——仪器开 → `covered=1` 进画；关掉该段 → 目标仍在 `y=1320`，帧里根本没有被断言的元素。`REVEAL_PLANT_RC=0`，两张对比图与读数在 `artifacts/20261130T201000Z-instrument-hardening/reveal-plant/`。
26. **我怎么知道你现在讲的仪器和昨天绿的那轮是同一套？** `npm run verify` 的 manifest 现在落 `instrument.fingerprints`（harness / run-all / capture / verify 四份脚本的 sha256）与 `instrument.env`（父进程带进来了哪些开关、清掉了哪些）；冻结凭证新增 `instrumentGate`，只要 bypass 置位、存在仪器看不见动效的帧、或有未登记的同字节帧组，冻结直接 BLOCKED。同字节帧改为"声明＋理由＋人眼只计一次"制：当前 4 组全部带登记理由，其中一组我已逐张目视，确认"右栏折叠／composer 贴底／六步 stepper"三个谓词在同一张画面上同时成立。
