# RUNTIME STATE（机器可读优先，勿改结构）

run_started: 2026-09-20T22:59+08:00   deadline: 2026-09-21T22:59+08:00（24h 连续执行）
clock: 轮 1-107 收口，轮 108 进行中（2026-09-23 04:16，仪表 v6 已过锚点对 3/3，`g83` 净贡献 n=60 正在跑，20:03Z 起）；G1 67 → **246 passed / 65s 离线**；剩余缺口见本文件底部与 ITERATION_LOG 各轮"已知限制"
接手者第一件事：读 docs/ITERATION_LOG.md 的轮 108（**判断题仪表为什么还没过线**：锚点对 v2 1/3→v3 1/3→v4 0/3→v5 2/3），
再看轮 106-107（反证注入的落地率账：更强措辞与失败重试都被证伪），最后看 docs/YANBAN2_V2_UPGRADE_REPORT.md

## 门
G1 pytest=246 passed / 5 deselected ✅（65s，2026-09-23 03:44 复跑，退出码判定；跑法 `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest -q`——LLM_MOCK 现由根 conftest.py 定值，命令行不再需要，缺了它曾经是 16 failed，见轮 32 §3）
G2 typecheck=0 ✅   G3 build=0 ✅（28.02s，2026-09-23 03:53 复跑）
G4/G4′ 对话质量=PASS 本地 sim 0.319 / 线上 sim 0.398（探针修正后） — UNIQUE 5/5、模板腔 0/5、承接 4/4
G5/G5′ 流式=**已复测（轮 84 → 轮 93）**：0.55–1.08s 是 150—350 字预算下测的；轮 44 把预算抬到 450—700 后
  实测 TTFB 4.21/4.60/11.17s、整段 27.4—34.4s（探针 `probe_stream_latency.py`），但该测量期间同一容器正跑 n=36 盲评，
  存在争用 → 数值只算下界。已做的处置：`REPLY_TIMEOUT=90s`（旧的 30/45s 已被整段耗时贴脸）。
  轮 84 用专门的时延探针单独量（`probe_stream_latency.py`；报告类探针的 wall-clock 不能当延迟读数，里面混着检索熔断重试）：
  正文首字中位 **40.9s**、整段 74.7s（规划整段挡在首字前）→
  轮 90-93 把计划改成流式读（`plan_prefix`，`actions` 一闭合就写正文），**产品路径实测正文首字 19.1s→11.9s、
  最差 28.3s→14.9s、整段 42.8s→37.0s**。这扇门现在判 PASS-with-caveat：11.9s 仍远高于一流产品，
  下一步是"检索(2—13s) 与规划(19.1s) 并发"，不是继续压字数。
  🔴 轮 108 查到延迟的一个**结构性**原因（不是"写太多字"这么简单）：`mentor.py:126` 自陈预算 450—700 字
  （内联论文 850），而 `g83` 实测正文 1151/930/751 字、基线臂 530—638 字在规格内；
  `dialogue_manager.py:386-392` 确认 reply 只含正文（规划不进 reply），
  全仓只有 `too_short`（<300 字）一道长度闸门、**没有上限闸门**。→ 待办 #8：加 `too_long` 压缩重写闸门，
  必须先过 `probe_gate_yield_v2.py` 的"别让它把事情改差"体检，再看 G5 首字与 P2 分层读数。
G6 检索=PASS — 根因修复后中文主题 2.0/2；云端逐源=crossref OK/openalex OK/arxiv 406/S2 429，可用源 2/4
G7 知识库 UI=PASS ✅（线上 DOM 断言 + 双链/backlinks）   G8 首屏=实拍确认 ✅   G9 渲染=线上 mdNodes=40 ✅
G10 云端=已同步 20+ 次，每次项目数对账一致（83 → 83）✅
G11 冻结面基线=docs/evidence/frozen_baseline.txt（sslip https 与 8031 本机不可达 err=35，按同口径比对）
G12 凭据卫生=每次提交前查 git status；口令只走 DEPLOY_PW 或就地读取，从不打印
G13 北极星盲测=**未通过，且已换成更严的口径**：
  - 旧口径（模型评委整体偏好，n=9）56%，已判定不可靠；
  - 新口径（轮 31 起配对盲评：2.0 vs 同模型裸问，随机换位 + 长度盲条目清单判优，n=18）：
    n=18 三次 17% → 33% → 22% 互相重叠 → 噪声 ±15pp，不足以归因；已把样本抬到 **n=36：39%，
    Wilson [25%,55%]、按人设 bootstrap [22%,58%]**（证据 g46_blind_lengthblind_r38_n36.txt）。
    同口径 n=36 序列：轮 38 **39%** [25,55] → 轮 39 33% → 轮 40 19%（已回退）→ 轮 42 25% →
    轮 44 两次重复：**n=23 得 39%、n=34 得 26%，同 build 合并 18/57 = 32% [21,44]**。
    同一份代码两次跑出 39% 与 26% —— 这就是 ±15pp 噪声的直接演示，
    **单轮胜率只用于"是否过半"的粗判，轮与轮之间的名次一律不做归因**。
    **最好一档仍是 39%，区间下界低于 50% → 还没超过同模型裸问，连"打平"都没被排除。**
    轮 43/44 之后机制指标终于同步上来了：数字处数 4.3 → **6.5**、字数 387 → **447**、
    具名术语 4.8 → 13（两轮口径里 2.0=7.1 vs 裸问 7.3，已追平）。
    按人设：推荐系统 5/6（库里有经典文献可引时我们赢）、医学图像分割 1/6、找空白点 1/6
    （评测不给 2.0 建库，检索/记忆资产用不上——这是口径局限，写清楚不粉饰）。
    本轮唯一站得住的质量收益：**离题论文推荐 2/18 → 0/18**（轮 35 主题抽取根因修复）
UI 回归门=一条命令 9 项（输出/scripts/probe_ui_smoke.mjs），线上全绿 ✅
防幻觉硬闸门=五道（每道都要过「闸门自身是否反而变差」的体检，见 probe_gate_yield.py）：假标题整句剔除、一次一问重采样、越界角标删除、实质内容缺失重采样、建议缺数量/时限重采样（+ 首轮假记忆改写）；重采样上限两轮，第二轮按「还缺什么」重算纠正语
检索侧闸门=离题滤除（主题词命中＋标题锚，中文按小句窗口切词）；实测到阈值放宽一次就漏进 UAV/生态学综述

## 12 条问题清单状态
P0-1 回复固定模板 [DONE-PENDING-COMMIT] llm.chat 接入对话路径，证据 docs/evidence/g4_local_real_nonstream.txt
P0-2 无上下文记忆感 [DONE] history(近6轮)+retriever.summarize_context 注入
P0-3 反问像查户口 [DOING] 阈值 0.62→0.52 + 提示词"最多一个问号"，待复测
P1-4 无流式 [DONE-PENDING-COMMIT] POST /companion/chat/stream + 前端待接
P1-5 中文检索相关性差 [BLOCKED→DOING] 根因已定位（406/429）
P1-6 论文卡信息单薄 [TODO]  P1-7 PDF iframe [TODO]  P1-8 知识库无 UI [TODO]  P1-9 导图不可交互 [TODO]  P1-10 无 onboarding [TODO]
P2-11 暗色/移动/骨架屏 [TODO]  P2-12 消息无 markdown 渲染 [TODO]
新发现（审计）：qa.py 未 await [DONE]、检索异常写空气泡 [DONE 改带说明的 [系统] 消息]、状态机 SCREEN/READ/REFINE 不可达 [OPEN]、OA 写死 false [TODO]、反馈不参与排序 [TODO]、extractor docstring 谎报 LLM 通道 [OPEN]

## 决策日志
H0.05 | 本地免 Docker 直跑 Leader 做开发环 | 迭代 1 分钟级 vs 重建镜像十分钟级 | 放弃：compose up --build
H0.20 | 回复温度 0.7、上限 600 token | 基线 sim=1.000 需要多样性；长度约束控 TTFB | 放弃：temperature 1.0（更易跑题）
H0.30 | 论文标题做程序化硬校验而不是只靠提示词 | 竞赛诚信红线不可依赖模型自觉 | 放弃：只在报告里提示用户
H0.31 | ready_for_search 0.62→0.52 | 五轮真实输入实测 conf 0.538，用户出不来内容 | 放弃：改置信度算法（影响面大）

## 阻塞
- OpenAlex/S2 429：本机 IP 限流。绕行=以 Crossref 为主 + 429 退避重试；不影响其他门。
- 云端 sslip https 本机不可达（err=35）：冻结面，不动它，只按基线复验。

## GLM 真实调用计数
n=20/2000   最近一次=15:14Z（本地 8731，5 轮流式）

## 环境注意
- data/yanban.db 被 git 跟踪，跑对话会弄脏 → 只 add 明确文件；收尾再还原（已备份 docs/evidence/yanban.db.bak_20260920_2300）
- Grep 工具在中文路径静默返回空 → 用 Bash grep/Python 搜
- 落盘时进度：轮 50 复测已产出 9 条判定行（最后写入 2026-09-22 00:11:43，进程在云端继续）
- 证据文件落在 `C:/Users/Public/g58_blind_round50.txt`（中文路径的 bash 重定向会失败，所以先写 ASCII 路径，跑完再搬进 `docs/evidence/g58_blind_round50_*.txt`）。

## 交接：轮 51 已提交未部署（2026-09-22 04:11 落盘）

- 状态：yanban `6b47947`（G1 **185 passed** / RC=0）、team-repo 已推送；**云端仍是轮 50 build**。
- 为什么不立刻部署：轮 50 的 n=18×2 复测正在同一容器里跑，`sync_cloud.py` 会 docker cp 覆盖
  运行中的代码，那样得到的两份读数是混合 build，按本轮定下的规矩（任何胜率结论必须来自
  ≥2 次同 build 重复）这两份都作废。
- 下一次接手的顺序（照做即可，不用重新判断）：
  1. 等 `g58_blind_round50.txt` 里出现两行 `配对盲评 n=`，把文件搬进 `docs/evidence/`，
     用 `输出/scripts/pair_length_corr.py` 与 `analyze_blind_pairs.py` 读数；
  2. 轮 50 结论按"空操作"记录，不写提升；
  3. `uv run --no-project --with paramiko python 输出/scripts/sync_cloud.py` 部署轮 51，
     再跑 `run_blind_eval.py 3 2` ×2（n=18×2），并跑 `probe_gate_yield.py` 记 `too_short` 触发率；
  4. 判据：`too_short` 触发率应落在 10%–25%（n=71 实测 <300 字占 18%）；超出这个区间说明
     闸门在误伤或没接上，先查触发率再看胜率。
- 仍欠的取证（不要当作已完成）：G5 空闲实例 TTFB 复测；两轮 UI 验证
  （澄清轮不出论文卡 / 交付轮 `[n]` 角标能跳卡）；G13 真人盲测需要用户提供受试者。

## 轮 52 现场（2026-09-22 01:45 落盘）

- yanban HEAD：`48d0603`（先规划再写）+ 文档纠正；G1 **189 passed** / RC=0；team-repo 已推送 `33b725a`。
- 轮 51 已回退（`43385e0`）。**云端仍是轮 50 build**（轮 50 的对比表块在评测路径上是空操作，等效于轮 49）。
- 正在跑：`blind_eval` 三臂基线（2.0 / 裸问 / **等长强基线**），n=18×2，证据文件
  `C:/Users/Public/g59_blind_lcarm_baseline.txt`。**跑完之前不许 sync_cloud**（会覆盖容器代码，读数作废）。
- 跑完后的顺序：① 搬证据进 `docs/evidence/g59_*`，同时读两个数：对裸问（旧参照）与对等长强基线（净贡献）；
  ② 部署轮 52（`uv run --no-project --with paramiko python 输出/scripts/sync_cloud.py`）；
  ③ 同仪器同 n 复测轮 52，两个数一起报，≥2 次同 build 重复才允许写"提升/退步"；
  ④ 顺带复测 G5 首字延迟——轮 52 每次回复多一次规划调用，这是已知代价，必须量化而不是忽略。
- 调研队列（下一轮候选，都带一手出处，见轮 52 日志）：多查询变体+去重回炉（检索层）、
  内容型评审回炉替换"问号计数"式重采样（LiRA/TICK）、二值检查单自检、跨家族评委（需要第二个模型 API，交用户决定）。

## 仪器体检（轮 53，2026-09-22 02:05）

- 新增三件工具（都在 `输出/scripts/`）：
  `build_anchor_pairs.py`（从既有转储造锚点：好回复 × {空话, 半截, 编造, 跑题} ＋ 24 对真实对局）、
  `probe_judge_anchors.py`（在容器里跑，复用 blind_eval 的同一条 items_of+judge 链路，
  输出锚点判对率与**换位一致率**，硬锚点 <90% 就 `exit 1`）、
  `probe_reason_diversity.py`（评委 reason 的多样性与"同一词根在胜局/负局出现率差"，已用它撤回了
  "评委败因词频"这条论据，见轮 53 日志）。
- **已在本地用替身评委自检通过**（`selfcheck_probe_judge_anchors.py`）：链路跑通，
  并且换位检查如实抓到"同分时恒判 X 赢"的确定性位置偏置（一致率 67%）。
  自检本身还抓出两个真 bug（路径替换没命中、SyntaxError 因不带 "Traceback" 头而被误判为通过），
  都已修——先在本地跑通再上云这个习惯，省掉了一次一小时的云端测量窗口。
- 待容器空闲后执行：`uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py
  输出/scripts/probe_judge_anchors.py 输出/scripts/anchor_pairs.json 输出/scripts/blind_eval.py`
  判对率不过线 → 本仓库所有胜率读数（含 30%/39%/17%）一律标为"仪器未验"，不得用于归因。

## 新仪器：判断题打分制（轮 57，2026-09-22 02:32 备好，待容器空闲）

`输出/scripts/probe_scored_rubric.py`：为每个学生处境出 8—10 道**只依据原话**的复核判断题，
再用同一份题分别给「2.0 的回复」与「等长强基线的回复」打分，报每份回复一个通过率的配对差值 95% CI。
- 为什么换这个口径：配对盲评 n=18 噪声 ±15pp，看不见 10pp 级改动；判断题是**每样本一个数**，
  同样本量下 CI 窄得多，而且能跨 build 直接比大小（判断题按处境缓存到 `/tmp/rubric_cache.json`，
  跨 build 用同一份题，避免题目抖动混进差值）。
- 出处：HealthBench（2025，arxiv.org/abs/2505.08775）——5,000 段对话 × 48,562 条医生写的会话专属 rubric。
- 已做本地自检：编译通过、`LLM_MOCK=1` 下如实退出（rc=3）而不是假装出数。
- 跑法：`uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py
  输出/scripts/probe_scored_rubric.py 输出/scripts/blind_eval.py 3`（第二个参数是重复轮数）。

## 测量工具补齐（轮 58c）

- `probe_gate_yield_v2.py`：按 `violations()` 的**完整七道闸门**统计"闸门前违规率 → 闸门后违规率"，
  并单独报每次回复平均花几次模型调用、规划阶段产出计划的比例、长度中位；
  任何一道闸门让违规**变多**就 `exit 1`（旧版只看两道，且不传 plan/user_text，
  新加的 plan_dropped/no_echo 永远不触发，读数会假绿）。本地 `LLM_MOCK` 自检如实退出 rc=3。
- 六维梯度表已进 `ITERATION_LOG.md` 轮 58b：**constraint 的均值梯度是 0，但最糟那一小撮（24 条）
  胜率 12.5% vs 对照 29.7%** → 高检出率的维度必须切少数组看，这条方法学记下来了。
- 同时纠正上一提交里的算术错误（12.5% 写成 9%；9% 是"3/33"，33 是"给过量且胜出的总数"，
  我把分母用错了）。已推送的提交信息不能改，按既定做法：**新开一次提交公开说明前一条为何不成立**。

## UI 取证：本轮未通过，原因已定位（不是产品缺陷证据）

`输出/scripts/verify_ui_flow.mjs`（CDP 驱动 headless Edge 打公网演示 :8041/?page=companion）：
输入框与发送都成功（67 字回填 OK），但等待 3 分钟内**没等到助手气泡**——
页面只有我自己那条消息。同时间窗内云端正在跑三臂盲评，该实例的请求是**排队而非并发**
（本项目早先的并发探针已证明"不串台但会排队"），所以这是测量占线，不是渲染缺陷。
两个必须修的点也已记下：①助手气泡选择器不能只认 `whitespace-pre-wrap`（实测选不中）；
②"浮层"用的 `[class*=fixed][class*=z-]` 太松，会永远为真 → 换成论文卡的真实容器类名。
→ 空闲时重跑：`node 输出/scripts/verify_ui_flow.mjs 9345 http://47.114.38.125:8041`（rc=0/1 才有意义）。

## 🔴 读数有效性声明（2026-09-22 03:43，最高优先）

**配对盲评的全部历史胜率读数作废**（34% / 39% / 56% / 60% / 30% 一律不得再被引用为质量证据），
原因：锚点体检显示"编造引用"类对立面判对率仅 30%，真实对局换位一致率 46%，硬锚点合计 70% < 90%。
正在跑的三臂复测已主动停掉（省配额）。
新主指标 = 判断题打分制（`probe_scored_rubric.py`，每份回复一个通过率、无顺序噪声）；
盲评只有在 `probe_judge_anchors_v2.py` 的**全文式**口径达标后才恢复使用。
