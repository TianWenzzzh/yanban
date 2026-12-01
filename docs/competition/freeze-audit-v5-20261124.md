# 研伴 · 当前发布与 B3 材料同步审计（2026-11-30）

> 文件名保留为历史入口。当前权威为 **2026-11-30 右栏拖拽修复版** `v0.2.1-roadshow`：入口 `/assets/index-Zm04mwe-.js`，CSS `/assets/index-Ds7vjBrB.css`，action `adc91f1e-eabf-4536-ba2b-9dbe3a45a1fe`／publish operation `01a22976-f0a8-76db-8bf2-f7cf6bc0a35e`；published/public/committed/active。
> 发布前闸 `artifacts/20261129T222953Z-verify/manifest.json` overallRc=0：930/930（85 文件）、Deno 9/9、e2e 216/216×22、编排断言 5/5、capture 40；首屏 JS 129608 B gzip、总 144234 B gzip，dist 18 文件。
> 公网资源 `artifacts/20261129T224104Z-public-resize/public-fingerprint.json`：dist 18、非 HTML 17/17 原始字节一致、mismatch=0；HTML 仅平台 watermark/CSP 注入差异。规范化回执、release fingerprint 与当前 dist 经 `release-identity.json` 三方对账 PASS。
> 当前 action 已验资产身份、拖拽与完整公网主流程：拖拽匿名 headed 16/16 PASS；DPR 1.75 下分隔线两侧外扩 14px 均命中并真实拖动 40px（460→500），1920/2560 达 640/853；4 张拖拽截图逐张 Read；0 console error／0 request failure。`artifacts/cloud/20261129T230352Z/evidence.json` 覆盖示例、真实检索/比较、刷新、追新与并发；`artifacts/cloud/20261129T230728Z/evidence.json` 覆盖再次真实比较、真实导出与排除后追新。两轮共 12 图逐张 Read，真实比较均 5/16、未知 11，真实导出未知格 11/11，排除后追新增 0/已排除 1。
> 当前版 58 帧签收、专门彩排/录像与离线包未重出。历史 T15 的 58 帧 pending/freeze BLOCKED、`artifacts/cloud/20261129T125434Z/` 与 `20261129T132120Z/` 完整业务回执、`artifacts/20261129T125940Z-v5-t15-signoff/` 71 文件离线包只对应旧入口 `/assets/index-BOz3e-sa.js`，不得继承为当前 action 验收。

## 1. 计划书 §6 与本轮材料状态（不是 T01–T18 完成审计）

| §6 / B3 项 | 2026-11-30 状态 | 证据 |
|---|---|---|
| B0 十一任务红绿留痕＋负控 | 历史轮已闭 | `artifacts/20261114T023200Z-v5-b0/` |
| 当前发布前 verify | PASS | `artifacts/20261129T222953Z-verify/manifest.json`；930/930、216/216×22 |
| 当前公网分步验收 | PASS（仅拖拽与资产身份） | `artifacts/20261129T224104Z-public-resize/evidence.json`；16/16 |
| 当前完整业务主流程复验 | PASS（分运行） | `artifacts/cloud/20261129T230352Z/evidence.json`、`artifacts/cloud/20261129T230728Z/evidence.json`；真实比较均 5/16、未知 11，导出未知格 11/11，排除后追新增 0/已排除 1 |
| 当前公网资源身份 | PASS | `artifacts/20261129T224104Z-public-resize/public-fingerprint.json`；17/17、mismatch=0 |
| 当前发布身份三方对账 | PASS | `artifacts/20261129T224104Z-public-resize/release-identity.json` |
| 当前视觉材料 | 16 张验收图已 Read；58 帧未重出 | 4 张拖拽＋8 张主流程＋4 张补验；两份 cloud evidence |
| 当前彩排 / 录像 / 离线包 | 未重出 | 历史 T15 71 文件包不是当前离线包 |
| 当前 freeze manifest | 未生成 | 历史 T15 pending freeze 不代替当前版 |
| G1 闸状态 | on；当前 v3/abstract-only A/B 未闭 | `functions/config.ts`、`g1-verify-ab-preregistration.md` §6.1 |
| 透明页 / 14 图 / 当前证据包 | 透明页与 14 图存在；内容含历史轮素材；当前证据包未重打 | 历史回执 `artifacts/20261129T125940Z-v5-t15-signoff/evidence-pack-receipt.json` |
| 认证 / 作者 / 发帖 | 用户侧未闭 | `docs/competition/user-actions-v5.md` |
| T14 离线 RSI-lite | BLOCKED、无 winner | `artifacts/prompt-evolve-20261123T201918Z/failure.json` |
| Phase 0 两臂诊断 | PARTIAL，未完成 | 6/144、两次 timeout、RUN_LIMIT、RC=1 |
| T01–T18 逐项完成审计 | 已建立；仍有明确未闭项 | `implementation-plan-v5-20261114.md` §6 与完成审计 |

## 2. 当前红绿、负控与读数

| 项 | 结果 | 证据 |
|---|---|---|
| 拖拽命中原问题 RED | test rc=1；线外 -14px 命中 `shell__main` | `artifacts/20261130-resize-grip-red.log` |
| 拖拽修复 GREEN | 8/8；DPR 1.75 双侧 ±14px 实拖、grip/title 断言 | `artifacts/20261130-resize-grip-green.log` |
| 当前发布前全量闸 | RC=0；930/930、216/216×22、capture 40 | `artifacts/20261129T222953Z-verify/manifest.json` |
| 当前发布 | published/succeeded/committed/public | `artifacts/20261129T224104Z-public-resize/publish-status-normalized.json` |
| 当前 dist 门 | RC=0；18 文件、129608/144234 B gzip | `artifacts/20261129T222953Z-verify/checkDist.log` |
| 当前发布身份对账 | PASS；dist 与发布清单一致、公网验收 PASS | `artifacts/20261129T224104Z-public-resize/release-identity.json` |
| 当前公网拖拽 | 16/16；0 console／0 request failure；4 图已 Read | `artifacts/20261129T224104Z-public-resize/evidence.json` |
| 当前完整业务主流程 | 主流程与补验真实比较均 5/16、未知 11；真实导出未知格 11/11；排除后追新增 0/已排除 1 | `artifacts/cloud/20261129T230352Z/evidence.json`、`artifacts/cloud/20261129T230728Z/evidence.json`；当前 action 两轮分证 |
| 历史 T15 完整业务主流程 | 主流程 5/16；补验另一次 7/16、真实导出未知格 9/9、排除后追新增 0/已排除 1 | `artifacts/cloud/20261129T125434Z/evidence.json`、`artifacts/cloud/20261129T132120Z/evidence.json`；非当前 action |
| 历史 T15 截图 / freeze | 58/58 已 Read；PDF 58/58；freeze 业务门 BLOCKED | `artifacts/20261129T125940Z-v5-t15-signoff/machine-visual-review.json`、`freeze/freeze-manifest.json` |
| 历史 T15 离线包 | 71 文件、manifest RC=0、dist 匹配；Function 非发布时快照 | `artifacts/20261129T125940Z-v5-t15-signoff/roadshow-pack-receipt.json` |

## 3. 已知限制（不粉饰）

1. 当前完整真实检索/比较/导出主流程与补验已通过；两轮真实检索均 degraded/partial，真实比较均 5/16、未知 11，真实导出未知格 11/11。历史 T15 的补验 7/16、未知 9 只作历史。
2. 当前 16 张验收图由 agent 逐张 Read；当前版 58 帧、PDF、freeze manifest 未重出，历史 T15 人工 verdict 全 pending 也不能代替。
3. 当前版专门彩排、录像与离线包未重出；历史 T15 71 文件包 Function 来自当时工作树而非发布时快照。
4. 发布前精确源码快照未生成，平台不回传云端 Function 源码，云端字节身份不可验证。
5. 429 耗尽与数据库故障路径未复验；未消耗共享公开配额制造负控。`quotaRemaining` 是共享读数。
6. Phase 0 PARTIAL 6/144、RUN_LIMIT、RC=1；T14 BLOCKED、winner=null；无运行时 RSI。
7. 人工口播彩排×3、离线回退、5 名学生、认证、作者信息与发帖未闭。
8. 本文件只同步当前发布与 B3 材料，不证明 T01–T18 全部完成。

## 4. 取数命令（只读；从项目根执行）

```bash
node -e 'const x=require("./artifacts/20261129T222953Z-verify/manifest.json");console.log(JSON.stringify({rc:x.overallRc,steps:x.steps.map(s=>[s.name,s.rc]),e2e:[x.e2e.totalPassed,x.e2e.totalScenarios,x.e2e.suites.length]},null,2))'
node -e 'const x=require("./artifacts/20261129T224104Z-public-resize/release-identity.json");console.log(JSON.stringify(x,null,2))'
node -e 'const x=require("./artifacts/20261129T224104Z-public-resize/public-fingerprint.json");console.log(JSON.stringify({dist:x.distFileCount,nonHtml:x.nonHtmlFileCount,mismatches:x.mismatches,html:x.html},null,2))'
node -e 'const x=require("./artifacts/20261129T224104Z-public-resize/evidence.json");console.log(JSON.stringify({status:x.status,checks:x.checks.map(c=>({name:c.name,passed:c.passed})),console:x.consoleErrors,requestFailures:x.requestFailures},null,2))'
node -e 'const x=require("./artifacts/cloud/20261129T230352Z/evidence.json");console.log(JSON.stringify({stamp:x.stamp,base:x.base,steps:x.steps,console:x.console,requestFailures:x.requestFailures},null,2))'
node -e 'const x=require("./artifacts/cloud/20261129T230728Z/evidence.json");console.log(JSON.stringify({stamp:x.stamp,base:x.base,steps:x.steps,console:x.console,requestFailures:x.requestFailures},null,2))'
```

## 5. 历史轮次（保留，不作为当前成绩）

- **2026-11-29 T15**：入口 `/assets/index-BOz3e-sa.js`，CSS `/assets/index-BA8NojHR.css`，action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`；889/889、215/215×22、121800/134794 B gzip。`artifacts/cloud/20261129T125434Z/evidence.json` 主流程与 `artifacts/cloud/20261129T132120Z/evidence.json` 补验、`artifacts/20261129T125940Z-v5-t15-signoff/` 58 帧/71 文件离线包只对应 T15。
- **2026-11-29 pre-grip 画布发布**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`／publish operation `01a22961-443e-7deb-aeae-b502bc032682`，入口 `/assets/index-DxsVdVew.js`；拖拽柄命中区过窄，后被当前 44px 命中区修复取代。
- **2026-11-29 D4 故障与恢复**：`artifacts/cloud/20261129T101700Z/evidence.json` 为 Function 缺 `bundle.eszip` 的失败轮；恢复探针与全流程回执分别为 `artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json`、`artifacts/cloud/20261129T125434Z/evidence.json`。
- **2026-11-29 B9**：入口 `/assets/index-B9PV6lrU.js`，action `259940b4-0242-4b72-a7e9-f8622ccaf49b`，publish operation `01a22690-047a-74f2-86f0-1ac594873326`；878/878、215/215×22、120977/133944 B gzip。
- **2026-11-26 发布**：入口 `/assets/index-CBIGiyax.js`，SHA `06863837d484422bd5b354be76e312a4b0f73f567271b12b75b6f00204ec77f6`；action `b7db14da-b99d-40f1-b86f-f646c40cb5cf`，publish operation `01a21491-2a8e-7250-bd29-509f73224244`；发布闸 762/762、工具后闸 769/769、e2e 160/160×14，105428/115668 B gzip。
- **2026-11-26 acceptance/彩排/录像**：`artifacts/cloud/20261125T211514Z-blank-abstract-release/acceptance.json` 14/14、零模型真实检索；`artifacts/20261125T212606Z-rehearsal/rehearsal.json` 3/3、14641/15030/15281 ms、5/8；`artifacts/demo-video-20261125T213141Z/` 91.96 s、6/8、导出 21142 B。分运行，不合并。
- **2026-11-26 52 帧/离线包/pending freeze**：`artifacts/20261125T213148Z-b16-final/`，acceptance 6＋capture 34＋post 12；frameSetSha256 `e8adbfae7c5e619b3bc622b03b6e4d9c459b97005b22a3423bbf5bc83129fd04`；PDF 7174916 B、SHA `5cdf85f564b049d12c3109d548d4b3778016c6912240304b3e574f58bf78d9a3`、52/52 页；`artifacts/roadshow-pack-20261125T214149Z/` 61 文件、8/8；pending freeze 业务门 BLOCKED。
- **Bf 身份与绿轮**：入口 `/assets/index-BfUIrr7C.js`，323906 B，SHA `b3742445ffaa29abebce6acd1e3baa62286d1c44d256dcaab6e85171093ac97b`；action `6a0350f4-15b5-4db9-98dc-0d12b59e16bf`，publish operation `01a20cd7-617e-77e9-9f1a-1d5c989c7716`。`artifacts/20261124T090923Z-verify/manifest.json`：672/672、Deno 9/9、e2e 113/113×12、capture 34，99714/108588 B gzip。
- **Bf 公网/53 帧/彩排/视频/离线包**：`artifacts/cloud/20261124T072100Z-v4-ui-acceptance/`、`artifacts/cloud/20261124T092300Z-visual-signoff/`、`artifacts/20261124T014534Z-rehearsal/`、`artifacts/demo-video-20261124T020050Z/`、`artifacts/roadshow-pack-20261124T092242Z/`；历史 PDF 54 页、9190182 B、SHA `2bf5727ca368f0f793724876901ec4cde3e98d9a10f0f7a49538eb7b291ed2f4`。不合并、不挑最好值。
- **更早发布**：`20261123T193800Z-release-final/`、`20261123T193134Z-verify/`、`20261123T194000Z-v5-final-acceptance/`、`20261123T163328Z-v5-b3/freeze/` 均为历史身份。
