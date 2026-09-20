# RUNTIME STATE（机器可读优先，勿改结构）

run_started: 2026-09-20T22:59+08:00   deadline: 2026-09-21T22:59+08:00（24h 连续执行）
clock: H+2.0   phase: DONE（Phase 7 跑了 5 轮迭代；G1 67→81；剩余缺口见报告 §4/§7/§8）（本轮自主运行到 23:46 交付；剩余项见 docs/YANBAN2_V2_UPGRADE_REPORT.md §4/§6）
接手者第一件事：读 docs/YANBAN2_V2_UPGRADE_REPORT.md 的「门状态表」+「已知限制」，再看本文件

## 门
G1 pytest=67 passed @H0.28 (33.42s) ✅
G2 typecheck=0 ✅（改动前基线，前端未动，动完必复跑）
G3 build=0 ✅（同上）
G4/G4′ 对话质量=PASS 本地 sim 0.319 / 线上 sim 0.398（探针修正后） — UNIQUE 5/5、MAX_PAIRWISE_SIM 0.319→0.443、模板腔 0/5、降级 0/5、承接 4/4、问号 [2,1,1,2,1]（2 轮超 1 个问号，已加硬约束待复测）
G5/G5′ 流式=PASS ✅ 真实 TTFB 0.55–1.08s（旧数字 3.5–7.8s 来自读完整流的错误探针，已修）
G6 检索=PASS @H1.5 — 根因修复后中文主题 2.0/2（修复前 0.67/2）；云端逐源=crossref OK/openalex OK/arxiv 406/S2 429，可用源 2/4
G7 知识库 UI=已实现+本地实拍/线上DOM断言（交互态未逐项取证）🟡   G8 首屏=实拍确认 ✅   G9 渲染=线上 mdNodes=40 ✅
G10 云端=未同步（按相位里程碑做）
G11 冻结面基线=docs/evidence/frozen_baseline.txt（注意：sslip https 与 8031 本机不可达 err=35，基线即"不可达"，复验按同口径比对）
G12 凭据卫生=进行中（提交前必查 git status 清单）
G13 北极星盲测=未通过（模型评委 5/9=56%，报告 §8 已写清该口径不可靠；真人盲测待做）
防幻觉硬闸门=@H0.30 新增 mentor.unverified_titles/strip_unverified（提示词挡不住，已实测到一次编造《标题》）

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
