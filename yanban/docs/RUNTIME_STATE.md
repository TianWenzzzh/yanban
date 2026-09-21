# RUNTIME STATE（机器可读优先，勿改结构）

run_started: 2026-09-20T22:59+08:00   deadline: 2026-09-21T22:59+08:00（24h 连续执行）
clock: 轮 1-36 完成（续跑到 2026-09-21 13:07）；G1 67 → **173 passed**；剩余缺口见本文件底部与 ITERATION_LOG 各轮"已知限制"
接手者第一件事：读 docs/ITERATION_LOG.md 的轮 18-36（含被数据推翻的假设与五次测量口径返工），再看 docs/YANBAN2_V2_UPGRADE_REPORT.md

## 门
G1 pytest=173 passed ✅（46s，退出码判定；跑法 `PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest -q`——LLM_MOCK 现由根 conftest.py 定值，命令行不再需要，缺了它曾经是 16 failed，见轮 32 §3）
G2 typecheck=0 ✅   G3 build=0 ✅（13.68s）
G4/G4′ 对话质量=PASS 本地 sim 0.319 / 线上 sim 0.398（探针修正后） — UNIQUE 5/5、模板腔 0/5、承接 4/4
G5/G5′ 流式=PASS ✅ 真实 TTFB 0.55–1.08s（旧数字 3.5–7.8s 来自读完整流的错误探针，已修）
G6 检索=PASS — 根因修复后中文主题 2.0/2；云端逐源=crossref OK/openalex OK/arxiv 406/S2 429，可用源 2/4
G7 知识库 UI=PASS ✅（线上 DOM 断言 + 双链/backlinks）   G8 首屏=实拍确认 ✅   G9 渲染=线上 mdNodes=40 ✅
G10 云端=已同步 20+ 次，每次项目数对账一致（83 → 83）✅
G11 冻结面基线=docs/evidence/frozen_baseline.txt（sslip https 与 8031 本机不可达 err=35，按同口径比对）
G12 凭据卫生=每次提交前查 git status；口令只走 DEPLOY_PW 或就地读取，从不打印
G13 北极星盲测=**未通过，且已换成更严的口径**：
  - 旧口径（模型评委整体偏好，n=9）56%，已判定不可靠；
  - 新口径（轮 31 起配对盲评：2.0 vs 同模型裸问，随机换位 + 长度盲条目清单判优，n=18）：
    三次同口径测量 17% → 33% → 22%，Wilson CI 互相重叠 → **n=18 的噪声 ±15pp，不足以归因任何一轮**；
    结论仍是不如裸问（证据 g37/g38/g42_blind_*），要判下一步得 n≥60。
    本轮唯一站得住的质量收益：**离题论文推荐 2/18 → 0/18**（轮 35 主题抽取根因修复）
UI 回归门=一条命令 9 项（输出/scripts/probe_ui_smoke.mjs），线上全绿 ✅
防幻觉硬闸门=四道：假标题整句剔除、一次一问重采样、越界角标删除、实质内容缺失重采样（+ 首轮假记忆改写）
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
