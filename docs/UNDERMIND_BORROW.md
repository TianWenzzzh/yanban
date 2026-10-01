对标日期：2026-09-30（竞品 undermind.ai）｜本文更新：2026-10-01，轮 183—198

一手证据在 `输出/证据/undermind/`（用户实拍截图 + 无障碍树快照，不进 git）。官网原句逐条标在下面。
本文只记**信息架构与交互契约**层面的取舍：配色、插画、文案一律没抄（任务书 §5 第 7 条）。
每条语句标可信度：**〔实测〕**=有命令 + 退出码 + 读数/截图可出示；**〔已实现待测〕**=代码在盘上但没有跑通过带读数的验证；**〔推断〕**=只有推理，没有测量。

一句话结论：**undermind 值得借鉴的不是它的界面，而是它把"检索意图"和"证据底座"当一等公民来呈现。**
我们最强的东西（接地判定、硬闸门、带出处的记忆）它没有；它最强的三件事（改意图再检索、引用回溯到原文、
证据数看得见）已经落到我们这里并验完（B3、B2、B1）。剩下的差距是**读侧的回收站视图**与**对外被调用的端到端读数**。

本文不抄受管数字（用例数、线上 build 一律现读 `docs/RUNTIME_STATE.md` 与 `check_cloud_drift.py`）。

---

## 逐条判定（U1—U14）

### U1 三栏工作台（左图书馆 / 中对话 / 右结果面板）—— 部分借鉴，没照抄
- 研伴是「对话 + 右面板」两栏，窄屏把右面板收成抽屉。〔实测〕390 档横向溢出 0、输入框仍在（CDP 判据，见 `docs/screenshots/` 里各轮 `*_390.png`）。
- **借鉴了**：三栏的信息分工——结果不靠弹窗承载，对话区与结果面板各司其职。
- **没借鉴**：把"图书馆"做成常驻左栏。〔推断〕左栏已被项目/历史导航占用，再塞一层会把对话挤窄；更决定性的是用户 2026-09-30 的硬约束：**最终形态是梧桐上被调用的智能体**，不是给人长期驻留的工作台，为驻留设计的容器层级不值得付代价。

### U2 证据底座计数条（`33 PDF · 66 摘要 · 1 深度搜索 · …`）—— 借鉴了（B1）
- 落点：`dialogue_manager` 一处算完，同时进 **meta 和 done**（两条路同源），前端只渲染，不自己算、不抄常量。
- 〔实测〕判据 `tests2/test_evidence_basis.py`（含"改桩值读数跟着变"的参数化正对照）；植入负控见轮 183 的 `输出/_scratch/plant_r183_basis.py`（PLANT PASS，按字节还原）。
- **刻意比它诚实**：后端给 null 的格子显示「未记录」而不是 0。〔实测〕配了专门植入（把字段改成 None）证明界面不会把"没测过"演成"零条"——这正是这类计数条最容易骗人的地方。

### U3 搜索前先"拟定深度搜寻"—— 借鉴了（B3）
- 落点：`companion/intent/search_plan.py` + 对话区上方一张可编辑卡（主题 / 起始年份 / 开放获取）。
- **改的是意图，不是提示词**：卡上检索式由后端 `_query_from_intent` 派生，前端不许自己拼。〔实测〕`tests2/test_search_intent_card.py`；植入 `输出/_scratch/plant_r184_plan.py`（九条全红在自己名下）。
- **比它多做的一步（诚实性）**：判据要求卡上每颗槽位都**点名哪个文件读它**才许摆上去——这份登记表在
  测试侧（`tests2/test_search_intent_card.py:157` 的 `READER_FILES`，逐条 assert 那个文件里真有那颗 needle），
  不在产品里；所以它是**闸门**而不是运行时能力。因此简报里点名的「排除项」我们**故意没上卡**——
  没有任何检索/排序通道读 `rejected_directions` 去筛结果，摆上去就是一个"看起来能控制、其实什么都不控制"的开关。
  〔实测〕这条缺席由 `test_rejected_directions_has_no_retrieval_reader_yet` 钉住：哪天 engine 真读了它，
  那条用例就会红着提醒把槽位加上。
- 🔴 **口径差异，交回拍板**：验收②原话是"没点启动之前绝不发检索"，落成的是「预览与改槽位阶段零外呼」，**没有**强制一次阻塞式「启动」点击。〔实测〕支撑读数是轮 40 的 n=36 盲评（"澄清轮也查一轮"胜率比不查更差），且 6 条既有用例依赖自动检索。**这是改了验收，不是过了验收。**

### U4 深度搜索完成卡 + 每篇「100%」相关度徽章 —— 借鉴了卡，**没借鉴徽章数值**
- 命中数、入库数、检索耗时都在 U2 那条计数条里。〔实测〕
- **没借鉴**"100% 相关度"。〔推断〕我们的相关度是 provider 原始分 + 启发式，**没标定过**；把内部分数印成"100%"就是给用户一个看起来精确、实际无据的数字，任务书 §5 第 4 条直接禁止。要上百分比，先要有"这个分数对得上什么"的读数。
- 短码（`Che26`）与折叠按钮：没做。〔推断〕版式糖，不携带新信息。

### U5 内联引用可追溯到原文 —— 借鉴了（B2），且我们比它更严
- 落点：点角标 → 右栏调 `/cite/context`，显示**撑住这句话的原文片段**（含出处与页/节），三态由后端一处判（`router.cite_context` 的 status）。
- 〔实测〕三态各自文案由 `tests2/test_cite_three_states.py` 覆盖；截图 `docs/screenshots/r183_cite_grounded.png`、`r183_cite_gap.png`、`r183_cite_gap_390.png`（都亲眼看图）。
- 〔实测〕轮 198b 把这一条**重新量了一遍并落盘**：新仪器 `输出/scripts/ui_verify_r199b_cite.mjs` 12 条判据全绿、INSTRUMENT_RC=0（读数 `输出/_logs/r199b_cite_three_states.log`）。旧仪器 `输出/scripts/ui_verify_r183_cite.mjs` 今天已经驱动不了这版界面——它把字打进页面上第一个 input，而 composer 那颗占位符是「说说你想研究什么…」的输入框并不是第一个，结果一次消息都没发出去，那 12 条红全是仪器自己的错（废读数留在 `输出/_logs/r199b_cite_three_states_run1_instrument_drift.log`，没删）。图 `docs/screenshots/r199b_cite_grounded_1280.png` 与 `docs/screenshots/r199b_cite_gap_390.png`，两张都亲眼看过且字节数不同（154660 / 38521，不是同一画面重拍）。判据里有三处是旧截图证不到的：① 角标**按前文内容定位**而不是按第几颗——实测交付的三颗 href 全是 `#paper-1`，按编号点必然点回第一句；② 三态互斥——同一时刻屏上恰好只有 1 格 cite-*，切态不许留旧格；③ 页码那格必须 `cite-page` 与 `cite-page-missing` 恰好一个在场（本轮量到的是「没定位到页」那一支，因为夹具那段依据来自摘要、不在 PDF 正文里）。夹具与关停由 `输出/_scratch/run_r199b_cite.py` 管：端口 bind(0) 现取、收尾 PID 只从 netstat 的 LISTENING 行取、事后复查该端口已空（轮 199 那次「kill $! 杀的是包装进程」的端口事故不再复现）。
- **它没有而我们有的**：`true_gap` 强制写成"这句目前没有文献支撑"，**禁止**用相关度徽章掩盖；假角标在交付前被 `mentor.violations`→`repair()`→确定性清洗链处理，每轮开火记在 `intent.extra["gate_fires"]`。〔实测〕
- 〔实测〕如实记一条天花板：**misnumbered 这一态在 live 路径拿不到截图**——`renumber_citations` 会在交付前把强重合那颗角标改指到正确论文，现场只见到 grounded / true_gap；misnumbered 只有用例层证据。

### U6 结果表是工作表 —— 借鉴了（B4，轮 185），并修正了任务书里两处过时判断
现读结论（file:line 级）：列排序、RIS/Bib 导出、行内 favorite/rejected **早就在**（`Companion.tsx` 的 `sortBy` 与导出按钮、`router.paper_export`）。任务书 §3 表里"缺列排序、Export、行内收藏"这半句不成立，本轮按实况改口。真正缺的、也是本轮补的是四件：

| 缺的东西 | 为什么算缺陷（不是"没抄它"） | 状态 |
|---|---|---|
| `cite.py` 文件头承诺 CSV，但 `format=csv` 从来不存在 | 文档说了没实现的东西＝要防的自欺 | 〔实测〕补 `to_csv` + `CSV_COLUMNS`，400 时把支持格式说全 |
| **导出忽略筛选**：表里筛剩 1 篇、下下来是整库 | 用户以为下的是"这批"，实际是"所有" | 〔实测〕`paper_export` 接筛选参数，与 `visible_papers` 同一实现 |
| 排序同值不点名二次键 | 输入顺序随入库时间变 ⇒ 同一份料两次打开顺序会抖 | 〔实测〕后端与前端都补 id→标题 的二次键 |
| `<label>` 把两颗 select 一起包住 | 点排序下拉会被转发成勾选"只要 OA"，静默改筛选 | 〔实测〕label 只包自己的控件 |

- 〔实测〕判据 `tests2/test_results_table.py`；植入七条 `输出/_scratch/plant_r185_table.py`。
- 🔴 仪器自己错过一次：植入锚点用 `\n` 写而 `router.py` 是 CRLF ⇒ 锚点命中 0 次，"导出忽略筛选"这条最该咬人的闸门差点被读成"已验证"。现在锚点按每个文件真实行尾自适应。

### U7 独立 PDF 阅读器（页码 / 缩放 / 书签 / 多标签）—— 没借鉴整体，只做子集（B5，轮 185）
- 做的是"点引用 → 滚到该段并高亮 + 顶部显示第 N 页·章节名"，**不叫阅读器**：〔实测〕我们没有自绘整页——`webui/src/pages/Companion.tsx:1479-1480` 是 `<iframe src=…#page=N>`，上面 1477-1478 那两行注释就写着「页码跳转交给浏览器自带的 PDF 视图（#page=N）」。🔴 轮 198 改口：本文那句「没有整页渲染与缩放」把「我们没实现」说成了「没有」——缩放/搜索/选中是**浏览器原生 PDF 视图**给的，`docs/PDF_READER.md` 那句一直是对的（两处口径打架时该收窄的是这份新文档，见未决第 11 条）。
  〔实测〕三张截图都亲眼看图：`docs/screenshots/r185_pdf_grounded.png`（命中并高亮）、
  `r185_pdf_drawer.png`（抽屉态）、`r185_pdf_missing.png`（PDF 没缓存时退回"全文检索"而不是静默）。
- 〔推断〕不做整体的理由：整页渲染要引 PDF.js 级别的东西，收益是"看着像它"，成本是多一套状态同步；而 B2 已让"追溯到原文"在文本层闭环。

### U8 三个视图（结果总结 / 搜索目标 / 时间线）—— 前两个有等价物，"时间线"没借鉴
- 「搜索目标」与 U3 的意图卡是同一件事，已做。〔实测〕
- 「结果总结」≈ 报告五节契约（`conversation/report.py`）。〔已实现待测〕这里说的"等价"是功能对照，不是同一实现。
- **没借鉴「时间线」**。〔推断〕它对应官网 "notifies you with important updates"，前提是**有新文献进来时能主动通知**——我们没有跨会话的定时检索通道，做出来是一条永不发火的空壳。

### U9 建议下一步 chips + 显式技能标签 + 常驻记忆 —— 借鉴 chips 与记忆，没借鉴"技能标签"
- chips 已有：`companion/conversation/interview_agent.py` 的 `CHIP_OPTIONS`，"每颗 chip 必须填上自己那个字段"由 `tests2/test_user_goal_slot.py` 钉住。〔实测〕
- 记忆已有且**比它透明**：`companion/memory/user_memory.py:98,112` 每条画像值带 `project` 出处，面板把它印出来（`webui/src/pages/MemoryPanel.tsx:111-113`："本项目里学的"／"来自 X"）。〔实测〕判据 `tests2/test_user_profile_memory.py`。
  🔴 边界改到轮 191 的形状：**对话记忆列表**每行也印出处了——`episodic_memory.source_label(kind, detail_json)` 是唯一一份「谁写的」表，`/memory/{pid}/all` 用它装配 `source`，面板只负责印；库里查不到的行如实显示「无出处记录」。〔实测〕判据 `tests2/test_memory_source.py`、植入 `输出/_scratch/plant_r191_memory_source.py`、CDP `输出/scripts/ui_verify_r191_memory_source.mjs`（含「改库里 detail ⇒ 屏上跟着变」的 tamper）。召回侧（本轮参考了哪几条）本来就有：`_used_memory` 随 SSE 发 `used_memory`，`Companion.tsx:844-852` 渲染成
     「研伴这轮参考了 N 条记录」——轮 191 我把这里写成"两处口径没对齐"，轮 192 已经把它对齐了：面板徽标、面板出处、对话区召回行三处现在都读后端 `episodic_memory` 同一张表（`SOURCE_TAG` / `SOURCE_WHO`），前端那张 `KIND_LABEL` 已删除并由闸门钉住不许长回来。
- **没借鉴**用户气泡上"技能要求：头脑风暴一份报告"这种技能标签。〔推断〕我们的工具是服务端按意图分类选的，不是用户点名的；做成标签会暗示"你点了我才做"，与 B7 想给的"发送前可见可拒"是两回事——B7 用真话版替代它。

### U10 写报告前先讨论两个编号问题 —— 借鉴了（B6，轮 186 实现）
- 落点：`companion/conversation/report_brief.py` + `GET/POST /companion/report/{pid}/brief`。两颗问题（用途：找 gap / 比方法；范围：只写这批 / 允许点到相邻方向），**每颗选项必须自带 effect 且 effect 被逐字拼进 `report.build_prompt`**——所以这张卡里没有一颗装饰开关；没答过 ⇒ `prompt_block` 返回空串，不拿默认偏好冒充学生说的话。
- 跳过走 `note_skip` 记 `skipped=True`，与"从没问过"（extra 里没这颗键）是两种状态；答过再跳过会清掉旧答案——最后一次动作说了算。
- 〔实测〕验收①：`tests2/test_report_brief.py`（每颗选项都点名一节、同题两颗选项不许说同一句话、回答真的改变发出去的提示词、五节契约在两条路径都不破、三态可区分、跳过幂等、预览与记账零模型调用）；13 条植入（实测 输出/_scratch/r186_plant_run2.log） `输出/_scratch/plant_r186_brief.py`（PLANT_RESULT=PASS）；CDP 判据在网络层看得见"先 POST /brief 再 POST /stream"（`输出/scripts/ui_verify_r186_brief.mjs`，第 4 跑 27 条判据全绿（实测 输出/_scratch/r186_cdp_run4.log））。
- 验收②（改前/改后各 6 份报告同口径比"分节接地中位"与"相反证据率"）：〔实测，读数另立文件〕跑法与预登记判据写在 `输出/scripts/probe_b6_paired_r188b.py` 文件头；逐对读数在 `输出/_scratch/r188b_b6_paired.jsonl`，汇总与 CI 在 `输出/_scratch/r188b_b6_paired.log`。**本文不抄这份数（抄本必漂）**；结论口径按预登记：CI 含 0 就写"未证明"，点估计偏向哪边都不算变好。

### U11 composer 上的工具可见可摘除 —— 没借鉴外观，借鉴契约（B7，轮 187）
- 不抄 "Remove Deep search" 那颗 chip 的形状，采纳它的契约：**发送前**列出这一步会做什么（`dialogue_manager.CHAT_STEPS` 一份表，router 与前端都从这里读），哪颗可拒由后端 `optional` 决定。〔实测〕`tests2/test_companion_steps.py`；15 条植入 `输出/_scratch/plant_r187_steps.py`。
- 关键诚实性：勾掉检索 ⇒ 真的一次外呼都不发，且回复必须带"本轮无文献依据"。〔实测〕哨兵用「只 bind 不 listen」的端口证明零外呼；**拒绝与故障是两条不同文案**（`search_note` 与 `search_error` 两个键），不会把用户的"不查"演成系统的"查不动"。截图 `docs/screenshots/r187_*.png`。

### U12 整个产品对外是一组命名工具 —— 借鉴了（B8，轮 188）
- 落点：`companion/api/tools.py` 一份 SPEC（55 条命名工具）+ `docs/TOOLS.md`（只指源码，不抄参数）+ `GET /companion/tools` 现从路由表取 method/path。〔实测〕`tests2/test_tool_table.py`（条数现读那份文件，本文不抄——抄一份就会漂一份）：双向对账、非空守卫、路径不得是抄本、内部工具恰好是那两条半截鉴权路由、不许出现用量/身份类措辞；轮 198 又加了两条——文档里点名的每条 URL 都要**在跑起来的服务上问得到**（GET 判 404），以及一条「改个名必须红、真存在的不许冤枉」的对照。植入：`输出/_scratch/plant_r188_tools.py` 与 `输出/_scratch/plant_r198_two_gates.py`。
- 这条与"要在梧桐上作为被调用的智能体"方向一致。✅ 轮 197 把「清单里真有一颗能被调」这一半补上了：Leader 上加了一条**被审计的** `POST /rpc`（派发层 `code/yanban/tool_rpc.py`），线上容器内真调 `list_tools` 一次 ⇒ 审计文件由 0 条变 1 条、caller 就是我发出去的 senderId（读数 `输出/_logs/r197_leader_rpc_live.log`，LIVE_RC=0）。🔴 仍缺的一半：调用方是**容器自己**；「从 gateway/AIP 那边由别的智能体打进来」依赖 `code/yanban` 之外的接线，**没做**，见 §6 那条云端线与下面未决第 1、2 条。

### U13 Workspace + Invite —— **明确不借鉴**
用户 2026-09-30 补充："不要有账户或者'消费'相关东西出现，最终是要在梧桐平台上作为调用的智能体。" 加上任务书 §5 第 5 条（整套 API 无身份层，`/users/{uid}/profile` 的半截鉴权不碰），多人共享空间需要的是**会话/身份设计**——那要人拍板，不是我顺手能加的。〔推断，但由上面两条硬约束决定〕

### U14 软删除（View deleted items / View deleted chats）—— 写侧 + 读侧都有了（轮 190）
- 〔实测，指现状〕`paper_memory.record_feedback` 支持 `rejected`，`list_papers(status=)` 与 `paper_export` 都能按状态取——"排除后还能捞回来"的**数据层**具备。
- 〔实测，轮 190〕**读侧补上了**：`Companion.tsx` 的 `loadExcluded()` 向后端要 `?status=rejected` 那份名单（计数**不从 papers 前端自己数**——换一轮 done 事件那批就可能不再回来，自己数会数出 0），开关 `已排除 N 篇 · 查看/收起`、回收站框里逐条给「标题 +（当时写的：理由）+ 恢复」，卡片按状态换按钮（rejected → 恢复）。判据 7 条 `tests2/test_trash_view.py`、植入 5 枚全开火、CDP 24 条判据 VERIFY_RC=0（第 1 跑 21 通过 + 2 不成立 ⇒ RC=3，读数 输出/_scratch/r190_ui_verify.log；改后第 2 跑 24 全绿 ⇒ RC=0，读数 输出/_scratch/r190_ui_verify2.log），图 `docs/screenshots/r190_trash_1280.png`／`r190_trash_restored_1280.png`／`r190_trash_390.png`。🔴 没有做成「另一个视图」：被排除的论文仍留在结果表里（带 `rejected` 徽章），回收站是**入口**不是**过滤**——轮 190b 把这句话量实了：排序那条真的排掉了（0.05 分 +「已降权」），导出/导图/报告池没排掉，逐条读数见未决第 3 条。

---

## 未决（只有"做了"没有"验了"的，全部列在这里）

1. **B8 验收③**：✅ 「用清单里的一颗真调一次并留下 `amp_access_*`」这一半在轮 197 拿到了——Leader 的 `POST /rpc` 派发的就是 `tools.dispatchable()` 现算出来的名字，线上容器内调 `list_tools` ⇒ HTTP 200、审计文件 0→1、caller 是真实 senderId（`输出/_logs/r197_leader_rpc_live.log`，LIVE_RC=0）；更早那次 literature 容器的同形状读数在轮 189b。🔴 仍缺的一半没变：调用方始终是**容器自己**，平台侧真实外部调用还没发生（`wutong_call_volume.py` 的外部计数仍是 0），所以这条**不算**「已被平台上的别的智能体调到」的证据。
2. **B8「让网关与 AIP 从同一份清单取」——未做，且上一版的理由写错了（轮 189e 现读纠正）**：〔实测〕网关侧**没有**第二份写死的工具表可去重：它的表来自上游发现（`gateway/registry.py:238` `await session.list_tools()`、`:227` `skills_to_tool_shells(card.skills)`，目录键加 `{ns}__` 前缀 `:265`），所以「单一清单」在网关这一侧本来就成立。🔴 缺的是**上游指向**：`gateway/config.container.toml` 中 `ns = "yanban"` 的唯一上游是镜像内置的 `demo_mcp_server.py`，它对外的 `literature_search` / `summarize_paper` 返回拼字符串假条目（该文件 16—30 行），且整个 `code/mcp-aip-gateway` 没有任何一处 import `companion.api.tools`（`git grep` 命中 0）⇒ 2.0 的词表今天对网关不可见。修法需要拍板：把 2.0 的 `GET /companion/tools` 登记成一路 MCP/A2A 上游，让网关注册表靠发现机制读到它——**不**在网关里再抄一份名字。
3. **U14 读侧视图**：✅ 入口做了（轮 190），「排除到底排掉了什么」轮 190b 量清了——`输出/scripts/probe_rejected_scope_r190b.py` **RC=0、十个落点全部量到**，读数 `输出/_scratch/r190b_rejected_scope.log`。〔实测〕**排掉了的只有排序**：被排除的那篇走 `_intent_feedback`+`_attach_reasons` 得 0.05 分、理由含「你之前标过不相关，已降权」，恢复后回到 0.6 分且那句理由消失（⇒ 回收站文案「恢复 = 它会重新参与下一轮排序与推荐」有程序支撑，不是装饰）。〔实测〕**没排掉的四条**：结果表默认名单、前端那颗不带 status 的 CSV/RIS/BibTeX 导出、导图料集（`plugins.filter_papers` 只在显式给 `only_status` 时才按状态筛）、报告可引用清单（`report.citable_papers` 只剔无标题的）——同一条导出 URL 手动加 `status=recommended` 就从 3 行变 2 行，所以后端能力早就在，缺的是前端没传这颗。〔实测〕再跑一轮不会把排除状态冲掉（`save_many` 命中同标题只 `continue`）。🔴 剩下的是**口径没拍板**：要不要让「不感兴趣」真的把论文从导出/报告/导图里拿掉——那是产品语义决定，本轮不顺手改（改了就等于替用户决定「排除」有多强）。
4. **U9 记忆标签/出处**：✅ 口径已统一（轮 192）。轮 191 记的"两处口径没对齐"里，第①件已闭合：`episodic_memory.SOURCE_TAG`（短徽标）与 `SOURCE_WHO`（那句"谁写的"）是**唯一**两张表，面板徽标、面板出处、对话区召回行三处都从这里取；前端那张 6 键 `KIND_LABEL` 已删除，并由 `tests2/test_memory_tag_single_source.py` 钉住（`KIND_LABEL` 零命中 + 后端文案不许出现在 `webui/src`）。召回载荷同时带上 `kind`（给「不再引用」这类逻辑匹配用）与 `event_id`（事件行才有，聊天行如实为 None）。🔴→✅ 第二件也已闭合（轮 193，〔实测〕本地夹具 CDP 13 条判据 RC=0）：从「本轮参考了这条」跳／滚到记忆面板里的同一行做了——召回清单里每条带库内 event_id 的行多一颗「看这一条」（聊天行的 event_id 如实是 None ⇒ 按「必须是数字」决定摆不摆，不给点了没反应的假控件），点它切到记忆页、把那一行滚到视口中间并加 ring 高亮；**身份只认库里那行 id**（`m.id === focusId` 一处决定 ref／testid／高亮），文本相同不算同一条——「不再引用」正是按文本挡的，两处口径不许混。清单里没有这一行时不静默：明说「这条不在当前清单里」，并给出两种可能原因（本轮刚产生、或不在最近 40 条之内）。7 条用例＋7 条植入各红在自己名下（字节还原 sha 一致），两张图亲眼看过（`docs/screenshots/r193_focus_1280.png`／`r193_focus_390.png`）。〔实测·线上（轮 192c）〕这一列在**部署之后那份进程**里也拿到了：只读探针 `输出/scripts/probe_cloud_memory_tag_r192c.py` 经 `run_cloud_probe.py` 在 yanban-leader 容器内跑 ⇒ **RC=0，14 条判定全绿**，真 HTTP GET `/companion/memory/5c86d3bf1c8c/all` 出 17 行、每行 tag 都等于容器那张表算出来的、英文 kind 泄露 0、库字节 mtime+size 前后逐位相同（日志 `输出/_logs/r192c_cloud_tag2.log`）。🔴 它闭合的只是「线上有没有这一列」；跳转这一半（轮 193）的界面判据**只有本地夹具那一份**——线上部署之后没有在那台浏览器里真点过一次，所以「线上点了会高亮同一行」这句仍是〔推断〕、不记成〔实测〕。U9 到这里只剩这一格。
🔴 这条未决本身也是被推翻过一次才写对的：我上一版在这里写"没有透到 SSE/前台"，那是只看计算点（`_mentor_kwargs`）没看出口点就下结论——同一类错误（核实现状没核到出口）第二次犯，改口的过程记在 RUNTIME_STATE 轮 191 那条末尾。 🔴 同一类错误的第三次（轮 192 抓到，代价是文档里一句读数作废）：轮 191 那份出处普查的**分母**里，648 条 `user_note` 全是 `tests2/test_dialogue_llm.py` 那条记忆用例每跑一次写 7 行攒下来的〔实测〕——库里 756 行全在 `t-memory-cap` 名下，而该项目连 `projects` 表都不在。所以「大多数行如实显示无出处记录」这句在**真实数据**上并没有被证明过：已修（用例改走临时库，跑完 117 条用例后本地库 sha256 与行数一字未动；`tests2/test_suite_integrity.py` 钉住「写库必须重定向 DB_PATH」），但旧那句读数按作废处理，要这个数得在新闸门下重新数一遍。
5. **B3 验收②的口径**：实现成"预览/改槽位零外呼"，不是"必须点启动才检索"——改验收，不是过验收，交回拍板。
6. **B6 验收②只到"读数落地"，不到"变好"**：预登记判读是 CI 含 0 ⇒ 写"未证明"；本文不预支结论。
7. **§6 遗留**：✅ 首句已过期并改口——轮 189d 那份「未全绿」是我自己的仪器缺陷（批量脚本按 `<svc>_partner` 猜模块名、又假设每颗都定义 PORT），修完仪器之后轮 194 把五路都读回 RC=0；`mcp-gateway` 是**按构造没有**一条会计数的 /rpc（没有那条路由可审，不是没做完），它的 RC=2 不算失败（逐服务读数见上面收尾链轮 194—195 那条）。🔴 仍未闭合的是同一件事的另一半：调用方都是**容器自己**，梧桐平台上别的智能体还没真调过（`wutong_call_volume.py` 的外部计数为 0），所以这条不等于『已被平台调到』。
8. **「整套 API 还没有身份层」这条理由只走了一半（轮 198 完成审计抓到，交回拍板，§5 第 5 条罩着它）**：〔实测〕`companion/api/tools.py:76` 把 `inspect_user_profile`／`forget_user_profile` 标 internal，理由就是没有身份层；同一条理由没落到 `read_user_memory`（`companion/api/tools.py` 里那条 → `companion/api/router.py:519 def memory_snapshot(user_id: str)`，按一个 user_id 读**画像加各项目记忆**），它既在对外清单里也在可派发集里。〔实测〕可派发 20 颗里 15 颗按 `project_id` 取数、1 颗按分享 `token`（`read_share_link`），走的都是同一条无鉴权的 `/rpc`（读数 `输出/_logs/r198_measure_gate_inputs.log`）。两条路都要人拍板：要么把这条理由走到底（那颗一起 internal），要么明说「任何拿得到 user_id／project_id／token 的调用方都能读」是产品语义——我不替这个决定，也不顺手改。
9. **Leader 这条 /rpc 在 trusted 下没验过（轮 198 复核，评审员的一条被我改窄）**：〔实测〕`tests/test_identity_mode_unit.py:69` 已经钉住「trusted 下伪造 senderId → -32009」，所以「trusted 分支零用例」这句**不成立**（那位评审员只搜了 `tests2/`）。真实剩下的是一小截：`tests2/test_tool_rpc.py:40` 只跑 `identity_binding_enabled=False` ⇒ **这条新入口在 trusted 下会不会拒**没有用例；另有一处默认值不一致：`tool_rpc.install` 默认 False 而 `partner_base.add_audited_rpc_router` 默认 True（`leader.py:57` 显式传 `_identity_binding()`，所以今天不被默认值坑，但两颗默认值迟早会骗到下一个人）。补法：给 tool_rpc 补一条 trusted 分支用例（要桩 `request.state.peer_aic`）。
10. **B6 验收② 那把尺子本身没有分辨力（轮 198 回读 r188b 逐对读数）**：〔实测〕12 份报告里 **10 份顶在接地 1.0**、p5 两臂都在 0.0（地板），唯一有差别的是 p1（skip 1.0 vs answered 0.667）⇒ 配对均值差 −0.055、CI 上界恰好 +0.000，全由一枚对决定（`输出/_scratch/r188b_b6_paired.log`）。所以「未证明」里有一部分是天花板，不只是 n=6。另：arm A 是「简报记跳过 ⇒ `prompt_block` 空串，与 B6 上线前逐字等价」，这就是 §4 要的改前/改后两臂，理由只写在探针文件头，这里补一个指针。要真判 B6 有没有让报告变好，得换一把不会饱和的尺子或加大 n，**不是把「未证明」改写成「有效」**。
11. **PDF 两份文档互相打架——已结案，改的是新文档**：见上面 U7 那条改口。〔实测·亲眼看图〕`docs/screenshots/r185_pdf_grounded.png`：右栏黄色高亮整句 +「出自这篇的PDF·experiments · 第 3 页」；同屏顶部「库内 PDF 0」是**夹具现象**（桩直接给 span 与页码、不落缓存文件），与 r187/r190/r191 的「引擎返回 3 · 入库 0」同族，不读成产品结论。
12. **计数条把上一轮的数报成「这一轮」——轮 198 坐实、轮 199 修好（改前改后各一份同支探针读数）**：〔实测〕只读探针 `输出/_scratch/probe_r199_basis_staleness.py`（临时库、桩掉引擎、一个真检索都不发），读数 `输出/_logs/r199_basis_staleness_v2.log`：**REPRO=CONFIRMED、PROBE_RC=1**——R1 真检索那一轮外呼 1 次、读出「引擎返回 2 · 入库 2」；R2 勾掉检索那一轮**外呼 0 次**，四个本轮读数却与 R1 逐字相同 ⇒ 顶部那行「这一轮踩在多少料上」（`webui/src/pages/Companion.tsx:744-747`）印的是**上一轮**的数，与同一屏那句「本轮没有文献依据」自相矛盾。成因已在代码层量到：`evidence_basis`（`companion/conversation/dialogue_manager.py:395-412`）无条件读落库的 `intent.extra`，而 `_diagnose`（`:200-214`）只做 `extra.update(kv)` 覆盖、从不清空；勾掉那一轮（`:252-256`）更是一个字都不写。〔实测〕同一份读数顺带否证了探针自己的假设：同项目里第二句普通追问「在吗，我有件事想请教」实测**仍发外呼**（意图在第一轮之后已经成熟，`still_clarifying` 不再成立）⇒ 真实存在的「这一轮没查」只有两条——用户勾掉、与意图未成熟时的反问轮；后者由 `tests2/test_evidence_basis.py` 那条新项目用例覆盖，而它只覆盖了「extra 本来就空」，**没覆盖「先查一轮、再没查」**。修法已落地（轮 199）：turn 级标记「这一轮真发过一次检索」（检索抛异常也算发过——那五个数是真的 0），`evidence_basis` 没见到标记就把那五个本轮级读数返回 None——复用 B1③ 已有的「未记录」语义，不新增第三种读数；库内两格是项目级计数，保持真读数。〔实测〕同一支探针改前改后各跑一遍：改前那行是「外呼 0 次却读出与上一轮完全相同的四个数」（REPRO=CONFIRMED、PROBE_RC=1，输出/_logs/r199_basis_staleness_v2.log），改后那四个读数都是 None、库内两格仍是整数（REPRO=NOT_PRESENT、PROBE_RC=0，输出/_logs/r199_basis_after_fix.log）；判据那条用例见 `tests2/test_evidence_basis.py` 里 `test_a_round_without_search_does_not_report_the_previous_round`。 植入 2 枚各自红在名下用例（M1_round_keys_always_read_extra 红在 ['test_a_round_without_search_does_not_report_the_previous_round']；M2_library_counts_blanked_too 红在 ['test_a_clarifying_turn_reads_as_none_not_zero', 'test_a_round_without_search_does_not_report_the_previous_round', 'test_library_counts_abstracts_and_cached_pdfs']）；基线未植入 RC=0 且零红，按字节还原自证 {'dialogue_manager.py': True}，还原后复跑 RC=0 零红（读数 输出/_logs/r199_plant_basis_round.log，PLANT_RC=0）；CDP 判据 13 条（✓13／✗0）判读：全绿 ⇒ RC=0——勾掉那一轮那五格在**画面上**读成「未记录」且逐格不等于放行轮那几个数，库内两格仍是整数，同屏那句「本轮没有文献依据」还在（读数 输出/_logs/r199_cdp.log，图 docs/screenshots/r199_declined_1280.png 与 docs/screenshots/r199_declined390.png，两张都亲眼看过且字节数不同）。全量跑过一遍，读数 输出/_logs/r199_g1_final.log（计数以 RUNTIME_STATE 顶部那行权威行为准，此处不抄第二份）。

13. **计数条这条修复的界面判据只有本地夹具那一份（轮 199）**：〔实测〕后端改动已随 `sync_cloud.py` 上线、漂移核对「逐文件一致」，但 13 条 CDP 判据是在**桩掉检索与 LLM 的本地夹具**上跑的——线上那台浏览器里没有真点过一次「本轮不检索」。所以「线上勾掉那一轮，屏上那五格也会转成未记录」这句仍是〔推断〕。🔴 与未决第 4 条（U9 跳转）同一形状的空格：部署过 ≠ 在那台机器上验过。要补的是从公网打开站点、连发两轮（一轮放行、一轮勾掉）后看图，这一步需要人配合（浏览器与真实账号在用户那侧）。

## 已完成的收尾链（本轮）
- 轮 192（套件完整性 + U9 标签口径统一）：〔实测〕`tests2/test_dialogue_llm.py` 曾有 535 行、24 个 `def test_` 逐字重复一遍（区间 [1155,1689] 与 [1750,2284] 逐行相同，`git log -S` 查到是「provider 层失败穿到前端」那一轮带进来的）——pytest 本来就只收集一次，所以采集数不报警、一路「全绿」，代价是文件看着比实际多一倍覆盖、改前一份的人以为自己在改测试。删掉重复块（133 → 109 个 def test_，2440 → 1913 行），删前断言两份逐字节相同、删后断言全文件无重名；同文件那条记忆用例原来直接拿进程级单例连接写库 = 写进被 git 跟踪的 `data/yanban.db`，改走临时库后用 sha256 前后对账证明不再泄漏。新闸门 2 条 + 植入 2 枚（`输出/_scratch/plant_r192_suite_integrity.py` PLANT_RC=0）。另一半：面板同一行里两个口径（前端 `KIND_LABEL` vs 后端 `SOURCE_WHO`，4 个 kind 措辞不一致、3 个 kind 露英文）统一成后端一张表，判据 8 条 + 植入 8 枚（PLANT_RC=0，其中一枚是它自己咬出我抄进来的死条目 `search_error`）+ CDP 11 条判据 VERIFY_RC=0，图 `docs/screenshots/r192_memory_tag_1280.png`／`r192_recall_tag_1280.png`／`r192_memory_tag_390.png`（三张亲眼看过）。🔴 仪器三次自错都留痕：测量脚本按「键带引号」匹配前端表 ⇒ 假报「覆盖 0 个」；首跑两张图逐字节相同 ⇒ 召回清单在 `<details>` 里默认收起，DOM 读得到不等于画面上看得见，补了 offsetParent 判据；同跑「屏=7 后端=9」⇒ 清单只在挂载/刷新时读，仪器该点产品给的「刷新」。已知限制：夹具 tamper 只能改 `detail_json` 改不了 `kind`，「认不出的 kind 徽标退回原始值」这条界面上没量，由后端用例覆盖；图上「引擎返回 3 · 入库 0」与橙色「这轮文献检索没成功」仍是桩产物。

- 轮 192c（部署之后的线上真进程读数·只读探针）：本机 CDP 验的是**本地夹具**（桩掉检索与 LLM），不等于线上那份在跑。新探针 `输出/scripts/probe_cloud_memory_tag_r192c.py` 送进 yanban-leader 容器 ⇒ **PROBE_RC=0，14 条判定全绿**，读数 `输出/_logs/r192c_cloud_tag2.log`。判据跑前写死在文件头：E 先比字节（容器里 episodic_memory.py / router.py / dialogue_manager.py 的 sha256 各等于本机提交份，不等直接 RC=2 不给读数）→ P 路由由容器里那份应用自己的 `router.routes` 报（不靠我猜前缀）→ S 只读 URI 取样本（拿不到已知 kind 的事件就 RC=3，不记成产品红）→ H 真 HTTP 打 127.0.0.1:8041 （200 / 17 行 / tag 与那张表逐行一致 / 已知 kind 的 tag 含汉字且不等于英文技术名）→ N 尺子会红（未登记 kind 原样退回自己）→ U 容器里那份 `_used_memory`（事件行给整数 event_id、聊天行给 None）→ R 只读自证（yanban.db 的 mtime_ns+size 前后逐位相同）。kind→tag 去重读数 6 对：state_change→阶段切换 9、commitment→台账 2、profile_learned→画像 2、intent_updated→意图更新 2、paper_feedback→论文标记 1、project_created→新建项目 1。🔴 两处仪器账留痕：① 首跑 RC=1 是我把 import 写坏了（`from companion import llm`，实际是顶层 `/app/llm.py`），那次只跑到 E 就崩、没落任何产品结论，坏日志留在 `输出/_logs/r192c_cloud_tag.log` 没删；② 探针里那颗 llm 装雷**只护得住探针进程**，uvicorn 是另一个进程，所以「那次 GET 没花模型」的证据是 R（库字节没动）+ 该端点只做 SELECT（用例已钉），不是这颗雷——文件头已照这个口径收窄。同轮部署链：`mirror_team_repo.py` MIRROR_RC=0 → team-repo push RC=0（HEAD==origin/main）→ `sync_cloud.py` SYNC_RC=0（先备份线上 SQLite 含 WAL，项目数 787→787）→ `check_cloud_drift.py` RC=0 逐文件一致。🔴 最值的一条：**一次 RC=0 的漂移检查也可以在给旧产物背书**——首遍 drift 虽 RC=0 却带 ⚠️「本地 webui 源码比本地 dist 新」，查实 `MemoryPanel.tsx` 08:51 晚于 dist 08:50（提交前那次按字节修 `const byId` 的行没进包）；重跑 `npm run build` RC=0 再同步一次，第二遍才没有那句警告。警告行不是装饰。
- 轮 193（U9 最后那颗：召回行 → 记忆面板同一行的跳转）：`Companion.tsx` 一颗「看这一条」（只有拿到库内数字 event_id 的行才摆），点它置 focusId 并切到记忆页；`MemoryPanel.tsx` 收 focusId，`m.id === focusId` 一处决定 ref／testid／ring 高亮，命中才滚到视口中线；不在最近 40 条里就说「这条不在当前清单里」。7 条用例（`tests2/test_memory_focus_link.py`）＋7 条植入全红在自己名下、字节还原 sha 一致（`输出/_scratch/plant_r193_focus_link.py`，PLANT_RC=0，正向对照 7 passed）；🔴 植入首跑 FAIL 的红因在植入脚本自己的锚点差一个 CRLF，不是闸门假绿。CDP 13 条判据 RC=0（`输出/scripts/ui_verify_r193_memory_focus.mjs`，日志 `输出/_logs/r193_cdp5.log`），期望值来自面板之外的一次 GET，逐行对上「屏上高亮行 id == 按钮带的 event_id == 后端那一行」（id=39，换一颗 id=34，同一时刻高亮恰好 1 个）。🔴 三条仪器账（都出数之前抓到、都不是产品红）：① 标签页文字带计数（记忆 6／论文 3），按精确等于「论文」与严格正则一起 miss ⇒ 改判「当前激活页」（bg-primary-600）在点前后各量一次；② 390 档没有 tab 栏，可见控件叫「论文·知识库」，照大屏假设点了「收起面板」⇒ 自己把面板收掉，读到的那片空是仪器造的；③ find 不过滤会命中隐藏的重复同名节点 ⇒ 一律加 offsetParent 非空。🔴 两条天花板：取证仍是本地夹具（检索与 LLM 是桩），证明的是「跳转与高亮指着同一行」这条契约，不证明线上召回质量；线上那份只做到「代码已部署 + 漂移逐文件一致」，**没有在那台浏览器里点过一次**。
- 部署：`输出/scripts/sync_cloud.py`（RC=0）——备份线上 SQLite 含 WAL、项目数对账（改造前后同数，读数在该步日志）、重启 leader、探活 200。
- 漂移：`输出/scripts/check_cloud_drift.py` 由 RC=3（7 个 .py 不同 + 3 个线上缺失 + 前端产物未构建）转为 **RC=0「逐文件一致」**（日志 `输出/_scratch/r188_cloud_drift_after.log`）。
- 轮 189b（§6 云端伙伴审计线·literature 容器第二次重建）：RC=0｜一次入站 /rpc = 一条 access 记录，且 caller 是我发出去的真实 senderId；`镜像 128011b22771 → df9502580bc0｜状态 Up 1 second`；`新增记录: {'amp_access_yanban-literature.jsonl': 1}`；`最后一条：caller=1.2.156.3088.1.9999.R182CHK.SELFTEST.0001 callee=1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB`；第 1 次 verify RC=2 → 第 2 次 verify RC=0（第一次是容器刚起 1 秒、端口还没听＝仪器时序，按语义不读成产品结论）。仪器换法（§6 这条线第三次被 SSH 通道咬）：阻塞版把 `docker compose build` 挂在一条 paramiko 通道上等，实测**远端镜像已产出、build 进程也不在了，本地通道仍不返回**——「通道没返回」不等于「远端没做完」。改用 `输出/scripts/partners_rebuild_detached.py resume literature`（只做 up→verify，端口交给 verify 自己扫候选端口，不由我猜），才拿到上面那份读数。 读数全文在 `输出/_scratch/r189c_resume_literature.log`；被通道挂死的那次只剩 `输出/_scratch/r189_partners_literature.log` 的 283 字节头。
- B3 验收③ 复跑（轮 189b，补上独立日志）：改主题前后各测一次检索段耗时——改前中位 19464ms（逐对 13812, 26978, 19464）｜改后中位 15380ms（逐对 26701, 15380, 10587）；起跑前置体检活的源 3/4；n=3 只报形状不下「变快/变慢」的结论，且与轮 180 容器里那个 7.66s **不可比**（那段含中文主题英译，本探针按 P2 口径用纯英文主题、一次模型调用都不发）。日志 `输出/_scratch/r189_search_ms.log`，探针 `输出/scripts/probe_search_ms_r184.py`。
- 植入复跑（轮 189b）：B1 验收③ 3 条各自开火；B2 验收③ 5 条各自开火，日志 `输出/_scratch/r189_replant_basis.log`、`输出/_scratch/r189_replant_cite.log`，两份都 PLANT_RESULT=PASS 且按字节还原自证一致。
- 硬闸门没被绕过（最高指令第 6 条，由 `输出/_scratch/patch_docs_r189b.py` 每次落盘前现跑）：`git diff --stat <轮 182 提交>..HEAD -- companion/conversation/mentor.py` 输出为空；`report.py` 这段区间的 diff 只落在 `build_prompt` 的提示词拼装行（B6 简报块），清洗链 `clean_report_with_ledger` 那几行没动；`dialogue_manager.py` 里 `INJECT_FOLLOWUP = False` 仍是 False（§5 第 3 条）。基线提交**不在本文抄号**，用 `git log --oneline | grep 轮 182` 现查。
- 轮 189d（§6 云端伙伴审计线·五个伙伴容器，**未全绿**）：review build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ analysis build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ experiment build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ writing build/up=0/0 验证 RC=0，port_fail＝build 完但仪器没够到被测端口/模块 ｜ mcp-gateway build/up=0/0 验证 RC=2，mod_fail＝build 完但仪器没够到被测端口/模块。仪器缺陷一条（实测不是猜）：批量脚本按 `<svc>_partner` 猜模块名、又假设每个伙伴模块都定义 PORT，实测远端是 `partner_review.py` 这种前缀命名且只有 literature_partner 有 PORT ⇒ 四个服务 build/up 都 rc=0、验证却被我自己的 port_fail 挡在门外；改成从容器 PID 1 的 cmdline 取模块、端口取不到就退回 `docker port`，并用 `resume` 单独补验（逐服务读数 `输出/_scratch/r189d_resume_<svc>.log`，远端批量日志取回 `输出/_scratch/r189d_batch.log`）。§6 要的调用量冻结也落了一份：`输出/scripts/amp_volume_snapshot_r189d.py` 先跑 `wutong_call_volume.py --selfcheck`（不过就不出线上读数），再逐容器现数 `输出/_scratch/r189d_volume_<svc>.log`——**外部桶仍是空**，'未知'那几颗是我自己的自测 senderId，不是平台上的别的智能体。落盘前自查（最高指令第 6 条）：mentor.py 区间 diff 为空、INJECT_FOLLOWUP 仍 False。
- 轮 189e（B8 未决2 口径纠正·零代码改动）：五处证据在落盘前逐条断言（`docker-compose.yml` 的 `APP_DIR: mcp-aip-gateway`、`config.container.toml` 的 `ns = "yanban"` + `demo_mcp_server.py`、demo 里两颗工具名各恰好 1 次、`registry.py` 的 `list_tools()`/`skills_to_tool_shells()` 在场且 2.0 词汇缺席、`git grep companion.api.tools` 命中 0），任一不成立即 RC=2 拒写；负控：把 needle 换成不存在的字样，脚本拒写且改前改后文件逐字节相同。
- 轮 190（U14 读侧回收站）：`npm run build` RC=0 → 用例 7 条绿 → 植入 5 枚 PLANT_RC=0（基线先绿、逐枚红在自己名下、按字节还原 sha 一致）→ 全量 `PYTHONUTF8=1 ./.venv/Scripts/python.exe -m pytest -q` ⇒ 采集数改口见 RUNTIME_STATE 权威行 → CDP `ui_verify_r190_trash.mjs` VERIFY_RC=0（21 条）+ 三张图目视过。🔴 本轮**没碰**：`mentor.violations` 一行 diff 都没改、`INJECT_FOLLOWUP = False` 原样、`/users/{uid}/profile` 原样、竞品截图仍在 `输出/证据/undermind/` 不进 git；本轮新增的全部文案都过了下面那道禁词表（禁词表本身不写进文档，否则声明自己就触发扫描）。
- 轮 191（U9 记忆清单逐条出处）：`npm run build` RC=0 → 用例 8 条绿 → 植入 5 枚 PLANT_RC=0（基线先绿、逐枚红在自己名下、按字节还原 sha 一致）→ 全量绿见 RUNTIME_STATE 顶部权威行（同轮改口）→ CDP 22 条 VERIFY_RC=0（含 tamper 证明「屏上出处来自库里那一份」）→ 图三张 `docs/screenshots/r191_*`。🔴 夹具的已知限制写在这里：桩只换 `search_for_intent` 与 LLM，所以图里那行「引擎返回 3 · 入库 0」和橙色「这轮文献检索没成功」是**桩绕过 engine 内部计数**造成的仪器现象（r187/r190 两份夹具同形），不是产品结论；那条 `decision` 行由夹具 `/_probe/seed` 造，生产代码目前没有该 kind 的写入点。
- 轮 194—195（收尾核对，**零产品代码改动**）：新闸门 `tests2/test_doc_evidence_paths.py` 钉住「文档里点名的每个证据文件必须真在盘上」——人写的证据路径从前没有机器对账过，等于「说做了」没「验了」（植入 4 枚各自红在自己名下、按字节还原 sha 自证，读数 `输出/_logs/r195_plant_evidence_paths.log`）；B1 验收② 用新仪器 `输出/scripts/ui_verify_r195_basis.mjs` 重跑，**这次读数落了盘**（`输出/_logs/r195_basis.log`，图 `docs/screenshots/r195_rich.png`）——旧仪器 `ui_verify_r183_basis.mjs` 今天已经驱动不了这版界面（它等一句已经不存在的忙等文案），那三轮红是仪器自己的错，已逐条登记在它文件头；§6 两条遗留读回实况：伙伴审计线五路 RC=0、mcp-gateway 本就没有被审计的 /rpc（不是没做完，是没有那条路由可审），时延那条拆成「已落的一半」（plan_prefix 流式，09-22 上线）与「按构造不可行的一半」（检索∥规划会破 evidence 编号），当前分段中位见 `输出/_logs/r194_latency.log`。部署链：提交 → `mirror_team_repo.py` + push → `mirror_ops.py` + push → `check_cloud_drift.py` RC=0 逐文件一致（`输出/_logs/r195_cloud_drift.log`）；本轮没动 `companion/` 与 `webui/` ⇒ 漂移核对回答的是「线上是不是这份树」，不是「新功能上线了」。
- 轮 196（闸门扩面，无产品代码改动）：把「文档点名的证据文件必须在盘上」这条闸门从只读 `docs/RUNTIME_STATE.md` 扩到全部 `docs/*.md`，并给跨仓引用加了带仓名的路径语法。扩面第一次跑就报出两条「缺失」，落盘核实后**两条都成立存在**（在邻居仓 `code/mcp-aip-gateway/docs/` 下，mtime 与 git status 与文档所写一致）——所以这一轮改的是仪器不是结论：语法补齐 + 那两句写成全路径，裸 `docs/` 仍严格指本仓。〔实测〕种群/缺失与 10 条植入的读数在 `输出/_logs/r196c_widen_paths.log`、`输出/_logs/r196_plant_evidence_paths.log`；本轮没动 `companion/` 与 `webui/` ⇒ 不出图（无可视面可看）。
- 轮 197（B8 验收③ 的**本地这一半**做完了，线上那一半本轮部署后才取）：先纠正一条口径——B8③ 过去不是"没验"，是**按构造验不了**：`companion/api/tools.py` 那张表只是一份清单，〔实测〕`companion/` 全目录不写任何 access 日志、`/companion/*` 是裸路由（`companion/api/router.py:20`），而 1.0 的 `code/mcp-aip-gateway` 里 grep `companion.api.tools`／`SPEC` 命中 0（未决第 2 条同一件事）。补的是缺的那一小段派发层：Leader 上一条**被审计的** `POST /rpc`（`code/yanban/tool_rpc.py`），只把 `tools.dispatchable()` 现算出来的集合（GET＋非 internal＋端点直接返回 JSON 面，〔实测〕24 颗对外 GET 里 20 颗可派发，读数 `输出/_logs/r197_dispatchable_tools.log`）派发到**端点函数本身**——`mentor.violations` 与 `report.clean_report_with_ledger` 都在函数里面，这条入口没绕开任何一道；写类与文件流工具一律 Failed 并把理由原样回给调用方（§5.5：整套 API 还没有身份层）。〔实测〕新测试文件 `code/yanban/tests2/test_tool_rpc.py` 九条全绿，含"一次入站恰好一条 `amp_access_*` 记录且 caller 是真实 senderId"、"空派发表必须当场拒绝启动"、"接线真的在 leader.app 上"；第六条首跑就抓到 `parse_call` 一个真缺陷（`args` 缺省写成 `or {}` ⇒ 空列表被当成"没给参数"、静默把工具跑了），**改代码而不是改口径**。植入十三条各自红在名下用例、按字节还原 sha 全 True（`输出/_logs/r197_plant_tool_rpc.log`）；其中两条一开始没开火，是我推错了变异体的**可观察面**（SDK 会把端点自己的 TypeError 也翻成 failed＋原文；"无视传入 emitter"那条生成的路径恰好就是用例传进去的那个文件名）——换掉之后才各自咬住，两份过程读数留在 `输出/_logs/r197_plant_tool_rpc_runB_two_mutants_misderived.log` 与 `输出/_logs/r197_plant_tool_rpc_runA_toolbug.log`（后者记的是植入工装把变异体**累积**打下这个更基本的错）。〔实测〕线上那一次真调（部署之后，同轮补齐）：先补上线清单——`sync_cloud.py` 原本没有 `tool_rpc.py`/`partner_base.py`，而 `leader.py` 现在 import 前者、前者 import 后者，不加就是"重启即挂而 drift 全绿"（轮 103 的 sources.py、轮 142 的 leader.py 是同一类事故），补进去之后漂移核对现读到六颗单文件。部署走 `sync_cloud.py`：先备份线上 SQLite（含 WAL）、改造前后项目数 793→793 对账、探活 `/health` 200（读数 `输出/_logs/r197_sync_cloud.log`）。然后在 Leader 容器内 `POST /rpc` 真调 `list_tools`：HTTP 200、状态 awaiting-completion、`amp_access_yanban-leader.jsonl` 由 0 条变 1 条、那条记录的 caller 就是我发出去的 senderId（`输出/_logs/r197_leader_rpc_live.log`，LIVE_RC=0）；第一遍那份 RC=2 是探针自己的判线写错了——把"审计文件已存在"放进调用之前，而它是第一次落记录才创建的，那份废读数留在 `输出/_logs/r197_leader_rpc_live_runA_instrument.log`。部署后漂移 RC=0 逐文件一致（`输出/_logs/r197_cloud_drift.log`），部署前"三颗不同 + 一颗线上缺失"的 RC=3 清单留在 `输出/_logs/r197_drift_before_deploy.log`。🔴 视角要写清：这是**容器内发起的入站调用**（与 §6 伙伴审计线同一视角），不是从公网打进来——平台侧真正的"别的智能体来调"仍卡在未决第 2 条那两处接线（在 `code/yanban` 之外，要人拍板）。呈现面：本轮只动后端与文档，`webui/` 一行没改 ⇒ 出图不适用（无可视面可看）。
- 轮 198b（cite 三态目视复跑·零产品代码改动）：只动仪器与文档，`companion/` 与 `webui/src` 一行没改 ⇒ 不重跑 `npm run build`、不跑 `sync_cloud`；漂移核对当「线上是不是这份树」来问，实测 `输出/scripts/check_cloud_drift.py` DRIFT_RC=0「逐文件一致」且**警告行 0 条**（读数 `输出/_logs/r199b_cloud_drift.log`）。🔴 看图才看得见的一处冗余，登记为未修：`true_gap` 那一格里前端标题句与后端 note 都以「这句目前没有文献支撑」开头，窄屏上连着复读一次；要改得动 `router.cite_context` 的 note（被 `tests2/test_cite_three_states.py` 逐字钉着）或前端标题句（被同文件的形状判据钉着）——两条都是「改判据去迁就排版」，交回人来拍板，本轮不动。
- 全量用例与权威行：见 `docs/RUNTIME_STATE.md` 顶部 `^G1 pytest=` 那一行（本文不抄该数字）。
