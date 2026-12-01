# 用户侧动作清单 v5（2026-11-14 首版，2026-11-30 作者与天池实名同步）——只有你能做的事

> 依据：win-first-plan-v4 §0 规则 R2/R3/R5/R6/R7/R10/R12；implementation-plan-v5 T18。
> 我（agent）已备料的部分在各节「我已备好」里；**带 🛑 的动作必须由你本人执行**，我不能代做（身份绑定/凭据/对外发布）。
> 硬截止：**11-24 历史冻结** · **11-30 18:00 前发帖** · 12-01–07 初筛（48h 响应）· 12-01–15 决赛直播路演。
> **2026-11-30 截止前自主修复窗口**：用户明确授权在 18:00 前高质量优化完善；agent 已关闭深度审查 C1–C4 与多项 I/M，最终验证/发布/公网验收后同步当前身份。三人天池实名与阿里云学生验证凭据已齐，作者署名/动机原话/Qoder 显示名/分工已确认。作品帖已经在用户扫码授权后代发；**Sites 访问白名单申请已在用户明确授权后代提交（2026-11-30 18:37，平台待开通）**；用户仍需并行完成 5 名学生邀测；论坛 v4 已公网生效。agent 不代认证、不代做人工签收。
> **2026-11-30 当前亮点页滚动修复发布**：入口 `/assets/index-Bi4MwXxQ.js`（432380 B，SHA `757d22c34ab2b98d7fa43d0b07959c170957cbe9524d7538a8c5764d745b7927`），action `d45b463b-9aeb-4f67-b8c1-4f94daac12cd`／publish operation `01a22baa-6fe7-77f5-8b2d-b985a0ab214b`；首屏 JS 133167 B gzip、总 147892 B gzip，dist 21。`artifacts/20261130T083804Z-verify/manifest.json` overallRc=0：949/949（86 文件）、216/216×22 suites、Deno 9/9、断言 5/5、capture 40。`artifacts/20261130T155000Z-highlights/public-fingerprint.json` 证明当前线上入口与本地 dist 逐字节一致。
> **当前公网证据与边界**：`artifacts/20261130T155000Z-highlights/result.json` 为当前 action 的未登录 headed 专项 PASS：8 sections、3/3 图、真实滚轮 `wheelDelta=344`、返回可用、errors=[]；修复前 `wheelDelta=0` RED 保留。artifacts/cloud/20261130T090950Z/evidence.json 与 artifacts/cloud/20261130T091423Z/evidence.json 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0。429 当前线上版已完成**源同版本地生产路由负控**（基线绿→把 `quota_exhausted` 的 429 映射植入为 200→测试红→按原字节还原→测试绿，源码 SHA 前后一致）；未耗尽共享公网配额，因此不宣称公网真实配额耗尽已复验。历史拖拽 16/16 与导出未知格 11/11 只作历史轮。
> **历史 T15 完整业务运行（非当前）**：action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`，入口 `/assets/index-BOz3e-sa.js`；`artifacts/20261129T114931Z-verify/manifest.json` 为 889/889（77 文件）、215/215×22 suites。`artifacts/cloud/20261129T125434Z/evidence.json` 与 `artifacts/cloud/20261129T132120Z/evidence.json` 的检索、比较、导出、刷新、追新只属于 T15 历史运行；`20261129T125940Z` 的 58 帧人工 verdict 全 pending、freeze BLOCKED，71 文件离线包亦非当前离线包。历史人工签收不能代替当前版。


## 0. 当前真实状态总表（2026-11-30）

| 门 | 状态 | 证据 / 备注 |
|---|---|---|
| 三人天池实名 | ✅ 已完成（2026-11-30 用户提供三张天池截图） | `artifacts/20261130T145519Z-tianchi-certification/`；队长历史原始凭据未覆盖；成员 B 截图顶部徽章未入镜，由用户确认该图为天池认证截图 |
| 队长阿里云学生验证 | ✅ 已完成（2026-11-13 15:35，**12-13 到期**） | 同上；决赛若核验学生身份须 12-13 前重验 |
| 另两名成员阿里云学生验证 | ✅ 已完成（2026-11-30 用户提供凭据） | `artifacts/20261130T063000Z-certification-members/`：成员 A 验证 11-30／**12-30 到期**；成员 B 验证 11-11／**12-11 到期**（决赛 12-12–15 若核验须 12-11 前重验）；队长原始凭据未被覆盖 |
| 作品发布到 Qoder Sites | 已发布含汇报页滚动修复版 | `/assets/index-Bi4MwXxQ.js`（SHA `757d22c3…`，2026-12-01 现读公网字节 sha256 复核）；action `d45b463b-9aeb-4f67-b8c1-4f94daac12cd`／operation `01a22baa-6fe7-77f5-8b2d-b985a0ab214b`；published=true／committed=true／public／active；只读 `#/highlights`，当前 headed 匿名专项 PASS；回执 `artifacts/20261130T155000Z-highlights/release-receipt.json` |
| 当前发布前自动闸 | overallRc=0 | `artifacts/20261130T083804Z-verify/manifest.json`：949/949（86 文件）、216/216×22 suites、Deno 9/9、断言 5/5、capture 40 |
| 当前公网亮点页/滚动专项 | PASS | `artifacts/20261130T155000Z-highlights/result.json`：8 sections、3/3 图、wheelDelta=344、返回可用、errors=[]；5 图逐张 Read；RED `wheelDelta=0` 保留 |
| 公网完整业务主流程验收 | 当前 action PASS | artifacts/cloud/20261130T090950Z/evidence.json 与 artifacts/cloud/20261130T091423Z/evidence.json 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0 |
| **公网画面目视签收** | 仪器加固批重拍后，当前版 63 帧签收包已按权威绿轮 `20261130T204901Z` 重出，**人工逐帧 verdict 待你勾**；此前 144 张帧三路逐张 Read（P0=0、P1=7 全部处置/定性）仍作历史轮证据 | 签收页 `artifacts/20261130T180000Z-current-signoff/signoff/signoff.html`（63 帧＝acceptance 13／capture 40／post 10，`frameSetSha256=4a4dd697cf943a23…`，pending 导出 `visual-signoff-pending.json` 同哈希）；注意包内 `uniqueSha=62`——有且仅有一对同字节帧（`accessibility/mobile-390x844-sample-drawer.png` ≡ `capture/390x844-mobile-drawer.png`，理由见 `e2e/duplicate-frames.json`），人眼按一次计；报告 `artifacts/20261130T173100Z-visual-review/part-A.md`、`artifacts/20261130T173100Z-visual-review/part-B.md`、`artifacts/20261130T173100Z-visual-review/part-C.md`。agent 目视不替代你的 verdict |
| 演示视频（当前线上版） | 当前版专门录像尚未重出 | 11-26 的 `artifacts/demo-video-20261125T213141Z/` 为历史 91.96 s、6/8，不冒充当前版 |
| 真实课题闭环（1 个） | 当前 action 已验 | 当前真实检索 12 篇、status=full、data_integrity=complete、degraded=false、空摘要 1；4 篇比较 10/16、未知 6；真实导出未知 6/6；排除后追新 0/已排除 1；引文探索 27 行。429 已完成源同版本地生产路由负控，未耗尽公网配额 |
| 帖子草稿与 Q&A | v4 已公网生效，10/10 图加载 | `artifacts/20261130T152000Z-forum-post/enhanced-body-v4.md` 的评分方向对照、`#/highlights`、当前入口与 949 均已在公网读到；证据 `public-readback-v4-live.json`；`docs/competition/rehearsal.md` 已含 3 分钟亮点 beat sheet＋Q&A |
| 作者署名 / 动机原话 / Qoder 显示名 / 成员分工 | ✅ 已确认（2026-11-30） | 队长 nick9420531144-34792；Qoder 显示名 nick8378748961；分工：架构/前端/算法；定稿 `submission-post-final-20261130.md` |
| Sites 访问白名单申请 | 🟡 **已提交，待开通**（未开通；公网未登录可达已实测） | 2026-11-30 18:37 用户明确授权 agent 代提交；页面“提交完成 / 已收到你的提交，感谢填写”；回执 `artifacts/20261130T175000Z-sites-whitelist/receipt.json`；12-01 现读未登录 curl 三资源全 200 且入口 JS sha256 与发布身份一致，证据 `artifacts/20261130T173100Z-sites-whitelist-result/`；见 §3c；只解除访问次数限制，不改模型配额 |
| 五名真实学生邀测 | 🟡 **待你邀约** | 工具包 `usability-study-kit.md`；禁止代填 |
| 论坛作品帖发布 | ✅ v4 已公网生效，10/10 图加载 | https://tianchi.aliyun.com/forum/post/1118536 ；作者 nick9420531144-34792；评分对照/#/highlights/Bi4MwXxQ/949/wheel344 标记均 true，未再显示“审核中”；回执 `artifacts/20261130T152000Z-forum-post/receipt-v4.json`，公网证据 `public-readback-v4-live.json` |
| 真实路演计时彩排 ×3 + 离线回退演练 | 人工未闭；当前版材料未重出 | 当前滚动修复版专门彩排/录像/离线包未重出；11-26 与 T15 包只作历史且 Function 非发布时快照，不得称为当前离线包 |
| 429 配额负控在当前线上版复验 | ✅ 源同版本地生产路由负控 PASS | `artifacts/20261130T112300Z-429-negative-control/`：基线 RC=0、植入 200 后 RC=1、按原字节还原后 RC=0，源码 SHA 前后一致；绑定当前公网入口 `index-Bi4MwXxQ.js`。**未耗尽共享公网配额，不是公网真实配额耗尽验收** |
| 冻结 / 签收 | 当前版权威冻结轮已按权威绿轮 `20261201T025444Z` 重出，`FREEZE_RC=1`（两条成因）；63 帧人工 verdict 待回收 | `artifacts/20261201T030333Z-v5-freeze/`：`VERIFY_RC=0 ACCEPTANCE=PASS`、`VISUAL=pending PASS=0/63`、`截图仪器{passed:true,status:PASS,bypassed:false,inertFrames:0,undeclaredDuplicates:0}`、体积门 `133262/204800`＋`147987/358400` GATE=PASS、`frameSetSha256=4a4dd697…`、`sourceTreeSha256=2c0feab8…`；两条成因＝发布后 verify 重写内嵌快照致 dist≠发布 dist（已归因，非构建不可复现；故意不传发布件冒充 PASS）＋人工逐帧 verdict 未回收。同批 `215135Z`（对 `214238Z`）、`210124Z`（对 `204901Z`）、`205931Z` 及更早 `195624Z`/`190229Z`/`185616Z`/`185651Z` 均留痕只作历史；历史 T15 58 帧包只作过程证据，不伪造 approved |
| Phase 0 两臂诊断 | 🟡 PARTIAL 16/144 | `artifacts/model-diagnosis-ledger.json` 现读 16/144、12 failed；`glm-4-flash` 已有成功，`glm-4-plus` 当前多轮 `upstream_rate_limited`；最新证据 `artifacts/20261130T161018Z-model-diagnosis/`。受每轮 ≤8、每日 ≤60、至少跨 3 个 UTC 日约束，未完成两臂各两遍 |
| T14 离线 RSI-lite | ✅ 第二回退臂 COMPLETE；winner=base、未采纳 | `artifacts/prompt-evolve-20261130T121518Z/result.json`：`glm-4-flash` 3 次比较，三变体均 5/8、fillRate=0.625、macroPrecision=1.000，winner=base；无运行时 RSI，结论不外推生产模型 |

## 1. 🛑 认证硬门（R10，不过即取消获奖资格）

两项都必须在 **11-30 前**完成，建议**立即办理**并截图留痕：

| # | 动作 | 入口 | 留痕 |
| --- | --- | --- | --- |
| 1.1 | 天池平台实名认证 | 天池 → 个人中心 → 实名认证 | 认证通过页截图（含账号名，可打码证件号） |
| 1.2 | 阿里云大学生认证 | https://university.aliyun.com/action/qoder | 认证通过页截图 |

- 队伍**每个参赛成员**都要完成，不是只有队长。
- 截图存**新建** `artifacts/<stamp>-certification/`，文件名用**可区分**的 `aliyun-student-<昵称>.png`（队长的 `aliyun-student.png`／`tianchi-realname.png` 已在 `artifacts/20261114T063406Z-certification/`，**不要覆盖**——那是不可再生的原始证据）。
- 我已备好：本清单＋核对表；**我不能代做**（需你的身份与凭据）。

**✅ 队长两项已完成（2026-11-14 用户提供截图，落盘 `artifacts/20261114T063406Z-certification/`）：**
- 1.1 天池实名：已认证（认证时间 2026-09-04 20:16）→ `tianchi-realname.png`。
- 1.2 阿里云学生验证：完成（验证 2026-11-13 15:35:46）→ `aliyun-student.png`。
- ⚠️ 学生验证有效期 30 天至 **2026-12-13 15:35:46**；决赛 12-01–15 的 12-14/15 超出有效期 ⇒ 若决赛核验学生身份，须于 12-13 前在账号中心重新验证。
- ✅ **三人天池实名已留痕**：2026-11-30 用户提供三张天池截图，落盘 `artifacts/20261130T145519Z-tianchi-certification/`；历史 roster 只作过程留痕。
- ✅ **三人阿里云学生验证已留痕**：队长历史目录＋成员 `artifacts/20261130T063000Z-certification-members/`；成员 B 12-11 到期、队长 12-13 到期，决赛若核验须提前重验。
- 截图仅留痕，不转录证件号/手机/邮箱；对外统一使用天池昵称。

## 2. 🛑 作者信息（R6 自我介绍段）

帖子第一段需要以下字段，请填好后交我，我写进 `submission-post.md`：

```
姓名：
学校：
专业 / 年级：
Qoder 账号（显示名即可，不要密码）：
队伍名 / 成员分工（一句话/人）：
```

- 我已备好：`docs/competition/submission-post.md` 五部分结构，自我介绍段留了占位。
- **不要**把身份证号、学信网验证码、任何密码贴进对话或仓库。

**✅ 作者段已确认（2026-11-30）：** 队伍=蓝色大肥鱼（ID 1390887）；学校=中北大学；队长 nick9420531144-34792，物联网工程，24 级本科，项目架构设计；队员 nick5478496697-43380，前端设计；队员 nick4621125547，算法设计；Qoder 显示名 nick8378748961。对外统一使用天池昵称。队长截图毕业字段为 2028-09-07，用户确认对外口径 2028-06；公开帖只写 24 级本科，不写具体毕业月份，冲突已在认证 EVIDENCE 披露。
**定稿入口：** `docs/competition/submission-post-final-20261130.md`。用户已扫码授权 agent 代发；v4 已公网生效。

## 3. 🛑G 发帖（R2/R3/R5/R6/R7，硬截止 11-30 18:00）

发帖前逐项过这张表（每项都要有可点开的证据）：

- [ ] 五部分齐备：自我介绍 / 作品是什么（一句话）/ 为什么做 / 怎么用（≤5 步）/ 用 Qoder 做的过程
- [ ] 「怎么用」≤5 步，且每步对应公开站上真实可点的控件
- [ ] 作品链接＝公开 URL（**不是**压缩包、不是本地文件）：https://yanban-studyhack-4yv4jmtng37.qoder.zone
- [x] 当前截止前修复版已用未登录浏览器验证资产身份与完整业务主流程：artifacts/cloud/20261130T090950Z/evidence.json 与 artifacts/cloud/20261130T091423Z/evidence.json 均 RC=0：真实检索 12 篇/空摘要 1、4 篇比较 10/16/未知 6、引文探索 27 行、刷新恢复 12 篇、真实 CSV/项目包未知 6/6、排除后追新 0/已排除 1 且不回流、3 并发 3/3；13 图逐张 Read，console/request failure=0。
- [x] 当前阅读窗探针 PASS：`artifacts/20261130T010200Z-deadline-sprint/public-reading/result.json`；历史 T15/拖拽轮读数只作历史，不冒充当前。
- [x] 帖内嵌 **≥8 张截图**：v4 与当前公网帖均含 10 张已上传图，公网 10/10 `naturalWidth>0`；证据 `artifacts/20261130T152000Z-forum-post/public-readback-v4.json`。公开 `/shots/` 14 张仍只作历史素材。
- [ ] 「用 Qoder 做的过程」段含 Qoder 使用截图凭证（R3）
- [x] 已知限制如实写出：当前 action 完整主流程、真实导出与排除后追新已验，429 源同版本地生产路由负控已 PASS（未耗尽公网配额）；当前 58 帧、专门彩排/录像/离线包未重出；Phase 0 16/144、12 failed PARTIAL；T14 第二回退臂 COMPLETE（winner=base、未采纳）；无运行时 RSI。论坛 v4 已公网生效。
- [ ] 对外数字全部配取数命令或证据指针（见 `qoder-evidence.md`）
- [ ] 原创声明＋OSS 来源与许可证台账（R4）

我已备好并发布：v4 正文、10 张已上传图、证据指针、透明页与 Q&A。**v4 已公网生效。**

---

## 3b. 🛑 T14 离线 RSI-lite 模型轮凭据（可选增强，非 §6 门）

历史轮曾因 `UPSTREAM_AUTH_REJECTED` 与 `glm-4-plus` 回退臂 `upstream_rate_limited` 阻塞；2026-11-30 已按跑前登记的 §4.2 使用同一智谱百炼兼容端点的 `glm-4-flash` 完成第二回退臂：3 次比较、三变体均 5/8、fillRate=0.625、macroPrecision=1.000、winner=base、RC=0。证据 `artifacts/prompt-evolve-20261130T121518Z/result.json` 与 `artifacts/20261130T121500Z-prompt-evolve-flash.log`；预注册已回填 §5。**未采纳新 prompt、未改产品代码、无运行时 RSI；结论仅适用于该端点/模型组合，不外推生产 `glm-5.2-fast-preview`。**

---

## 3c. Sites 访问白名单申请（大赛专属，解除每日访问次数限制）

- 入口：「Qoder Sites 网站访问白名单申请」表（仅参赛选手、仅比赛期间有效；开通后所提交网站不再受每日访问次数限制）。
- 2026-11-30 18:37（UTC+8），用户明确授权 agent 代提交；已在官方 `alidocs.dingtalk.com` 表单填写：
  - 01 作品名称（赛道+作品名）：`StudyHack 学习科研赛道 · 研伴——记得你筛选理由的课题跟踪工作台`
  - 02 作品链接：`https://yanban-studyhack-4yv4jmtng37.qoder.zone`（当前滚动修复版公开；资产身份与完整业务主流程 PASS，真实比较 10/16、未知 6，真实导出未知 6/6，引文探索 27 行，阅读窗探针 PASS；429 源同版本地生产路由负控 PASS，未耗尽公网配额）。
- 页面回执原文：**提交完成 / 已收到你的提交，感谢填写**。证据目录 `artifacts/20261130T175000Z-sites-whitelist/`：`pre-submit.png`、`post-submit.png`、`receipt.json`、`manifest.json`。
- ⚠️ 当前只证明**已提交**，**尚未证明已开通**；白名单只解除站点**访问次数**限制，**不改变**模型比较配额（每日 60、fail-closed）。
- 2026-12-01 01:31（UTC+8）现读补证：未登录 `curl` 三连全部 `http=200` 且无重定向（入口页 58894 B、`index-Bi4MwXxQ.js` 432380 B、`index-DxHS_TLO.css` 92125 B），入口脚本 sha256 `757d22c3…4b7927` 与当前发布身份逐字相等 ⇒ **公网未登录可达是实测**；但可达≠次数限制已解除，仍不写“已开通”。同一时刻管理面 `get_site` 返回 `sites_not_found`、`list_sites(owned)` 只列出无关站点、`shared` 为空 ⇒ 本会话拿不到该 site 的管理视图（按规则不据此推断账号变更或删除）。证据 `artifacts/20261130T173100Z-sites-whitelist-result/`。
- 平台开通后需把开通页截图交我留痕；🛑F 邀测与初筛/决赛评委访问才可确认不再受每日访问次数约束。
- 状态：🟡 已提交，待开通（公网未登录可达已实测；平台侧开通读数与可管理登录态本轮不可得）。
- **需你决定（12-01 新增）**：a11y 焦点圈定修复（隐私弹窗 Tab 不再跑到背景＋键盘可见焦点环）已在本地全量验证，但**未重发**——作品帖 v4 正文明写当前入口 `index-Bi4MwXxQ.js`，重发会改公网入口哈希而帖子已不可修改。要不要在初筛修改意见窗（12-01–07）一并重发，请你定；证据 `artifacts/20261130T182500Z-a11y-trap/desktop-1440x1000-notice-focus-keyboard.png`。

---

## 4. 🛑F 可用性邀测（5 名真实学生）

- 工具包：`docs/competition/usability-study-kit.md`（6 任务脚本 / 记录表 / SUS 中文 10 题 / 知情同意）。
- 你邀 5 名同学，按脚本走，填记录表；把原始记录交我，我跑 `node dev/usability-report.mjs` 出全表＋SUS 均值/最低分。
- **不要**让我或任何人代填受试者数据；合成夹具只用于仪器自测，已标 synthetic，不进 artifacts 结论。

## 5. 决赛直播路演（R9，12-01–15，夺第一决定场）

- 我已备好：`docs/competition/rehearsal.md`（3 分钟逐秒脚本＋提词卡＋Q&A 14 问＋断网/限流 fallback）。
- 你要做：**计时彩排 ×3**（真窗口、录屏），误差 >±10s 就告诉我改脚本；检查麦克风/共享屏/网络双通道（主网＋手机热点）。
- Plan B：当前亮点页发布版 58 帧、专门彩排/录像/离线包均未重出；T15 71 文件包在 `artifacts/20261129T125940Z-v5-t15-signoff/roadshow-pack/`，只能标作历史包，manifest 曾校验通过但 Function 非发布时快照，不得称为当前离线包。真实检索/比较需联网，人工离线回退未执行。无网络时优先展示当前公网验收截图（证明当前亮点页与完整主流程）或明确标注轮次的冻结示例；T15 业务截图、58 帧与离线包仅作历史备选，11-26 录像亦须明确轮次。

## 6. 可选：社交传播奖（R12）

- 小红书 / 抖音 / X 各 1 条，带话题【2026 Qoder 高校创造力大赛】＋ @qoder。
- **抖音：已发布，审核中。** 账号“一千年以后”（抖音号 53466255960），标题“读论文总忘筛选理由？研伴科研工作台”，正文含公网链接、赛事标记与 @qoder；页面显示“发布成功”，作品管理页可检索。作品 URL 尚未观察到，不伪造。证据 `artifacts/20261130T111300Z-social-posts/douyin-result.json` 及同目录截图/快照。
- **小红书：账号封禁，按用户要求停止。** 两次页面均显示“因违反社区规范禁止发笔记”；用户明确确认账号被封并要求改用抖音，不再重试或绕过审核。证据 `xhs-result.json`、`xhs-blocked.png`。
- **X：外部网络阻塞，未发帖。** 用户确认开启代理与关闭代理均无法访问 X；此前 `https://x.com/compose/post` 返回 `ERR_CONNECTION_REFUSED`。按用户要求记录为外部阻塞，不再重试或绕过，不宣称完成。证据 `x-result.json`、`x-network-error.png`、`x-blocked-snapshot.txt`。
- 当前不宣称三平台全部完成；不刷数据。

## 7. RepoWiki 生成（加分项）

- 2026-12-01：已把正确仓库 `yanban-studyhack` 注册进 Qoder CN 工作区并打开 RepoWiki 视图；概览显示“未生成”。截图与视图证据：`artifacts/20261130T161200Z-repowiki/`。
- 生成前只读 preflight 已阻塞：`knowledge.repository.preflight` 返回 `admission.status=blocked`、`reason=planRestricted`；只读账户用量为 `personal_standard`、加购额度 900、已用 879、剩余 21。见 `preflight-result.json`、`account-usage.json`、`EVIDENCE.md`。
- 2026-12-01 账户升级后重试：只读用量变为 `personal_professional`（加购 7900、已用 715、剩余 7185），`planRestricted` 已消失；同一 target 的 preflight 现在返回 `admission.status=indexing`，`yanban-studyhack` 作为当前工作区激活后连续轮询仍是 `indexing`。见 `account-usage-2.json`、`preflight-result-2..5.json`、`preflight-current.json`、`EVIDENCE-2.md`。
- 索引侧只读证据：旧 daemon 曾打印 `indexing completed / status=completed / fileCount=1404`，新 daemon 的 `mtree sync end / fileCount=1404 / dirty=false` 已完成；两轮轮询（55×60s ＋ 50×70s）期间该仓库持续 `indexing`，到 2026-12-01 19:07:06Z 转为 `admission.status=ready`（fileCount 1404、maxFileCount 100000；`updates.wiki/cards=blocked/incrementalBaselineUnavailable` 是「增量更新」子状态，因尚无基线属预期，不阻断首次 generate）。见 `EVIDENCE-2.md`、`EVIDENCE-3.md`、`preflight-current-3.json`。
- 2026-12-01 19:08Z 生成已受理：`knowledge.operation.start`（`runs=[{domain:"wiki",intent:"generate"}]`，target 沿用冻结的 commit `0115cfe0…`／locale `zh-CN`）返回 `disposition=accepted`，operationId `0f4c1f2a-6d3b-4e59-9a2f-1c7b8d9e0a11`、`runIds.wiki=c01141a9-…`；daemon 随后打印 `knowledge vector index ready`。证据 `op-start-request-1.json`、`op-start-result-1.json`。
- 生成**已跑完并判定成功**（2026-11-30 20:00:56Z → 20:02:29Z，93 秒，5 次执行，`knowledge.page.completed=5`，工具调用 63 次中 **2 次失败**，credits=0）：权威记录是 `D:/AppDataCache/Qoder/qoder-knowledge/diagnostics/runs/wiki/generate/2026-11-30/200056Z-c01141a9/{manifest,summary,diagnosis}.json`，只读复算命令 `node artifacts/20261130T161200Z-repowiki/probe-list-wiki.mjs`。
- 但读取侧寻址对不上，**因此不写「yanban-studyhack 的 RepoWiki 已生成」**：`list_wiki(project_path=…\code\yanban-studyhack)` 默认语言与 `zh` 各读一次都是 `wiki_not_generated`；同一时刻 `list_wiki(project_path=D:\AIC智能体互联)`（工作区根分区）返回 12 个顶层条目的完整目录（项目概览 631 行／快速开始 472／系统架构设计 5 项／核心组件 7 项／协议网关 4 项／Web工作区 442／ACPS基础设施 6／部署与运维 6／API参考文档 4／开发者指南 5／故障排除 606／扩展与定制 4），下钻两级都有真实页与行数。旁证：yanban 分区文件时间戳停在 19:01Z（db 仅 4096B），工作区分区 `wiki.v1.db-wal` 写在 20:04Z。「5 页并入了工作区分区」与「读写寻址键不一致」两种解释本次无证据区分。见 `artifacts/20261130T161200Z-repowiki/EVIDENCE-5.md`。
- **需要你做的**：在 Qoder 知识中心打开工作区 `AIC智能体互联` 的 RepoWiki 标签核对内容（应与上面的目录逐条一致）；若你要的是 StudyHack 子项目专属 wiki，需要把应用工作区切到 `code/yanban-studyhack` 再触发一次生成——是否再做由你定，我不擅自重复触发。另注：本轮 MCP 服务器名从 `plugin:knowledge-center:repowiki` 换成了 `plugin:knowledge-wiki:repowiki`，旧名已不可调用。
- 口径纠正仍然有效：就绪态是 `admission.status=ready`（不是 `allowed`），`indexing` 期间 `operation.start` 会按 `indexingInProgress` 被拒，我没有也不该绕过该门。付费/账户权益变更不由 agent 自行执行。

## 8. 冻结与冻结后例外

- **11-24 历史冻结**：首轮冻结后默认零写入；用户当时显式选择“开窗修并重发”，授权范围仅限透明页内容修正、必要的同批代码修复、重新发布与公网验收、离线 Phase 0 诊断（不改运行时模型、prompt 或判定规则）。
- **2026-11-30 当前亮点页发布状态**：`APP_VERSION=0.2.1-roadshow`，action `d45b463b-9aeb-4f67-b8c1-4f94daac12cd`／publish operation `01a22baa-6fe7-77f5-8b2d-b985a0ab214b`，入口 `/assets/index-Bi4MwXxQ.js`；发布前闸 `artifacts/20261130T083804Z-verify/manifest.json` overallRc=0，949/949（86 文件）、216/216×22 suites、Deno 9/9、断言 5/5、capture 40。亮点页专项 8 sections、3/3 图、wheelDelta=344、返回可用、errors=[]，5 截图逐张 Read；当前入口与本地 dist 逐字节一致。
- **当前验收边界**：当前 action 已验资产身份、亮点页滚动及完整示例/真实检索/比较/导出/刷新/追新；`artifacts/cloud/20261130T090950Z/evidence.json` 与 `artifacts/cloud/20261130T091423Z/evidence.json` 分运行证明真实检索均 12 篇、空摘要 1、full/complete，真实比较均 10/16、未知 6，真实导出未知格 6/6，引文探索 27 行，排除后追新增 0/已排除 1。429 源同版本地生产路由负控 PASS，但公网真实配额耗尽未验证。历史 T15 `96c230e6-91b2-4ff7-b03e-0808c05cc875`／`/assets/index-BOz3e-sa.js` 的 889/889、215/215×22、`125434Z`/`132120Z` 业务读数与 `125940Z` 签收产物全部只作历史，不能冒充当前成绩。
- **当前材料与人工门**：当前亮点页发布版 58 帧、专门彩排/录像/离线包未重出；T15 58 帧人工 verdict 全 pending、freeze BLOCKED，71 文件包只属 T15 且 Function 非发布时快照。历史人工签收不能代替当前版，也不自动 approved。三人认证、作者信息与论坛发帖已留痕；5 名学生、人工口播彩排×3与离线回退仍未闭；引文探索 27 行已验，429 源同版本地生产路由负控 PASS、公网真实配额耗尽未验证；无运行时 RSI。
- 唯一后续例外：12-01–07 初筛若入围通知含修改意见，48h 内响应补丁——**此项仍须你显式授权**我才动。

## 9. 历史发布身份（只作过程证据）

- **2026-11-29 T15 完整业务运行（历史）**：入口 `/assets/index-BOz3e-sa.js`，action `96c230e6-91b2-4ff7-b03e-0808c05cc875`／publish operation `01a2275e-1e59-7d23-b62a-22c128a2869b`；`artifacts/20261129T114931Z-verify/manifest.json` 为 889/889（77 文件）、215/215×22 suites、Deno 9/9、断言 5/5、capture 40，121800/134794 B gzip、dist 18。`artifacts/cloud/20261129T125434Z/evidence.json`：示例 8/12、未知 4、证据抽屉、示例导出、真实检索 12 篇（degraded/partial、空摘要 5）、4 篇比较 5/16、未知 11、刷新恢复 12 篇、追新 0 新、3 并发 3/3。`artifacts/cloud/20261129T132120Z/evidence.json` 为另一次运行：比较 7/16、未知 9、真实 CSV/项目包未知格 9/9 一致、排除后追新增 0/已排除 1；两轮不合并。`artifacts/20261129T125940Z-v5-t15-signoff/` 的 58 帧已由 agent 逐张 Read，但人工 verdict 全 pending、freeze BLOCKED；71 文件离线包 Function 非发布时快照。历史人工签收不能代替当前亮点页发布版。
- **更早 pre-grip 画布发布（历史）**：action `fe56874e-71eb-40a9-8951-db7346fd3cec`，入口 `/assets/index-DxsVdVew.js`；仅作画布交互演进身份，不作为当前拖拽或完整业务证据。
- **2026-11-29 D4 故障与恢复（历史）**：`artifacts/cloud/20261129T101700Z/evidence.json` 为 Function 缺 `bundle.eszip` 的失败轮；`artifacts/20261129T124000Z-v5-d4-material-truth/search-probe-summary.json` 与 T15 `20261129T125434Z` 回执证明历史恢复。恢复轮真实检索 degraded/partial，不冒充当前亮点页发布版。
- **2026-11-29 B9（历史）**：入口 `/assets/index-B9PV6lrU.js`，action `259940b4-0242-4b72-a7e9-f8622ccaf49b`，publish operation `01a22690-047a-74f2-86f0-1ac594873326`；878/878、215/215×22、120977/133944 B gzip。`artifacts/cloud/20261129T091028Z/evidence.json` 的 12 篇、5/16、3 并发只对应 B9，不是当前拖拽发布。
- **2026-11-26**：入口 `/assets/index-CBIGiyax.js`，action `b7db14da-b99d-40f1-b86f-f646c40cb5cf`，publish operation `01a21491-2a8e-7250-bd29-509f73224244`；762/762、769/769、160/160×14，105428/115668 B gzip。相关 52 帧、彩排、录像与离线包只绑定该历史轮次。
- **Bf**：入口 `/assets/index-BfUIrr7C.js`，action `6a0350f4-15b5-4db9-98dc-0d12b59e16bf`，publish operation `01a20cd7-617e-77e9-9f1a-1d5c989c7716`；672/672、113/113×12。其 53 帧与材料只作历史。
