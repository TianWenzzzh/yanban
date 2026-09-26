# 交接日志（HANDOFF）

## 2026-09-26（06:4x）· AI-S · 轮 155：报告生成路径接上「角标改指」，P3 第二场判「未测」并把成因量成数

- **易变数一律现读**：当前 G1 用例数看 `yanban/docs/RUNTIME_STATE.md` 顶部那条 `^G1 pytest=` 权威行；
  线上跑的是哪个 build 看同文件 `clock:` 那一段 + 现跑 `输出/scripts/check_cloud_drift.py`（RC=0 = 一致）。
  本轮不把这些数抄进本文件（抄第二份是等值对账的永久盲区）。
- 事项一（已上线，产品代码）：`report.clean_report_with_ledger()` 成为报告文本唯一清洗入口，
  `evidence.renumber_citations` 排在三道删除闸门**之后**；`_finalize` 记账 `citations_renumbered`。
  前后数是**量出来的**：线上 12 份真报告回放，174 带角标句，接地 148→160、错号 12→0，
  机检通过率 85.1%→92.0%（+6.9pp，预登记线 ≥5pp、无一份变差，`yanban/docs/evidence/g160_*.txt`）；
  关掉改指的负控场 +0.0pp（RC=2）；`g164` 另用「把依据池顺序轮转一格」证明这把尺真有判别力（9.25 倍）。
- 事项二（测量层，产品代码零改动）：P3 缺口→子查询 A/B 换抽样框另开新预登记（`g161` 的交叉表是依据），
  结果 **可用对 10 < 下限 13 ⇒ 按预登记记「未测」**（`g163`）。统计口径同时改掉一处上一场的错：
  旧读数把逐对比率乘 1000 相加当「合计」，新仪器改成合并池率 + 配对 bootstrap 95% CI。
- 🔴 下一轮接手时最该知道的两件事（都写在 `yanban/docs/METHOD_BACKLOG.md` 末节 N1/N2）：
  ① **可用对分母是文献源供给的函数**，不是料的函数——任何要真检索的长跑，
     起跑前先跑 `输出/scripts/probe_provider_supply.py`，活的源 ≥2 才许跑（RC=3 = 窗口不健康，别硬跑）；
  ② 一次失败的 `search()` 对 429 的源**实发 3 包**（`providers/base.py` 的 HTTP 层重试在烧日额度）——
     已量到、未治，治之前要按老规矩配前后数与一条「5xx 仍重试」的负向用例。
- 仪器与快照：本轮新增 4 台（`probe_renumber_replay`、`probe_anchor_order_check`、
  `probe_gap_subquery_ab_v2`、`probe_provider_supply`），全部冻进
  `yanban/tools/snapshots/measure-20260926{e,f,g,h}` 并由 `tests2/test_measure_snapshot.py` 钉 sha256。
- ⚠️ 一次外发失误与它的收口（详见 `yanban/docs/ITERATION_LOG.md` 轮 155 追加二）：`g162_ab_cases_first.json`（15 条 B 站评论原话）曾随轮 155 的镜像被推上来，因为`mirror_team_repo.py` 的 SKIP 是**硬编码文件名**、派生文件换了名字。现已从 tip 撤下（`git grep -l rpid origin/main -- "*.json"` 零命中），并把保护改成**内容判据**（json 里带 `"rpid"` ⇒ RC=2 拒绝放行）+ 命名规则 + `.gitignore` 三层。**人工决定：只撤 tip、不清历史**（本仓 PRIVATE）。源文件始终只在本地 yanban 仓，审计面是每条自带的 bvid/rpid/url。


## 2026-09-24（07:4x）· AI-S · 轮 125：**交付物形态**补上了——自包含 HTML 产物（对标 WorkBuddy 差距②）

- 差距来源是 `yanban/docs/METHOD_BACKLOG.md`：WorkBuddy 三条可操作差距里，①多步执行透明度已有、③上下文接入超出边界，只剩 **②「可点击的产物」**；我们此前所有出口（zip / RIS / 分享 JSON）**都是数据包，要接收方自带工具**。
- 做法：`companion/artifact.py`（纯函数 `render_artifact`）+ `GET /companion/artifact/{pid}`（`?download=1` 转附件）+ 知识库导出旁的前端入口。产物是**单文件 HTML**：样式内联、零 JS、零外链，断网可开。
- 🔴 **三条安全属性当主要约束**（不是"顺手注意一下"）：① **先 `html.escape` 再套标记** ⇒ 外部内容里的 `<script>` 只能是文本；② **URL 只放过 http/https** ⇒ provider 给的 `javascript:`/`data:` 一律不出 `href`；③ 零 JS 零外链 ⇒ 没有可注入执行面。加一条**诚实性属性**：**越界角标降级成灰色文本**，绝不生成指向不存在位置的死链。
- 验收：`tests2/test_artifact.py` **14 条**（转义两路 / 协议白名单 / 无 JS 无外链 / 锚点完整性 / 越界角标 / 空态诚实 / `>None<` 占位符负测 + **走入口的端点测试**），G1 **274 passed / 5 deselected**、G2 tsc、G3 vite build 全 RC=0。
- 🔴 **渲染产物我亲自看了图**（`yanban/docs/evidence/g106_artifact_demo.png`）：`<script>` 以文本留在句子里、那条 `javascript:` 的 DOI 干脆没有链接、`[9]` 灰而不可点。看图当场逼出一个纯函数测试永远看不见的缺陷（笔记首节标题与分隔线叠了两层间距），已补 CSS。
- 已知限制：markdown 只覆盖笔记里真会出现的子集（表格/代码块/图片按文本转义，**不猜着加**）；`[[双链]]` 留成灰字不做站内跳转；**参考文献顺序=入库顺序，与聊天里的 `[n]` 尚未保证逐字对齐**（下一步要把编号写进 paper_memory）。
- ⚠️ **端点尚未上线**：`companion/**` 改了 ⇒ 需要部署 + `check_cloud_drift.py` 转 0 才算线上可用。#25 的 A/B 长跑仍等你点头。
## 2026-09-24（07:2x）· AI-S · 轮 124 补：把「部分样本」这条判断抽成四台共用的**一条线**（不是四份抄本）

- 轮 123 明记的限制本轮解掉：新建 `输出/scripts/pairwise_note.py`，`analyze_blind_pairs` / `lc_winrate` / `probe_citation_effect` 共用同一句措辞 —— 各抄一份就会漂（轮 122 已量过「换决策量会让旧夹具失去鉴别力」是同一类失效）。
- `guard_pairwise_readers.py` 判据 **7 → 9 条**（C1/C2 各一台），变异 **4/4 全被抓**、还原后字节一致。🔴 关键一处：公共模块的变异**不能用 `_mut_` 副本**（调用方按名字 import，副本无效＝假绿），只能**就地改 + 按字节还原 + 断言 sha 一致**；M3 一哑火，B2/C1/C2 **三台同时红**，这才是「它们接在同一条线上」的证据。
-  yanban 树与 `companion/**` 零改动 ⇒ G1 不重跑（该改动集合不在 G1 覆盖面上，覆盖它的是这条 guard，RC=0）。#25 起跑仍等用户点头。
 2026-09-24（07:0x）· AI-S · 轮 123 量具侧：**配对读数脚本会「假装有数」**，三种态各钉一道护栏（产品代码零改动）

- 🔴 两台脚本在**仓库里的真实证据文件**上当场崩，而且都是印完前半截才死：`read_lcarm.py g58…` → `ZeroDivisionError`（那份没有 `strong_outcome` ⇒ 逐份行不印、合并行除 0）；`analyze_blind_pairs.py g36…` → `KeyError: yanban_items`（胜率已印出去，死在结构指标）。半份读数最容易被当成整份引用。
- 修：① 空分母一律印「未测（0 局判定）」/CI 印「—」，**不再用 `max(1,n)` 把 0% 冒充成读数**；② 转储行数 ≠ 文件名声明的 n ⇒ 自己喊「⚠️ 部分样本…只作个案」（g52 实测 35 行装在 n36 的文件里，原先无感）；③ 字段不存在 ⇒ 说「这一代转储没有该字段」，不拿默认空列表算出 0.00；④ 一行都没读到 ⇒ RC=2。
- 新活性探针 `输出/scripts/guard_pairwise_readers.py`：判据 **7/7**、变异 **4/4 全被抓**；每条判据都写成「必须出现 + 绝不许出现」成对（只写前者会让崩溃也算通过）；变异后按**字节**还原被守卫的脚本并断言 sha256 一致（`write_text` 会把 LF 翻成 CRLF，等于每跑一次守卫污染一次被守卫物）。
- **A4 是回归对账**：g59 那份日志引用过的六个数（对裸问 39/29/34%、对强基线 56/65/60%）修前修后逐字相同 ⇒ 修仪器没有改历史读数。证据 `yanban/docs/evidence/g105_pairwise_reader_guard.txt`。
- 🔴 顺手把本来要做的事**否掉**了：新仪器 `exp_tie_convention.py`（零模型调用、跑数前先过手算样例自检）在 11 份真实转储 143 局上量到**平局 0、未判 0** ⇒ 「剔平局 / 含平局 / 含未判」四种分母取法给出同一个数（最大口径差 0.0pp），所以**统一口径不立项**，已引用的胜率一个都不必重算。
- 已知限制：`lc_winrate.py` / `probe_citation_effect.py` 的空分母本来就诚实印「0 对」，故未进判据，但它们对**部分样本**同样无感；「文件名里的 n 就是预登记 n」只在带 n 的命名下成立（`g36_blind_before.txt` 不触发告警 ≠ 正确）。
- G1 **260 passed / 5 deselected / RC=0**（本轮没动被测物，这正是应有的样子）；`companion/**` 一字未动 ⇒ 不部署、不触发 drift。#25 起跑仍等用户点头。

## 2026-09-24（06:4x）· AI-S · 轮 122 补记：**起跑前把预登记的 P1' 否掉了**，换成每百字接地句数

- 体检（`exp_denominator_gradient.py`，零模型调用，吃 g100 现成逐样本行 ⇒ `g104_denominator_gradient.txt`）：预登记的接地率 `grounded/cited` 在带卡回复里 **A 6/9、B 8/9 条恰好等于 1.0** ⇒ 12 对只剩 2 对不等，这种分母**不可能**跑出 p<0.05。省下一次 3 小时的空跑。
- 改成 **P1''＝每百字接地句数**（同批数据 0 平局、且不是长度代理）；g100 的违规口径降为**副读**不参与判定。边界写清：这是挑尺子（脚本不印 p、不印谁赢），判定权归新样本。
- 代码已落地并当场验：探针自检 **16/16**（新增 O 可用对不足⇒未测、P 密度与长度同向 100%⇒拒绝归因），变异守卫 **11/11**（新增 M9/M10/M11）。🔴 换决策量会让**旧夹具悄悄失去鉴别力**：K（交错写法）与 J（只认「未测」两字）各假绿过一次，是守卫跑出来才发现的——K 改成 B 整段倒序、J 改成认「成对 3 <10」原话。
- 起跑仍**未执行**（等用户点头）。门槛不变：**n=24 对需 18/24 同向（75%，p=0.0227）**、可用对 ≥16、必须带 `sandbox_data.py` 一起上传。

## 2026-09-24（06:2x）· AI-S · 轮 122 预登记：换分母重跑 A/B **先算功效再起跑**（本轮未跑）

- 新决策量 **P1' = 两臂接地率**（`grounded/cited`，只取两臂 `cited≥3` 的对）；S1/S2 沿用 g100；S3' 可用对数 ≥20；**长度混淆控制**：若 P1' 方向与「谁更长」一致的对数 ≥90%，判读必须印「与长度同向，不得归因于规划层」并降级为未决。
- 🔴 样本量由脚本现算的功效表定：**12 对要 10/12 同向（83%）才 p<0.05** ⇒ 沿用 g100 的 n 只会再换一个未决；本轮定 **n=24 对（约 3 小时，后台 + waiter）**，门槛 18/24（75%，p=0.0227）。**没跑**，命令与全部判据写在 `yanban/docs/ITERATION_LOG.md` 轮 122 段，起不起由用户定。
- 三条前置：探针默认走沙箱（轮 121）⇒ 与 g100 **不是同一数据面**，不得直接对照；输入分布仍是自家情景（轮 120）⇒ 结论不外推到用户；跑完从容器 `/tmp` 取真跑过的字节新建快照。
- `run_cloud_probe` 现在要把 `sandbox_data.py` 与探针**一起传**（缺它是 ImportError，不会静默写生产库）；`MSYS_NO_PATHCONV=1` 照旧必须带。

## 2026-09-24（06:1x）· AI-S · 轮 121：**关掉了探针污染源**（线上库不再自增，零部署）

- 做法：`yanban` 同工作区的 `输出/scripts/sandbox_data.py` 把四个数据落点（DB / 知识库 / 矩阵 / PDF）一次改到 `/tmp` 沙箱并重置 `db._CONN`——用的是产品自己的隔离钩子（`companion/db.py:94`），**没动 `companion/**`、没部署、不触发 drift**。
- 验收（g102，容器内真跑一条回复）：V1 沙箱里确实出现 1 项目/2 消息（正对照，防「空跑假绿」）；V2 生产库五表跑前跑后逐项相等；V3 四落点 before→after 当场打印。`probe_plan_ab.py` 默认走沙箱，`SANDBOX_DB=0` 才回生产库；改后自检 14/14、变异守卫 8/8。
- 🔴 两处限制：**这一跑检索 0 篇** ⇒ 知识库/矩阵/PDF 三条落点只验到「路径改了」，没验到「写了也不会落到生产」（被真写过的只有 DB）；**沙箱是空库** ⇒ 与 g100 不是同一数据面，#25 重跑必须在判读里写明开没开沙箱，不许与 g100 直接对照。
- 副作用：g101 那份 754 个探针项目的清单从此**定格**；清不清仍等你点头（删行不可逆）。

## 2026-09-24（05:5x）· AI-S · 轮 120 只读盘点：**线上库没有真实用户**，「真实池」标签当场改写

无产品代码改动、无部署、**无删除**。

- **证据（g101，只读 `mode=ro`）**：线上 754 个项目 / 2349 条消息，`users=0`、`shares=0`，项目时间跨度只有 4 天；**7/7 条项目标题在自家探针脚本里逐字命中**（`scan_title_origin.py` 印 file:line）。
- 🔴 **改写了什么**：轮 114 的 #19 把「线上 412 条 deliver」叫**真实用户池**，g98 的 31 条靶子与 g100 的 12 对用例都派生自它 ⇒ g98 的「7.8% 有卡却零引用」是**我自己情景的产出率**，不是用户比例。
- **没被推翻的**：机制类读数（闸门开火率、重采样代价、1.72 次调用/回复、两把尺口径差 0/258、g100 A/B 全部哨兵）——它们只说「给定这个分布，产品怎么动」，不外推。
- **下一轮该做的**：弄一批**不是我写的**提问（实验室真实聊天记录 / 问卷 / 公开语料）当输入分布，否则一切「胜率/满意度」结论都站在自造分布上。
- 顺带：G10「项目数 83→83」作为部署安全信号已失真（只随探针动）；库清理等人类点头，清单在 `yanban/docs/evidence/g101_project_inventory.txt`。

## 2026-09-24（05:5x）· AI-S · 轮 119 实测：**规划层 A/B 判「未决」**（RC=3 是预登记的判据，不是仪器故障）

**产品代码零改动**，线上仍 `329ff71`。新快照 `yanban/tools/snapshots/measure-20260924k`（探针字节从容器 `/tmp` 取回，18073 字节 / `3857cca4…`）。

- **读数（g100，24 条回复 / 12 对，不经评委）**：S1 打桩 leak=0 ✅、S2 A 臂规划产出 12/12 ✅、S3 成对 12≥10 ✅ ⇒ 有资格判显著；**P1 闸门前违规 3 比 3、平局 6，双侧精确 p=1.0000 ⇒ 未决**；P2 代价（只记录）A 22 次调用/中位 968 字/接地 25/29，B 19 次/789 字/31/31。
- **为什么不外推**：6 对平局里 5 对是「两臂都 0 违规」⇒ 这把尺在带卡池上撞地板；加对数／换分母（接地句数）／承认「价值不在这一维」三条路都要**新开一轮跑前预登记**，本轮一条都不选。
- 🔴 **快照份的自检比工作副本少一条真判据**（实测：守卫→快照 7/8，漏 M7「只掐 `make_plan`、漏掐流式 `plan_prefix`」；守卫→工作副本 8/8）。g100 仍然有效是因为那一维由**运行时哨兵 S1**逐条读产品调用点实收的 `plan`（leak=0/12），夹具只负责「下次跑之前能不能提前发现」——冻结脚本已把「恰好只漏 M7」写成断言，多漏一条就不冻结（RC=2）。
- 🔴 同型事故第三次：**工作副本在跑完之后又被改过**（M 拆成 M/N）⇒ 快照必须从容器取字节；`fetch_frozen_instruments.py` 现支持 `名字=sha256` 命令行基准，`mutate_plan_ab_selfcheck.py` 现支持 `--probe`（ROOT 改为往上找装着 `code/yanban` 的目录）。
- **G1**：260 passed / 5 deselected ✅（61.75s，RC=0），快照登记到 `k` 共 12 个日期目录。

## 2026-09-24（04:4x）· AI-S · 轮 118：**两把尺的口径差量到 0 个对象 ⇒ 不改**（两次纠正都是仪器自己抓的）

**产品代码零改动**（`companion/**` 一字未改，线上仍 `329ff71`）。新仪器已冻结进仓并 pin：
`tools/snapshots/measure-20260924j` = `probe_trace_vs_count.py` + `mutate_trace_selfcheck.py`。


- **读数（g99，零模型调用；`yanban/docs/evidence/g99_trace_vs_count_n258.txt`）**：
  线上 vault **52 份历史报告 / 258 节 / 带角标句 596 条**（T3 负控制过线 ⇒ 计数器真在数），
  `痕有 && 计数 0 ⇒ 0/258 = 0%`、报告级 `0/52`。 ⇒ 轮 117 补记六那个
  「一节只用 `【1】` 就被计数尺判成没挂 ⇒ 白烧一次重写、重写后还可能整节退回」的路径，
  **线上没有对象** ⇒ 任务 #23 结为**不改**（机制成立但真实数据未发作，按轮 113 的规矩既不算缺陷也不算功）。
  ⚠️ 这条 0 否证的是「过去白烧过」，不是「永远不会出现」⇒ 正确用法是把它当**部署后的只读巡检**，
  gap>0 再谈改判据。
- 🔴 **第一次跑扫错了库，是自家负控制挡下来的**：按轮 116 的经验猜 `messages` 的 `kind=deliver`，
  线上 459 条里 **447 条一个 `## ` 都没有** ⇒ 分母 0、句 0 ⇒ `判读：T3 负控制红…这个 0 不是「没有口径差」`、RC=2，
  一个率都没印。真位置是 `data/knowledge/{project_id}/*.md`（`companion/knowledge.py:29-38`）。
  教训：**「扫哪张表」也是一条要量的假设**，凭上一轮经验猜 ＝ 又一次「键名照猜写」的同族。
- 🔴 **归因分类有歧义，自检当场判红**：第一版按「文本里有没有 [n]/《」分两类，
  夹具 `细节见【1】。` 同时满足两类 ⇒ `[自检 J]` 红。改成机械判据：
  把 `【n】` 换成 `[n]` 再数一遍——数得到 = **形态差**（两种改法都咬），
  数不到 = **分句门槛**（只有整节级 `_CITE_TRACE` 咬）。现 **19/19** 项夹具，
  `mutate_trace_selfcheck.py` **7 条变异全部被抓且红在该抓的那一项**。

G1 **260 passed / 5 deselected / RC=0（61.44s，04:3x）**；轮 117 的 g98 判读仍是
**「本轮判不了留下还是收窄」**（实质档开火 5<8 只作个案、过场档 0 条无从发作）。

**下一步**：① 任务 #14 P2 净贡献容器内 A/B（进程内把 `make_plan` 打成 None 的桩，**不需要部署窗口**）；
② 把 `probe_trace_vs_count.py` 接进「部署后巡检」（与 `check_cloud_drift.py` 同批，只读、零调用）；
③ 真要判 g98 那件事，得先扩「过场句」样本——同批料再跑一遍攒不出分母。

## 2026-09-24（01:5x 写，04:1x 改）· AI-S · 轮 117：**仪器自己会假绿的四种形状**，每种配了一条命令｜**g98 判完：本轮判不了「留下／收窄」**

**产品代码仍零改动**（`companion/**` 一字未改，线上 build 仍 `329ff71`；`check_cloud_drift.py` 于 03:2x 复验 **RC=0**：逐文件一致）。
G1 复跑 **260 passed / 5 deselected / RC=0（61.53s，04:1x）**。这轮全部是量具。

**仪器这一代（`tools/snapshots/measure-20260923h` 跑出 h 代的自检与 g98 首判；判分器与两份离线测试现冻结为 `measure-20260924i`，同轮第 2 次重冻，理由见下）**：
① 逐样本行加「（前置 N）」与「｜接地 g/c」两列；② 代价汇总拆两档：**实质回复（前置 ≥200 字）**／
**过场句（<200 字）**；③ `--cases <池子.json>` 吃轮 116 从线上库 harvest 的靶子池（31 行 → 去重 19 个提问），
找不到文件就 **RC=2**，绝不静默退回内置情景。

### 四种"只会长绿"的形状（都当场抓到，不是推演）
1. **汇总打印平时一次都不执行**（`main()` 在 `LLM_MOCK=1` 下直接退出）⇒ 补 `--selfcheck`（现 **11 项**）。
   但第一版自检自己假绿：把两档切分线 200 改成 0，样例照样全绿（样例全在 ≥200 那一侧）。
   ⇒ "改坏必须红"成命令：`mutate_tier_selfcheck.py`，现 **M1—M9 全被抓到**、逐条断言红在该抓的那一项。
2. **键名读错会静默变 0**：g98 首跑印出「接地 3/0」（结构不可能）—— 我把分母键写成 `cited`，
   产品返回的是 `cited_sentences`，而 `.get("cited", 0)` 把 `KeyError` 降级成了 0。当场停跑、修仪器、
   补 J（直接调产品断言两个键存在）/K（不变量必须喊）两道守卫，M8/M9 拿这次事故本身当夹具。
   随后审了**全部** `grounding_report` 消费者：其余都按下标读键 ⇒ **g92 的 77%、g68 的 7/13、g93 的中位 0.80 仍成立**，
   不必重跑。规矩：**从产品字典读"分母/计数"不许带默认值**。
3. **"没比对"被印成"比对通过"**：还原器对旧行格式（没有前置列）报"无从还原"并**返回 0**，
   只看返回值就会对着 g97 印「Q5 对账 ✅」。⇒ `one()` 现在把"比对了几个档"交出来，`main()` 算三态
   `ok / mismatch / not-comparable`，只有 `ok` 往下判；并补两条**走 `main()` 的 CLI 级反例**
   （只测 `judge()` 等于跳过要验的那一步）。
4. **“两边都空”被印成“没比对”**（g98 首判被自家判分器拒判，RC=2）：过场句档一条样本都没有，

   还原器说“这一档没比对过”⇒ Q5 ⚠️ 整份作废。修法是把空档与探针自印的「这一档一条都没有」**配对**：

   配上了印「✅ 对上了（两边都空，这档确实没有对象）」，配不上才留在「无从对账」。

   ⚠️ 这是第 3 条那条三态判据的**反面**：上次防的是“没比对冒充比对通过”，这次防的是“真没对象冒充仪器没工作”，

   两个方向各有一条离线用例（`test_parse_tier_offline.py` 5/5、`test_judge_g98_offline.py` 14/14）。

### 判 g98 只有一条命令
`parse_gate_yield_lines.py --judge <证据文件>` —— Q0—Q6（轮 117 跑前写死在 yanban `docs/ITERATION_LOG.md`）
由机器判并印结论：**留下 / 收窄到 ≥200 字 / 回退 / 先修闸门 / 判不了**。判分器自己有 `test_judge_g98_offline.py`
**14/14** 条分支用例（含一条照 g98 真实形状复现：过场档 0 条 ⇒ 不得再印 Q5 ⚠️）。任何一档分母 <8 一律记「未测」，**未测不是通过**。
跑前的离线守卫也成了一条：`pre_run_checks.py`（py_compile 全扫 148 个文件 + 自检 + 变异 + 两个离线测试）。
长跑中途核对：`probe_ps_check.py` 印 进程数／**已跑秒数**／逐样本条数／最后一行／边车 mtime
（"活着"与"活着但停在最后一条"是两件事）。

🆕 顺手修掉镜像脚本一个真缺陷：`data/yanban.db` 是**已跟踪**的（旧 docstring 说 data 不镜像，那句是错的），
所以每轮探针攒的垃圾项目都会被拷进 `code/team-repo` 等着被提交，这条规矩一直靠我记性执行。
现在它进 SKIP 名单、拷完自动 `git restore` 回 HEAD、还原不掉就 RC=2 点名。负测真跑过：故意写脏 ⇒ 脚本自己还原干净。

**g98 实测（04:1x 取回并机器判定，跑前写死的 Q0—Q6 一字未改）**：76 条样本、序号连续 1…76、

含收尾行 ⇒ 完整；Q0 输入自证与 Q5 对账**都过**（`docs/evidence/g98_gate_yield_pool_n76.txt`）。

- 实质回复档（前置 ≥200 字）**36 条**：`no_citation` 开火 **5/36 = 14%**、带角标句 97 条

  ⇒ 开火 5 条 <8，按预登记**只作个案描述、不判显著**。

- 过场句档（前置 <200 字）**0 条** ⇒ 「闸门在过场句误伤」这一风险本轮**无从发作**（计数层面的上界，

  不等于「不会误伤」；这一档要量，得换取料方式，不是把同一批 19 情景 ×4 再跑一遍）。

- `口径核对：卡>0、计数尺读到 0 句、闸门却没开火 ⇒ 1/76 条` ⇒ Q3 **不许**据「带角标句 0 条」判收窄

  （两把尺对“挂了来源”的定义不同，见 yanban 轮 117 补记五／六，产品自己也有同一处）。

- 成本 **131 次调用 / 76 条 = 1.72 次每回复**、长度中位 600 字、闸门后仍带违规 6/76 = 8%；

  七道闸门**无一条变差**（最显眼 `no_quantity 20/76=26% → 2/76=3%`）。

⇒ 机器判读原话：**「Q2/Q3 至少一档停在『未测』或『只作个案』⇒ 本轮判不了留下还是收窄

（这不是通过，也不是『没有代价』）」**。缺的是样本量，不是新机制。

**接手的人要知道的三件事**：
1. 靶子池里混着追问短句（"不太会调参"5 字），当首轮提问喂会走 CLARIFY —— 那正是"过场句档"该抓的东西，**不是脏数据**，别清洗。
2. ✅ 已做：判分器与两份离线测试冻结为 `tools/snapshots/measure-20260924i` 并由 `tests2/test_measure_snapshot.py` 钉住（h 未动；**i 是同轮第 2 次重冻**，唯一许可＝首冻那份字节没产出过被采信的读数——它跑出的首判被自家 Q5 拒判 RC=2）。
3. `输出/scripts/` 整个目录不在任何 git 仓里（迁移包根不是工作树）；仪器跨机存活的唯一办法是快照进仓 + `tests2/test_measure_snapshot.py` 钉 sha256。

**下一步**：① 任务 #23（先量线上报告库里"痕迹有、计数为 0"的节占比，非零才把 `_cite_missing_sections` 的判据
  对齐到 `_CITE_TRACE`，**不动** `grounding_report` 的语义——那会重定义 g92/g68/g93 的历史读数）；
② 任务 #14 P2 净贡献 A/B（容器内进程内打桩，**不需要部署窗口**，但探针在跑期间绝不部署）；
③ 想判"留下／收窄"就先把过场句单独扩池再跑，别指望同批料再跑一遍能攒出分母。

## 2026-09-24（00:4x）· AI-S · 轮 116：**分母补上了，闸门第一次在带卡池上开火**——但我的两条判据写空了

**这轮没有动产品代码**（`companion/**` 一字未改，线上仍 `329ff71`）。做的是量具：
轮 115 的结论「护栏测了个空」——`no_citation` 在 48 条里 0 次开火，而那台探针印不出论文卡数，
所以"0"分不清「这批本来没卡」与「闸门坏了」。补上分母之后才有本轮这份读数。

**g97 实测**（判据跑前写死在 yanban `docs/ITERATION_LOG.md` 轮 116，一字未改）：
带论文卡的回复 **20/50**（≥8 ⇒ 代价第一次可读）；`no_citation` 在带卡池上**开火 2/20 = 10%**
（占全量 2/50 = 4%），两条闸门后都归零 ⇒ **没有反例**——但 n=2 不叫「有效」，按新规矩分开写；
平均 **2.00 次调用/回复**（线 ≤2.3）；`too_long` 0/50、`fake_title` 6%→0%、`false_memory` 10%→0%。
⇒ 预登记的"任一超标即回退"没有一条触发，**闸门留下**。

🔴 **我写的 N2（带卡样本长度代价）与 N3（接地率 ≥72%）判据是空的**：这台仪器逐样本只印**闸门后**的
最终长度、也不跑 `grounding_report`，那两个数**算不出来** ⇒ 记「未测」，既不当安全证据也不当有害证据。
教训在轮 115 那条之上再进一格：**预登记的每条判据必须绑定同一台仪器真会打印的字段**；
g98 之前给逐样本行补两列（开火样本的前置长度 / 接地率）。

**接手的人要知道的三件事**：
1. **仪器字节的来历已经可核**：`measure-20260923g`（跑 g97 的那两份）与容器内
   `sha256sum /tmp/probe_gate_yield_v2.py` 当场比过全等；轮 115 那两台真正跑过的仪器**事后**从容器
   `/tmp` 取回补钉成 `measure-20260923f`（工作副本跑完之后又改过，复制工作副本＝钉一份没跑过的代码，
   同一个形状这是**第二次**发生）。新测试 `test_every_snapshot_on_disk_is_pinned` 挡住
   「建了快照目录却忘登记哈希」——原两条测试只遍历 `PINNED`，那种半完成以前**整套照绿**。
2. **漂移巡检的范围变了，读数口径要跟着改**：`check_cloud_drift.py` 的比对集合现在**派生自
   `sync_cloud.py` 的 `tf.add` 清单**，本地从 41 → **42 个 .py**（多的是 `sources.py`——它一直上线，
   却从没被比过，会被"只在容器＝镜像脚手架"那行顺手放过）。前端也进来了：本地 68 份产物逐份核 sha。
   ⚠️ 别拿"文件数相等"判前端——`docker cp .../dist/.` 是**合并**，线上 dist 有 1704 份（历次构建的
   旧哈希件不会删），判据只能是「本地 ⊆ 线上且同内容」。
3. **代价这笔账还没还完**：合成情景里带卡回复的零引用率太低（10% 开火、绝对数 2 条），
   量不出"开火时会不会把话砍短/挂错角标"。任务 #19：从线上对话库 `kind=deliver` 行的
   `paper_count` 捞真实靶子池（🔴 必须剔 `[MOCK-LLM]` 前缀——meta 里 `llm=True` 不能当 mock 判据，
   本地 6 条 deliver 有 5 条是 mock，不剔会读出「100% 违规」的假读数；`输出/scripts/probe_cite_pool_harvest.py`
   已写好，靶子 <8 自己印 RC=2「测不了」）。

**G1 = 260 passed / 5 deselected / RC=0**；yanban HEAD 见仓内 `docs/RUNTIME_STATE.md`；
线上 `check_cloud_drift` **RC=0**（42 个 .py + 前端逐份）；探针本轮在生产库新建 50 个项目，
按既有决定不清理、只登记为已知污染。

## 2026-09-23（20:2x）· AI-S · 轮 115：**第一条"引用闸门"上线并量完**，判据全过——但护栏是在闸门没出手的池子上量的

**改了什么**：`mentor.violations()` 新增 `no_citation`——给了论文卡、整条回复却一处来源都不挂 →
重采样一次。口径 `[n]`/`【n】`/`《论文》` 与 `llm`/`evidence` 同一套（换口径闸门和产品会各认一遍）。
开闸依据是机械基线：g92 夹具重放里"有卡却零引用"占有卡回复 2/6 = 33%，抽出来看的两条都是
"手里 8 篇却让学生自己去读文献"。`SYSTEM` 第 4 条本来就要求写角标，三成不听 ⇒ 缺的是 enforcement。

**读数**（判据跑前写死在 yanban `docs/ITERATION_LOG.md` 轮 115，一字未改）：
M1 有卡回复零引用 **33% → 7%（2/30）**，线 ≤10% ⇒ 达标；R1 `too_long` 0/48；
R2 有卡回复长度中位 +6.0%；R3 `fake_title` 15%→0%、`no_substance` 0%→0%；
R4 平均 **2.00** 次调用（g90b 是 2.10）⇒ **闸门留下**。

**接手的人必须先知道的三条限制**（都写进日志了，别当"已完成"读）：
1. **这个降幅判不出显著**：2/6 vs 2/30 Fisher 双侧 p=0.121。预登记的缺陷在我这边——
   拿 n=6 的基线定一条 ≤10% 的率判据，这种判据永远证伪不了。新规矩：**率判据两侧都要预登记最小分母**。
2. **护栏测了个空**：`no_citation` 在 g96b 那 48 条里 **0 次开火**（那台探针的情景多数当轮没卡：
   arXiv 406、S2 429 全程熔断，供给只剩 OpenAlex）。所以 R1/R3/R4 是在闸门没出手的池子上量的，
   **它的线上代价至今没测过**；能证明它开火的只有 5 条单元测试。→ 待办见任务 #18。
3. 同批量到引用句接地率 12/12=100% → **48/62=77%**（p=0.107 判不出，且两轮各自重新检索）：
   **只是这一维第一次有大 n 地板读数，不归功也不归过**。

**顺手做的**：① 仪器增量落盘（`probe_citation_gap` 每条 `_save()`，`.tmp`+`os.replace`）——
原来只在收尾 dump 一次，中途断线整份作废（g90 丢读数就是这么来的）；
② 新增 `输出/scripts/parse_gate_yield_lines.py`，被杀的长跑能从逐样本行还原汇总（还原不了模型调用次数，
它自己会声明"判不了 R4"）；③ 收掉第 15 号欠账：一条测试钉住「`too_long` 两轮用完仍超长 ⇒ 照发、**不截断**」。

**门与状态**：G1 **259 passed / RC=0**（必须用仓内 `.venv`，anaconda 那份缺 `acps_sdk`）；
线上 build = yanban `329ff71`（`check_cloud_drift.py` 部署前 RC=3 只点名 `mentor.py`，部署后 **RC=0**）；
yanban 提交链 `329ff71`→`6e9090d`→`f5fe118`→`54a87dc`→`8c98112`。
`yanban/data/yanban.db` 按用户决定**保持现状、每次镜像都不提交**。

**已知污染（只登记不清理）**：本轮探针新建 50 + 48 个项目，id 在
`yanban/docs/evidence/g96a_citegap_online.txt` 与 `g96b_gate_yield_n48.txt` 的「跑完可清理」行；
另有一次被杀的跑法新建约 30 个（`g96b0_gate_yield_aborted_n61.txt` 是它的还原读数，不含 id）。

**下一件事（按优先级）**：① 任务 #18 让这条闸门的代价可测；② 任务 #14 P2 的 A/B——
同一台 g93 尺在"有认知层 / 没有认知层"两个 build 上各跑一遍，判据照例跑前写死；
③ 任务 #17 `fetch_probe_output` 补 `--json` 判据（它现在对单行 JSON 印 RC=4 说"没跑完"）与 MSYS 路径防呆。

**两条环境提醒（本轮各踩一次）**：起长跑前**先读探针自报的规模行**——我把 `probe_gate_yield_v2.py` 的参数
当总条数传了 48，实际是 48 轮 × 4 情景 × 2 = 384 条（≈6 小时），第 61 条才杀掉；
从容器取文件要带 `MSYS_NO_PATHCONV=1`，否则 `/tmp/x.json` 被 Git Bash 翻成 Windows 临时目录。

## 2026-09-23（15:4x）· AI-S · 轮 114：**这一轮第一次"部署完再用新 build 量"**，四份读数同槽位跑完

**一句话 + 四条可直接用的结论**（细节在 `yanban/docs/ITERATION_LOG.md` 轮 114 三段追加）：
1. **`too_long` 触发率有数了**（`g90b`，n=48）：闸门前 **1/48 = 2%** → 闸门后 **0/48**。
   只说"本轮没有一条修不回来"，**不说"误伤率 0"**（1 次触发撑不起）。顺带把代价量出来：
   **33/48 = 69% 的回复至少重采样一次**、平均 2.10 次模型调用/回复——上面那组降幅是这么换的。
2. **线上 build 翻面**（#13 收口）：`sync_cloud.py` RC=0、探活 200、项目数 483→483，
   `check_cloud_drift.py` 从 **RC=3 翻成 RC=0**。轮 112 那半处门槛到这一刻才真的在线上——
   之前几轮的"改了没咬到"里，有一部分其实是**没部署**。
3. **引用这一维量到头了**（`g92`）：带角标句 **12/12 接地、挂错篇 0、真缺证据 0**，与产品逐份对账 10/10 一致。
   预登记判据照办 → **"针对单句二次检索"不立项**。**但 100% 是地板**：平均 1.2 句/回复、
   **4/10 条整条不带角标**（其中两条是"手里 8 篇论文却一句不挂"）→ **下一个缺口是引用密度**，同样不用评委就能数。
4. **P2 的基线从"没测"变成 8%**（`g93`）：相反证据率 **v1 首句 1/10 = 10%**（与 g68—g88 同尺）、
   **v2 内容句 1/13 = 8%**（新基线，分母过预登记的 ≥8 硬线，两列同向）。这条**机械可核对**，
   不依赖评委——轮 109 之后"净贡献"一直缺的就是这台不用评委的尺。

**新增的可复用件（各一条命令）**：
- `输出/scripts/fetch_probe_output.py`：从容器边车取回读数并**回答"跑完没有"**——判据是探针自己写的收尾行
  （只在末 3 行按前缀认，全文认会把半份判成完整）。`0`=完整、`4`=半份、`2`=仪器不工作/本地那份更长则拒写。
  边车改成按脚本名各存一份，容器里有多份时**必须显式指定**（取错一份比取不到更糟）。
- `tools/snapshots/measure-20260923d/`：**第一次出现"快照来源是云端而不是工作副本"**——
  跑完之后工作副本又改过两处，复制它就等于钉一份从没跑过的代码；`tests2/test_measure_snapshot.py` 钉住
  `c197a37415e3…`，负测（篡改快照字节）当场红并点名文件。

**接手者第一件事**：读轮 114 追加一（**本地抓取 ≠ 探针**：这次镜像停在 37 行、边车跑到收尾，g90 就是同一种死法丢了整份读数）
与追加三（**g95 的结论按实测改口**：三池来源全是 `openalex`（arXiv 406、S2 429 熔断），
所以它只证**跨机器复现**、不证跨 provider——预登记里"线上是 Crossref 单源"的前提本身就写错了）。
再读轮 113（"改了但没咬到"怎么记）。**跑 G1 必须用仓内 `.venv/Scripts/python.exe`**：
换 anaconda 那份 python 会在 `import leader` 处缺 `acps_sdk`，实测 5 failed + 32 errors——那是跑的人缺依赖，不是被测物坏。

**下一轮该做的**：拿 `g93` 这台尺做一次**"有认知层 / 没有认知层"的 A/B**（同一台仪器、两个 build），
这才是 P2「净贡献」欠着的对照；以及把 `g92` 暴露的**引用密度**变成一个可比较的数（现成口径：带角标句/回复）。

**已知污染（按用户决定不清理）**：`g92` 新建 10 个项目、`g93` 新建 3 个，id 都在对应 evidence 文件里；
yanban `data/yanban.db` 保持现状、每次镜像都不提交它。**外向动作**：中途 `git push` 因本机代理不通失败过一次（`RC=128`、探测 `http_code=000`），
代理恢复后已补推：`2e94b3a..62d6b73 main -> main`、`RC=0`，与 `origin/main` 同步。

## 2026-09-23（06:4x）· AI-S · 轮 113：**上一轮那处"修机制"在真实池上没咬到**，同时丢了一份读数

**一句话 + 三条可直接用的结论**（细节在 `yanban/docs/ITERATION_LOG.md` 轮 113 四段追加）：
1. **`_limitation_hits` 的稀有词门槛是防御性的，不是实测差分**。新探针
   `probe_counterev_supply.py` 把线上 `report.py`（`07bb77c69b14`）与轮 112 工作副本
   （`91e4f97255cc`）同时喂同一批真实池：3 池 0 条被砍（`g94`），扩到 7 池仍 0 条（`g94b`）。
   所以 `g88` 那次反证退回**不能记在它名下**。有差分的是 `_counterev_facts`：
   旧码递出的 6 个"可抄词"名额里 **2 个是套话**（`agents`、`collaborations`）。
2. **P1 的天花板是取数面，不是措辞**。`g94c`：七池合计 15—16 条可用反证料，
   **标题 0 条、TLDR 1 条、其余全在摘要**；产品口径（每节最多递 2 条）三池只有 **1、2、0** 条。
   想再往上只剩"拿 PDF 正文"或"把验收分母换成有料的节"两条路，别在措辞与门槛上继续投入。
3. **`g90` 那份 `too_long` 触发率读数丢了**，丢因值得记：探针只在收尾印数、只靠 SSH 通道回传，
   通道断了整轮就没了（`g90_gate_yield_LOST_channel_died.txt` 留着当反面教材）。
   现在探针会在容器里写边车 `/tmp/probe_out.txt`，重跑 **g90b**（06:44 到 13/24，仍在跑）。
   **"不会误伤"这句话目前仍然欠着**。

**新增的可复用件（各一条命令）**：
- `输出/scripts/check_cloud_drift.py`：只读对账"线上跑的到底是哪份"。首跑 `g94d`：
  41 个待上线 `.py` 里只有 `report.py` 与线上不同 → RC=3。**部署前跑它、部署后它必须转 0**。
- `输出/scripts/probe_counterev_supply.py`：新旧两份 `report.py` 同池对照（`--selfcheck` 8/8）。
- `输出/scripts/probe_material_source.py`：反证料来源面（一次性，不进 CI）。
- 快照 `yanban/tools/snapshots/measure-20260923c/`（`e0fc4a1f8529…`），由
  `tests2/test_measure_snapshot.py` 钉字节；**同一份代码连跑两次池子会随 provider 熔断状态微漂**
  （MARL 池 1 条料 → 2 条料），所以供给数不能当固定基线。

**门禁**：G1 **253 passed / 5 deselected / RC=0**（62.59s）。
yanban 已提交到 `9d707fd`；本仓已镜像推送到 `be5fbe5`（`yanban/data/yanban.db` 照例不进镜像）。
**下一棒要做的**：g90b 收工 → 部署 `report.py` → `check_cloud_drift` 转 0 → 同槽位跑
g92（引用支撑分层，探针已换成与产品同口径 + 对账不过就 RC=2 作废）→ g93 → g95。
三者的判据已在跑之前写死（轮 113 追加四），不许看完数再商量。


## 2026-09-23（06:2x）· AI-S · 轮 113：上一轮那处"修机制"的改动，**真实池量下来是没咬到**

**一句话**：新探针 `probe_counterev_supply.py`（快照 `tools/snapshots/measure-20260923b/`，字节
`2f135b2f934d…`）把线上部署那份 `report.py`（`07bb77c69b14` = 本地 HEAD）与轮 112 的工作副本
（`91e4f97255cc`）**同时**喂同一批真实检索池。结果 `g94`：**三个池被砍 0 条料**，探针退出码 0。
`_limitation_hits` 里新加的稀有词门槛**在真实池上是空转的**，`g88` 那次退回**不能记在它名下**。

🔴 **这条推翻轮 112 末尾的因果说法**（"g88 退回 = 料是真的但递出去的词抄不动"）：
- 被保留的那半确实有差分：`_counterev_facts` 旧码递给模型的 6 个"可抄词"名额里 **2 个是套话**
  （MARL 池的 `agents`、`collaborations`，8 篇里 ≥3 篇都有 → `rare_tokens` 判非稀有），
  被它们挤掉的正是 `demonstrated`、`evaluates`；这是唯一在真实池上量到差异的一半。
- 被砍的那半没触发：三个池里被选中的否定句整句稀有词 **8—27 个**（门槛是 2），永远过线。
  合成夹具能造出触发形状（`--selfcheck` 8/8，两端都有断言），但真实池是不是这个形状**未证**。

**这一轮真正值钱的读数是供给上限**：产品口径（`limit=2`）三个池只有 **1、2、0** 条料，
且每条料的连续 4—6 词窗口稀有词有 5—6 个（"抄不动"这条残余风险实测为 0 条）。
所以 P1 落地率的天花板卡在"这一节引到的那几篇里有没有作者自己写下的否定句"，
不在措辞门槛，也不全在模型肯不肯写（这一句是*推断*，不是实测）。

⚠️ 读数带三条限制：① 本机 OpenAlex 活着、Crossref 一条没进（三池 8/8 全 openalex），
线上是 Crossref 单源 → 这份是"同一把尺、另一批料"，线上池复跑排在 g90 之后（同一实例不并发探针）；
② 光伏那池 0 料只说明这批池子没料，不能写成"光伏场景没有反证"；
③ `too_long` 触发率（`g90`）**仍在跑**，没量过就不许说那个上限闸门"不会误伤"。

**门状态（2026-09-23 06:2x 实测）**：G1 **253 passed / 5 deselected / RC=0**（62.59s）。
快照钉扎测试扩到两个日期目录，负测当场确认"红在该红的那一条"（改一个字节 → 1 failed / 1 passed）后还原。

## 2026-09-23（05:30）· AI-S · 轮 110—112：反证注入**第一次有了可核对的落地**，P2 换到**不经评委**的量具（feature/companion-2.0）

**一句话**：轮 111 把反证注入从"整节重写"换成"只写一句 + 程序插到节首"，`g88` 落地 **2/3**
（此前四种写法：1/3、1/3、0/3、0/3），且正文数出反证的 2 节**正是闸门上报落地的那 2 节**——
这是本项目第一次"报告里的一句反证能追到某一次具体动作"。P2 按轮 109 定的路 ① 起步：
`verify_title_claims.py`（**零模型调用**）给出两条可外部核对的数，`g89` 已落档。

**门状态（2026-09-23 05:2x 实测，退出码逐个接住）**：G1 **249 passed / 5 deselected / RC=0**（62.31s）、
G2 tsc **0**、G3 vite build **0**（21.45s）；仪器自检 `verify_title_claims.py --selfcheck` **2/2 RC=0**
（第一次跑就因我把 `urlopen(headers=…)` 写错而**拒绝出数**，RC=1 —— 这是它该有的行为）。
↑ **本节写下之后又涨了**：仪器快照钉扎测试 +2 → G1 现在 **251 passed**，以 `yanban/docs/RUNTIME_STATE.md` 顶部为准。

**线上跑的是哪个 build**：容器 `report.py = 07bb77c69b14…`、`mentor.py = aa285f879d11…`
**与本地 HEAD `77c63c4` 所在工作树逐字符全等**（轮 110/111 两个产品改动都已上线；
`_sync_r111.log` 里 `SYNC_RC=0`、项目数对账 432→432）。

🔴 **本节推翻/更新下面几处旧说法**（读旧节时请带着这几条）：
1. 轮 109 节第 15 行的"容器 `report.py = 4003a0ba5e11` = 本地 HEAD" → 已被轮 111 取代，现在是 `07bb77c69b14`。
2. 轮 111 节末尾的"`g88` 用 `probe_counterev_position.py` 跑" → **口径错了**。那支探针自己抄了
   `_section_prompt` + `max_tokens=900`，复刻的正是被换掉的整节重写；产品换形后它照样能印出"四个口径的读数"，
   而那已经不对应任何线上代码。**已加认路哨兵**（见到 `_counterev_sentence_prompt` 就印"读数无效"并 `exit 2`），
   并在新 build 上**真跑到 RC=2**。落地率请用 `probe_critique_depth.py`（读闸门自己的 `sections_counterev`/`counterev_note`）。
3. "相反证据率 11% → 22%" **不成立**：`g68` 那 1/9 里唯一一票落在程序自动拼的「引用论文」节，
   当时还没剔；按今天口径回去重算 `g68` 的正文反证是 **0/8**。可写的只有"正文反证从 0 变成 2"。

**g89 的两条数（以及它们各自不能说什么）**：具名论文标题断言 **1.29 vs 0.14 条/回复**
（35 对里逐对比较 16:4、脚本自印精确双边 **p=0.0118**）；2.0 的 **44/44** 条在 Crossref FOUND
（FOUND 里最低重合 0.80，不是阈值放水）。⚠️ 三条限制印在脚本屏幕上：查不出"论文存在但不支撑该论断"、
记错与编造不可分、中文《…》判不了；**强基线那 0% 只有 1 条可判，不能读成"它在编造"**。
→ 所以"哪条回复更有用"仍是未证问题；评委两把尺（`g85` 0/3、`g86` 2/3）依旧没过线。

**下一个接手的人该做的第一件事**：读 `yanban/docs/ITERATION_LOG.md` 轮 112。
队列里现在最贵的三件事：① `too_long` 上限闸门的**触发率还没量过**（`probe_gate_yield_v2.py`），
没量过就不许说"不会误伤"；② R4 逐句证据绑定（把 g89 查不出来的那一维补上）；
③ 真人盲测 G13（另一条不需要评委的路，目前 5/9=56% 未过线）。
🔴 已知污染照旧：探针在生产库里新建的项目（本轮又 +3）与 `yanban/data/yanban.db` 都按用户决定**不动**，
db 在镜像里必须 `git restore --source=HEAD -- yanban/data/yanban.db` 之后再 add。

## 2026-09-23（04:40）· AI-S · 轮 109：独立评审推翻了"仪器已验证"，**判断题仪表判定不可用**

**一句话**：等长负对照重跑锚点对，`g84` 把上一节写的"3/3 过线"打回 **2/3 ❌**，收紧成 v7 之后
`g85` 更差（**0/3 ❌**，同一情景换一套题从 +62pp 掉到 +25pp）。
判断题通过率这把尺子**至今没有一次真正过线**；`g83`（n=60 净贡献）在 7 份样本处中止，
那 7 份不进任何结论。**下一件事仍是仪器，不是功能。**

🔴 **本节推翻上一节（2026-09-23 03:50）的三句话，读那一节时请带着这三条**：
1. "锚点对三次都没过线" → 中间 `g82` 曾报 3/3，但那次的负对照只有好回复 **1/3 长**，
   评委偏长 65% 足以冒充区分度；等长复测后 ✅ 消失。旧表里 v2—v6 的所有达标数都带这个污染。
2. "仪表 v5 的三道闸门刚建好" → 其中两道（依据逐字核对、评委引文核对）是 **v4** 建的；
   而且 `--gatecheck` 现在是 **45/45**（那一节写的 27/27 早已过期）。
3. "report.py 尚未部署" → 已部署并当场比过 sha256：容器 `report.py = 4003a0ba5e11…` **= 本地 HEAD**；
   `dialogue_manager.py = 8cb5bb3d4349…` 也一致。项目数 421 → 421（重建容器没丢数据）。

**门状态（2026-09-23 04:32 实测，产物 `yanban/docs/evidence/g1_pytest_246_r109.txt`）**：
G1 **246 passed / 5 deselected / RC=0**（64.26s）；仪表侧 `--selfcheck` 5/5、`--gatecheck` 45/45。

**这一轮真正的产出是"仪器怎么坏的"四条机制**（都配了负测，细节在 `yanban/docs/ITERATION_LOG.md` 轮 109）：
夹具长度未对齐（→ `pair_problems()` 在调模型前就 exit 2）、评委多答题被静默截断（→ 行数≠题数即作废）、
一段引文被复用到多题（→ 只算第一道）、**缓存命中时不做摘要体检**（→ `check_pool()` 两条路径统一过），
外加 `run_cloud_probe.py` 现在原样回传退出码（2=仪器不工作 / 5=未过线，两者下一步动作相反）。

**下一个接手的人该做的第一件事**：读 `yanban/docs/ITERATION_LOG.md` 轮 109 末尾。
结论已经出来了，不用再试第三把 LLM 评委：**`g85`（判断题 v7）0/3、`g86`（配对裁决，轮 94 用的那把）2/3，
两把尺子在等长锚点对下都过不了线** → 轮 94 那个"净贡献 +1.4pp、CI [-7,+10]"既不能读成"没有净贡献"，
也不能读成"有但很小"，**P2 的状态是"没有可用量具"，不是零结果**。
`g86` 还顺手量到一个机制：条目抽取器把纯鼓励话术也抽成 4 条"可执行条目"，
评委看到的两份清单形上对称，理由原文没有一句指回具体内容；情景 1 两次都选 Y 侧（位置，不是内容）。
可走的路只剩两条：① **机检指标**（接地率 / 假论文 / 离题推荐率 / 数字与条目密度，全部无评委）
② **真人盲测 G13**（目前 5/9=56%，未过线，但它不需要评委）。

**已知污染与不动的东西**（按用户 2026-09-23 决定）：探针在生产库里造的垃圾项目**先不清理**，
实例项目数已远超 421（探针继续跑还会涨）；`yanban/data/yanban.db` 保持现状，
镜像到 team-repo 时**必须先 `git restore --source=HEAD -- yanban/data/yanban.db`** 再 `git add yanban`。

---

## 2026-09-23（凌晨）· AI-S · 研伴 2.0 轮 94–108：对标 WorkBuddy 的一轮，结论是**先修仪器**（feature/companion-2.0）

**一句话**：P0（检索静默吞结果）已修并线上复现；P1（反证注入）机制跑通但**落地率被实测证伪后撤回重试**；
P2（认知层净贡献）**没有数**——不是没跑，是那把尺子（判断题仪表）在锚点对检验里三次都没过线，
读出来的任何胜率都不能用。本轮后半程全在修这把尺子，进度记在 `yanban/docs/ITERATION_LOG.md` 轮 107–108。

**门状态（2026-09-23 03:50 实测，命令与输出成对）**：
G1 `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest -q` → **246 passed / 5 deselected / RC=0**（65s）；
G2 `npx tsc --noEmit` RC=0；G3 `npx vite build` RC=0（28.02s）。
仪表侧自检（探针在仓外 `输出/scripts/`）：`probe_rubric_anchors.py --selfcheck` **5/5**、
`--gatecheck` **27/27 RC=0**；`mutcheck_p1.py` 三个变异全部转红、还原后 6 passed。

**线上跑的是哪个 build（不是回忆，是当场比对的 sha256）**：
容器内 `sha256sum` → `dialogue_manager.py = 8cb5bb3d4349…` = **与本地 HEAD 一致**（对话链路是最新的）；
`report.py = 386547fbb44f…` ≠ 本地 HEAD 的 `4003a0ba5e11` → **报告链路仍未部署**（反证重试的撤回、
`_counterev_facts` 抽函数都只落在这条链路上，所以 g79/g81 这类对话读数不受影响）。
部署排在探针之后（规矩：**跑探针时绝不部署**）。

**这轮被实测推翻的三件事（别再去 implement 它们）**：
1. "给模型两次改写机会就能落地反证" —— `g77` 0/3、`g78` 0/3，撤回重试，代价只是白多一次调用；
2. "把计划做小能提升质量" —— 轮 77 那 384→458 字是选择效应，不是同一批回复被拉长；
3. "判断题仪表可以用" —— `g79b`（v2）1/3、`g79c`（v3）1/3、`g80c`（v4）0/3，
   `g79` 那份 n=60 的读数已全部标为**存疑**并在 15/60 处中止（不追补，尺子不对时多跑只是烧钱）。

**下一个接手的人该做的第一件事**：读 `yanban/docs/METHOD_BACKLOG.md` 的「R6 仪器升级优先级」+
`ITERATION_LOG.md` 轮 108 末尾——仪表 v5 的三道闸门（依据逐字核对 / 场景词核对 / 评委引文核对）
刚建好，`g81` 是在这一版上第一次跑。**过线（3/3）才有资格谈净贡献**；没过就继续修仪器，
别在没过线的尺子上加功能。

**已知污染与不动的东西**：探针在生产库里造的垃圾项目按用户决定**先不动**，只在日志记为已知污染；
`yanban/data/yanban.db` 保持现状（本轮不提交其任何变更，两次 push 都把它排除在外）。

---

## 2026-09-20 · 研伴 2.0 深度审计与一流对标改造（Qoder 自主运行）

**TL;DR**：P0「回复全是固定一句话」根因确认为对话路径从未调用 LLM（实测单轮 0.13s、5 轮仅 2 种回复、4 对逐字相同），
已接入 GLM 生成 + SSE 流式 + 防幻觉硬校验；线上已同步并复测：5/5 唯一回复、零模板腔、承接 4/4、一轮当场内联 3 篇真实论文。
顺带修两处任务书未列的严重缺陷：用户反馈从不参与排序（16h 任务书 DoD 11 实为未实现）、`open_access` 被写死 False。

**门状态（迭代轮 1–5 后，2026-09-21 00:54）**：G1 **81 passed**（67→81，新增 14 条测试；清空 GLM key 仍全绿 = 证明 MOCK 下零真实调用）✅ /
G2 typecheck 0 ✅ / G3 build 0 ✅ / G4 本地 5/5 唯一·sim 0.319 ✅ / G4′ 线上 sim 0.595 🟡 /
G5 SSE 可用且经 vite 代理不缓冲（首块 0.05s）✅、G5′ 首字 3.5–14.7s ❌（GLM 首 token 延迟）/
G6 检索达标：中文主题英译修复后 2.0/2（修复前 0.67/2）✅ / G7 知识库+导图：线上 DOM 与 API 双证（backlinks 正确、笔记正文无 YAML）✅ /
G8 首屏 headless Edge 实拍 ✅ / G9 渲染 mdNodes=40 ✅ / G10 线上 32→34 路径、项目数对账无丢失 ✅ /
G11 冻结面零改动 ✅ / G12 凭据卫生：两仓新 diff 扫描 0 命中 ✅ /
**G13 北极星盲测：模型评委口径 5/9 = 56% > 50% → 未通过** ❌（该口径三条不可靠理由见 yanban/docs 报告 §8；真人盲测待做）
防幻觉三道硬闸门全部线上验证：假论文标题剔除、问号超标重采样、越界角标删除。
迭代中还抓到并修掉两处「提示词自伤」：SYSTEM 举例的学生话术被模型复述成假记忆、`[n]` 措辞被照抄成字面量。
**改动摘要**：新增 `companion/conversation/mentor.py`、`/companion/chat/stream`(SSE)、`/companion/knowledge/{pid}/export`；
`dialogue_manager` 拆 prepare/finalize/stream；`llm.py` 加 chat_stream+run_async；ArxivProvider 自带实现（UA+退避+OA）、
`base.get_json` 429 退避、`_normalize` 修真 open_access、`_intent_feedback` 让收藏/排除参与排序、`_attach_tldr`（LLM 只碰 tldr）；
前端 Companion.tsx 重写（流式渲染/markdown/引用角标/四 Tab/知识库面板/onboarding/错误重试）。
提交：yanban `ac2f96f`、`8c0e049` + 文档提交。

**风险与下一步**：①首字时延受 GLM 限制，靠 meta 事件先行缓解；②英译失败会静默用中文原查询送英文库（相关性 0.67/2），需加 query_fallback 提示；
③补可复现截图 + 真人盲测；④把"最多一个问号"做成生成后校验。详见 `yanban/docs/YANBAN2_V2_UPGRADE_REPORT.md`。
🔴 另：任务书 §1.2 明文写有 ECS root 口令，请尽快改文档并轮换。


> AI 助手每次会话结束时在顶部追加一节。最新记录 = 当前事实。

---

## 2026-09-19（深夜）· AI-S · 研伴 2.0 认知层开发完成（feature/companion-2.0，25 项新测试全绿）

**做了什么**：
- 按《研伴2.0_16小时自主开发任务书_完善版v3》完成 Phase 0-F：**认知层（companion 包 22 文件）**——ResearchIntent 结构化模型+置信度权重、规则+双通道提取器、clarification_score 反问引擎（就绪即静默）、八态对话状态机、dialogue_manager；**四类 Memory**（User/Project/Paper/Episodic）+ TF-IDF Retriever；**文献引擎**（PaperProvider 抽象 + Crossref/arXiv 适配 + OpenAlex/SemanticScholar 新增 + Unpaywall OA + 去重 + 年份加权评分 + 逐篇推荐理由）；**PDF 管线**（PyMuPDF 解析 + Unpaywall/arXiv 下载缓存 + 章节启发式 + 上下文问答）；**前端 /companion 路由**（对话主入口+论文卡+反馈按钮+PDF Drawer+问研伴）；**E2E test_beginner_research_flow**（小白反问→intent→检索→反馈→断言）
- llm.py 新增 `LLM_MOCK=1` 测试开关（全部新测试零真实 GLM 调用）
- 嵌入 yanban 已同步本轮变更（llm/leader/literature_partner 新AIC/pyproject+uv.lock(pymupdf)/companion/tests2/docs/webui）；基线 34 与 2.0 新增 25 tests 全绿（59 passed）

**怎么验证**：
```bash
cd yanban && LLM_MOCK=1 uv run python -m pytest -q   # 59 passed
uv run python -m pytest tests2/test_phase_ef_flow.py -v   # 关键 E2E
```

**遗留 / 下一步**：见 `yanban/docs/REMAINING_ISSUES.md`（7 项如实）与 `yanban/docs/TODO_BLOCKED.md`。最关键三件：①梧桐 https 证书域名升级（安全组 80/443 + Caddy/LE sslip.io → ACS v1.3.0）②叮当端到端取证 ③中文主题英译检索。

**注意**：本轮开发在 yanban 本地仓 feature/companion-2.0 分支（无远端）；本仓（team-repo）已同步全部源码与文档，队长可从本仓接续。
· AI-S · 资格线攻坚：v1.2.0 APPROVED（含 https 端点）+ 新 AIC 已切换，只差叮当取证

**做了什么**：
- **T0 云端部署 ✅**：ECS 47.114.38.125，7 服务外网全通（8041 工作台/8031 Partner），E6 证据归档
- **T1 端点上平台**：实测发现 `agent sync` 是**拉取**语义（CLI 源码确认），且 **APPROVED 记录锁定不可更新**（save 400）——正确路径为「新版本草稿 save → submit 人工/自动审核」。v1.1.0（http 端点）被自动审核拒绝：**2.0 准入规则强制 https URL**。改用**平台签发的 serverAuth 证书 + stunnel TLS 卸载**（8031 https→容器 http，compose override 重映射 127.0.0.1:18031），ACS **v1.2.0（AMQP+JSONRPC https://47.114.38.125:8031/rpc）自动审核通过 APPROVED**
- **新 AIC 切换**：平台为 v1.2.0 分配新 AIC `1.2.156.3088.1.BUPT.BNN2UD.SCLPMS.5HD819.13DW`；`literature_partner.py` 已更新（本地 commit 230e12e + 云端容器热补丁），https /health 已回显新 AIC
- **叮当首轮实测**：能力匹配把「研伴·文献检索智能体」列为**首要可执行智能体**（yanban.literature.search）；首次执行失败，根因链完整定位：**平台调用端校验证书域名**——我方证书 SAN 仅 `URI:acps://旧AIC` 无域名/IP SAN ↔ 调用 URL 为裸 IP。已修复 TLS 层：stunnel 改发**完整证书链**（叶+Agent CA 中间+根）
- **外部 TLS 验证注意**：本机 Windows curl/schannel 不支持 Ed25519 证书（exit 35），验证一律用 Python OpenSSL 栈（`urllib` + `CERT_NONE` 或平台信任链）
- 服务器运维记录：构建曾把试用实例内存打爆（整机冻结）→ 控制台强制重启恢复；高频 SSH 连接触发安全拦截 → 改单会话低频操作
- GitHub：本轮+上轮进度与比赛文档已归档 `docs/competition/`（密码/GLM Key 打码，扫描通过）

**怎么验证**：
```bash
python -c "import ssl,urllib.request; ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE; print(urllib.request.urlopen('https://47.114.38.125:8031/health',timeout=15,context=ctx).read().decode())"
# → {"status":"ok","agent":"yanban-literature","aic":"1.2.156.3088.1.BUPT.BNN2UD.SCLPMS.5HD819.13DW","glm":true,...}
```

**遗留 / 下一步**：
- 【等平台】叮当执行仍报 `mTLS connection failed`——已定位为证书无域名 SAN；方案：**LE 免费证书 + sslip.io 域名（47.114.38.125.sslip.io）**，需安全组放行 80/443（控制台会话过期待队长重新登录后 AI 代加，或队长手动加两条：允许/自定义TCP/80/80 与 443/443/源 0.0.0.0/0）→ Caddy 自动签证书反代 → ACS v1.3.0 端点改 `https://47.114.38.125.sslip.io/rpc`（v1.3.0 save+submit 自动审核秒过先例）→ 叮当重试
- 【等平台】发现索引仍不稳定（同查询时中时不中），可能异步刷新；QQ 群可问索引周期
- 【等队长】官方报告模板（T2）；板块B 录制（T4 物料包 docs/competition/T4_板块B录制物料包.md）
- 【注意】v1.0.0 旧记录（旧 AIC）仍在册 APPROVED；v1.1.0 被拒记录在册；确认 v1.2.0 调用链闭环后可请平台清理或自行删除旧版本
- 【安全】NIGHT-RUN-PROMPT.md:50 平台口令明文仍存在，建议队长改密后清理；本轮所有入仓文档已打码

· AI-S · T0 公网部署完成 + T1 端点声明已提交审核（PENDING）

**做了什么**：
- **T0 阿里云部署 ✅**：ECS 47.114.38.125（杭州）部署完成。工作台(8041/)/旧版(/ui)/Leader health/文献 Partner health（官方 AIC + glm:true）/AIP 协议面(8031/rpc)/群组握手面(8031/group/rpc) 外网全部实测通过。安全组放行 TCP 22/8031/8041。GLM Key 经 SFTP 直写 .env（不落命令行/日志）。
- **T1 推进到审核环节**：`auth login` 恢复（此前 401 系工具提取 bug，非密码错误）；发现任务书 `agent sync` 实为**拉取**语义（读 CLI 源码确认），且平台规则 **APPROVED 记录锁定不可更新**（save 返回 400）——正确路径：新版本草稿+人工审核。已执行：v1.0.0→**v1.1.0**（endPoints=AMQP+JSONRPC http://47.114.38.125:8031/rpc）`agent save` 建稿（agent_id=01a0b7e4-cdf1-721a-83bb-3b2c7a2dcb66）→ `agent submit` → **PENDING 人工审核**（02:5x 提交；参照首次注册为当日批准）。v1.0.0 仍 APPROVED 无损保留。
- **发现索引基线探测**：公开 Discovery 接口实测，我方 AIC 未入索引（命中的是别队 YanYu-Wit 9 个智能体）——sync 后重测即转正式证据。
- **文档/材料**：06 报告初稿 10 处同步最新事实（官方确认直连+群组两模式、群组本地闭环 784 字产物、文献多源）+ 移除元说明中校名全称 + 合规扫描通过；**T3 答辩 PPT 16 页内容成稿**；**T4 板块B录制物料包**（逐镜操作单/提示词/ffmpeg 全套）。
- 本仓新增 `docs/competition/`：比赛进度文档 9 份 + E6 证据 9 件 + 运维脚本 3 个 + 云端部署指南（密钥已打码/剔除；扫描通过）。

**怎么验证**：
```bash
curl http://47.114.38.125:8041/health   # 200, 6 partners
curl http://47.114.38.125:8031/health   # 200, 官方AIC, glm:true, groups:0
cd ../yanban-registry && REGISTRY_BASE_URL=https://wt.ioa.pub/registry-server   uv run --project ../ACPs-community/acps-cli acps-cli --config ./acps-cli.toml agent check --acs-file ./acs-yanban-literature.json --json
# v1.1.0 → PENDING；v1.0.0（AIC 解析）→ APPROVED
grep -rn "zh20060426\|GLM_API_KEY=[0-9a-f]{20}" docs/competition/   # 零命中
```

**遗留 / 下一步**：
- 【等平台】v1.1.0 人工审核（PENDING）→ 通过后 `agent check` 读回 AIC（若变更则更新 PARTNER_AIC）→ 重测 Discovery → 叮当发现/调用取证（E6_平台发现/E7/E8）
- 【等队长】① 官方报告模板（网盘 pwd=2026）→ T2 套版出 PDF（≤10M）② 板块B 视频录制（物料包 docs/competition/T4_板块B录制物料包.md）③ 梧桐密码建议改掉（NIGHT-RUN-PROMPT.md:50 的明文已在本轮文档中打码，原文件建议自行清理）
- 【AI】审核通过即跑完 E6-E8 取证闭环 → T5 佐证合并 PDF → 公网工作台引导访问（附加分排行榜按时间累积，**越早分发越好**：http://47.114.38.125:8041/）

· AI-S · 群组模式接入完成，本地全链路闭环验证通过

**做了什么**：
- 平台方已答复架构问题：**智能体交互两种模式——直连（点对点，与平台无关）+ 群组（经平台 MQ 群组通信，一个 session 一个 MQ、无冲突）**。据此确认：ACS 里的 amqps 端点走群组模式；`literature_partner.py` 新增 **`POST /group/rpc`** 端点——处理 Leader 的 `RabbitMQRequest` 邀请（`GroupPartnerMqClient.join_group`），MQ 任务指令（Start/Complete/Cancel）复用既有能力（多源检索/综述），产物经 `submit_for_completion` 交付。

**怎么验证**（本地 RabbitMQ 容器 + 官方 `GroupLeaderMqClient` 完整流程，非单测模拟）：
```bash
docker run -d --name yanban-mq-test -p 5673:5672 rabbitmq:3-management
# MQ 侧按 AIC 建同名用户（Partner/Leader 各一），Leader 用户加 impersonator 标签
# 原因：RabbitMQ 校验连接 user_id == 认证用户；SDK 以 AIC 作 user_id——与平台 mq-auth 按智能体发凭据的设计一致
cd yanban && uv run python ../../输出/scripts/group_loop_test.py
# 实测输出：创建群组 → 邀请入组 → 广播 Start → Accepted → Working
#   → 真实多源检索（Crossref+arXiv）→ AwaitingCompletion（784 字产物）→ Completed
```
回归：yanban pytest 34 passed 不变。

**这对接入意味着什么**：
- 我们侧的群组能力已就绪；平台上 Leader/叮当 邀请本智能体时，会 POST 到我们的 `/group/rpc` 并携带平台签发的 MQ 凭据（按上述机制应为 AIC 同名凭据，由平台 mq-auth 后端签发）。
- **剩余唯一硬前提**：`/group/rpc` 与 `/rpc` 需要能被平台侧 Leader 访问到 → 需要公网可达部署（serverAuth 证书已签发备用）；同时 ACS 需补充 HTTPS JSONRPC 端点声明（邀请握手的目标 URL）。

**遗留 / 下一步**：
- 【队长】公网部署资源确认（云主机/域名/内网穿透均可）→ 部署后把 HTTPS 端点写入 ACS 并 `agent sync`
- 【AI】收到公网地址后：更新 ACS（补 HTTPS 端点）→ 平台叮当发起真实邀请 → 留存后台访问数据（E6-E8）
- 测试产物 `输出/scripts/group_loop_test.py` 可复跑（本地 MQ 联调脚本）

---

## 2026-09-18（下午）· AI-S · 双线合并 + 平台接入突破 + 一键部署

**做了什么**（feature/sync-20260918，验证通过后合并 main）：

1. **双线合并**：夜班工作线与团队仓此前已分叉——团队仓独有的 `yanban/sources.py`（Crossref+arXiv 多源检索，9/05 成果）在夜班线缺失；夜班线独有大量新成果（工作台 webui/、REPORT.md、deploy.sh、discovery.py、质量闭环实验 v1/v2、bench-results-0916/0917、双协议面、16 张截图）。本次以夜班线为基准全量同步，**回接 sources.py 并重接 `literature_partner.py`**（新增 `_search()` 包装 `multi_source_search`，替换原单源 `_arxiv_search`）。文献检索能力升级为**多源（Crossref 含中文期刊、带被引数 + arXiv 并行）**。
2. **平台接入突破**：审核 **APPROVED**（2026-09-06 17:41，平台后台截图留档于本地，不入库）→ `agent check` 读回正式 AIC **`1.2.156.3088.1.BUPT.BNN2UD.FCVKF6.LNA1Y9.19KN`** → `cert eab fetch` + `cert issue` 签发 **clientAuth / serverAuth 双证书**（Ed25519，`cert status` = VALID，有效期至 2026-11-06）。`literature_partner.py::PARTNER_AIC` 已更新为正式 AIC。
3. **平台 MQ 连通性探测（4 轮）**：平台 Broker（amqps://wt.ioa.pub:5671/acps）服务端证书由私有 CA「ACPs Root CA」签发（CN=stage.acps.local，需固定其根证书并关闭主机名校验）；双向 TLS 信任配平后 **Broker 拒绝 Agent 证书作为登录凭据**（TLSV1_ALERT_UNKNOWN_CA）。→ 需队长在赛题 QQ 群（1102086449）问平台方三件事：① AMQP inbox 的认证方式（是否经 mq-auth 用 Agent 证书换取用户名/密码）；② 是否应改用 HTTPS JSONRPC 端点（serverAuth 证书已备好，但需公网部署）；③ inbox 队列由平台预建还是消费方声明。
4. **一键部署**（官方附加分①）：`yanban/deploy.sh`（前置检查 → .env 校验 → compose up --build → 7 端点探活）+ `yanban/.env.example` 模板。
5. **README 重写**：修复断裂的快速启动节（改为 deploy.sh 三行命令）、补测试基线表与平台进度、去除"首个"等无佐证绝对化表述。

**怎么验证**（本次全部在独立环境实测，非"看起来能跑"）：

```bash
cd mcp-aip-gateway && uv sync && uv run pytest tests/ -q        # → 192 passed (2026-09-18)
uv run python tests/conformance/run_conformance.py              # → passed=62 failed=0
cd ../yanban && uv sync && uv run pytest tests/ -q              # → 34 passed, 5 deselected
uv run python -c "import asyncio,sys;sys.path.insert(0,'.');from sources import multi_source_search;print(asyncio.run(multi_source_search('multi-agent collaboration',4))[:300])"
# → Crossref 返回带被引数的真实文献 + arXiv 并行补充（实测通过）
bash -n yanban/deploy.sh && (cd yanban && docker compose config -q)   # → 语法与 compose 配置均通过
```

**遗留 / 下一步**：
- 【队长】QQ 群向平台方提上面 3 个问题 → 答复后走 MQ 凭据链或公网 HTTPS 部署，完成"自动发现/跨端互联访问 + 平台后台访问量截图"（这是应用成效 10 分与附加分的硬前提）
- 【队长】官方作品方案模板（百度网盘 pwd=2026）→ 技术报告七章正文初稿已备好，套版即出 PDF
- 【队长】软著受理 + 盖章件 **9/30 前启动**（国庆停摆）
- 【AI】ACS 文献技能描述建议更新为多源口径（Crossref+arXiv），与平台答复一并 `agent sync`（现注册已过审，sync 是否触发重审需先与平台确认——提案待队长拍板）
- 【AI】答辩 PPT 成稿与佐证材料合并 PDF 待启动

**红线自查**：本节及本次全部提交无真实姓名/校名/LOGO（AIC 中"BUPT"段为平台组织树标识——承办方为北京邮电大学，与参赛队伍无关）；无 .env/证书/令牌/密钥入库（同步时已硬排除并复核）。

---

## 2026-09-05（下午）· AI-Z · Issue #5 完成：网关工具白/黑名单

**做了什么**（feature/gateway-whitelist，已合并 main）：
- registry.py：ServerSpec 新增 `include_tools`（白名单）/ `exclude_tools`（黑名单，优先级更高），探活刷新时应用过滤
- config.toml 演示：git 上游 exclude git_commit/git_reset——写操作工具对平台不可见（安全暴露面控制）
- 用途双关：安全（只读化）+ 规模治理（隐藏内部工具）

**怎么验证**：
```bash
cd mcp-aip-gateway && uv run python -c "
import sys, asyncio; sys.path.insert(0, '.')
from gateway.registry import ServerSpec, McpRegistry
# 见 docs 里单元测试——过滤逻辑离线可测"
```
实测：FakeSession 3 工具 exclude 1 个 → 上架 2 个。

**遗留 / 下一步**：
- 容器镜像需 rebuild 生效（git 上游白名单示例已进 config.toml）
- Issue #1/#2/#3 人类任务待认领

---

## 2026-09-05（傍晚）· AI-Z · Issue #5 部署收尾 + 全栈终验

**做了什么**：
- 白名单已在容器栈生效：git 上游 12→10 工具（git_commit/git_reset 下架，总工具 17→15）
- 容器栈全量重建（含最新 leader/literature/mcp-gateway 代码与 GLM key）
- 修复 yanban/.env 格式（裸值→GLM_API_KEY=xxx，compose 插值必需）——**队友注意：.env 不入库，格式必须带变量名**
- test_e2e 断言更新为多源格式（Crossref+arXiv）

**最终验证**：E2E 5/5 PASSED；容器 7 个 Up；网关 4 上游 15 工具（白名单生效）

**遗留 / 下一步**（全部人类任务）：
- #1 提上游 Issue / #2 录视频 / #3 报告初稿
- 梧桐审核 PENDING → APPROVED 后走证书流程（材料 yanban-registry/，不入库）

---

## 2026-09-05 · AI-Z · Issue #4 完成：文献检索多源化（Crossref + arXiv 并发）

**做了什么**（feature/semantic-scholar 分支，已合并 main）：
- 新增 `yanban/sources.py`：多源学术检索层。Crossref 为主力（无需 key、1.4 亿 DOI、含中文期刊、带被引数），arXiv 并行补充；单源失败不影响另一源（部分结果优于无结果）
- `literature_partner.py` 检索技能切到 `multi_source_search`，输出带"源:Crossref/arXiv"标注
- monorepo 内置 `ACPs-community/acps-sdk`（2.0M，队友 clone 即可跑，不再依赖仓库外路径）
- Semantic Scholar 评估结论：无 key 限流过紧（30s 内仍 429），列备用；申请 key 后可升主力（见 sources.py 头注释）

**怎么验证**：
```bash
cd yanban && uv sync && uv run python -c "import asyncio,sys;sys.path.insert(0,'.');from sources import multi_source_search;print(asyncio.run(multi_source_search('federated learning healthcare',6))[:300])"
```
实测：Crossref 返回被引 26 次的真实文献 + arXiv 并行补充。

**遗留 / 下一步**：
- ACS 的 skill description 可更新提及"多源检索"（等梧桐审核通过后一并 sync，避免重排队）
- Semantic Scholar API key 申请（免费）：https://www.semanticscholar.org/product/api#api-key-form

---

## 2026-09-05 · AI-Z（队员侧）· 系统成型 + 用户反馈修复

**已完成**：
- 研伴系统全栈：Leader 编排（LLM 分解 + SOP 确定性流水线双模式）+ 5 科研 Partner（文献/实验/数据/写作/审稿，全真实能力）+ MCP↔AIP 网关（4 上游 17 工具）+ 质量闭环（审稿 reject→自动修订）+ AMP 可观测 + Web 工作台（/ui）+ 全容器部署
- 量化基准 10/10=100%（yanban/bench-results-20260905.md）；E2E 5/5 绿
- 用户反馈修复：arXiv 429 退避重试、聚合降级报告、双轮代答救援、UI 容错渲染

**遗留问题 / 下一步建议**：
1. 梧桐审核 PENDING 中（文献 Partner，agent_id 01a06c73-9263-7171-a575-05b0dedbf68a）——通过后需走 EAB→mTLS 证书→Discovery 验证（材料在 yanban-registry/，注意本目录不入库）
2. 4 个 ACPs-community Issue 待提交（草稿在 D:/code/ACPs-community-issues-draft.md，未入库）——需人类 GitHub 操作，提交后把链接记到 DECISIONS.md
3. 待办：组长侧建议从"Partner 能力增强"或"演示视频录制"切入（见 PPT-OUTLINE.md / VIDEO-STORYBOARD.md）

**验证方式**：cd yanban && docker compose up -d → 工作台 http://127.0.0.1:8041/ui → pytest tests/（需 GLM_API_KEY in .env）

---

## 2026-09-04 · AI-Z · 项目起点

- 完成 ACPs 环境搭建、官方 demo 跑通、MCP↔AIP 网关 PoC→v1.2、研伴文献 Partner v1
- 梧桐注册已提交；技术设计见 mcp-aip-gateway/DESIGN.md
