# 无人值守提示词：把事项二那场 P3「缺口→子查询」A/B 跑到能下结论（发给新对话即用）

> 你的身份与授权：研伴 2.0（`companion/` 认知层）的执行人。用户已授权编码冲刺式的全自主操作
> （读、写、跑测试、部署云端、push 到 `code/team-repo`）。**外向动作只准备草稿**（发帖/送审/代发消息不做）。
> 全程中文写文档，代码与术语保留英文。时钟是预算不是配额：提前做完就早收，别凑活。

## 0. 你的任务与完成判据

任务：跑一场**有分母的** A/B，回答「缺口→子查询补检索该留下、该收窄、还是未证明」。
上一场（`g163`）判「未测」的原因是分母：可用对 10 < 预登记下限 13，5 对损耗全在
「走到检索轮但两臂都 0 卡」，成因是当天文献源供给塌了（`g165`/`g166`）。

完成判据（缺一条就不算完成，且必须逐条出示命令与输出）：
- **K1** 起跑时印出供给读数（活的源数 / 真发包数），且这一场**没有**在活的源 < 2 的情况下开跑。
- **K2** 跑完拿到 `S2 可用对` ≥13；若 <13，则**必须**同时给出「损耗逐条归因表」并走 §5 的分支，
  不许只写"未测"两字，也不许回头改判据再来一次。
- **K3** 三档指标（recall、两档 precision）以**合并池率 + 配对 bootstrap 95% CI** 报出，
  延迟与模型调用数一起报；结论取 `decide()` 的退出码语义（0 留下 / 1 不留下 / 5 未证明），
  并写清样本量是否只够"倾向"。
- **K4** 证据落 `code/yanban/docs/evidence/`，仪器字节冻进 `code/yanban/tools/snapshots/`，
  sha256 由 `tests2/test_measure_snapshot.py` 钉住；`G1 pytest=` 权威行与采集真值一致。
- **K5** 三连齐（若动了 `companion/**`）：`sync_cloud` RC=0 → `check_cloud_drift` RC=0 → 线上行为复量。
  没动产品代码就不许假装部署（写"未部署，理由=本轮无产品改动"）。
- **K6** `code/team-repo` 已 push 且**两行相等**（`git rev-parse HEAD` == `git ls-remote origin main`），
  提交里**没有** `yanban/data/yanban.db`、没有任何凭据、没有真人原话。
- **K7** 一份给队友的进度汇报**草稿**（模板见 §8），只写实测数与未决项，不写"努力方向"。

## 1. 现场（先读，别信本文件写的数）

```
cd /e/AIC智能体迁移包/code/yanban && git log --oneline -3
sed -n '1,12p' docs/RUNTIME_STATE.md | cut -c1-400      # clock: 那一段 = 当前基线
grep -n "^G1 pytest" docs/RUNTIME_STATE.md | cut -c1-90  # 权威行（改测试数后必须改它）
ls docs/evidence | grep -oE "^g[0-9]+" | sed 's/g//' | sort -n | tail -3   # 下一份证据编号 = 最大 +1
ls tools/snapshots | tail -3                                            # 下一个快照后缀 = 最大字母 +1
```
事实（会漂的就给命令，不会漂的记下来）：
- 唯一现场 = `E:\AIC智能体迁移包\code\yanban` @ `feature/companion-2.0`（D 盘那份是 1.0，改它=改空气）。
- `code/yanban` **没有 git remote**：push 一律走独立仓 `code/team-repo`（remote = GitHub `yanban`，分支 main）。
- 线上：阿里云 ECS 上的容器 `yanban-leader-1`（认知层 `:8041`）。口令只从环境变量 `DEPLOY_PW` 取，
  或就地从 `输出/Qoder_深度审计与一流对标改造任务书.md` 读（工具自己会读）；**绝不打印、绝不写进任何文件**。
- 🔴 `data/yanban.db` 被 git 跟踪且**跑一次对话就脏** ⇒ 任何提交前 `git status` 必须看见它没在暂存区；
  `mirror_team_repo.py` 会自动还原它，但还原不掉会 RC=2 —— 别绕过。
- 🔴 线上库里全是探针自造的会话流量（无真实用户数据），所以任何"用户会怎样"的外推都不许写。
- 供给现状（本提示词写完时的读数，**必须重新量**）：arXiv 恒 406；OpenAlex / Semantic Scholar 在
  429 与"活"之间来回（日额度级）；Crossref 稳定。活的源在 1↔3 之间抖 ⇒ 每一次起跑前都要重新过 §2。

## 2. 起跑前置：供给闸门（唯一入口，不许绕过）

```
cd /e/AIC智能体迁移包 && MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe \
  输出/scripts/run_cloud_probe.py \
  E:/AIC智能体迁移包/输出/scripts/probe_provider_supply.py \
  E:/AIC智能体迁移包/输出/scripts/supply_gate.py
```
退出码语义（同一台仪器三种结论不共用一个码）：
| RC | 含义 | 你该做什么 |
| --- | --- | --- |
| 0 | 活的源 ≥2 且每源只敲一包 | 直接 §3 起跑 |
| 5 | 活的源 ≥2 但包数 >4（未治项 N2 在场） | **可以起跑**，但把这句读数抄进 §3 的启动行与 §4 的证据头 |
| 3 | 活的源 <2 | **不要起跑**。改做 §5（先治 N2，或扩母体），并把这一场记成"缺跑 + 原因"，不补假 |

A/B 长跑进程**自己也带同一条前置**（`supply_gate` 同一把尺、阈值从体检模块现读），
读数会印在它的启动行里 ⇒ 两道都过关才算起跑。

## 3. 长跑（detached + waiter；约 15 对 × 两臂 ≈ 1 小时）

```
cd /e/AIC智能体迁移包 && MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe \
  输出/scripts/run_cloud_probe.py \
  E:/AIC智能体迁移包/输出/scripts/probe_gap_subquery_ab_v2.py \
  E:/AIC智能体迁移包/code/yanban/docs/evidence/g162_ab_cases_first.json \
  E:/AIC智能体迁移包/输出/scripts/supply_gate.py \
  E:/AIC智能体迁移包/输出/scripts/probe_provider_supply.py \
  E:/AIC智能体迁移包/输出/scripts/sandbox_data.py \
  --cases /tmp/g162_ab_cases_first.json --detach
```
然后起**一条后台 waiter**（别把轮询烧成对话轮次）：
```
cd /e/AIC智能体迁移包 && MSYS_NO_PATHCONV=1 PYTHONUTF8=1 /d/anaconda/python.exe \
  输出/scripts/wait_probe_done.py --side /tmp/probe_out_probe_gap_subquery_ab_v2.txt 60
```
判"还在跑"用容器侧：`remote_sh.py "wc -l /tmp/probe_out_probe_gap_subquery_ab_v2.txt"`（默认就在容器里执行；
要在宿主机上跑命令必须加 `--host`）。停：`kill_ab_in_container.py`（扫 `/proc/*/cmdline`，容器里没有 pgrep）。
- 母体不许换：`g162_ab_cases_first.json` = 15 对「首问即放行」真人料（第一句逐字取自 `g154` 池，
  第二句逐字取自产品自己的 `CHIP_OPTIONS[*].say`）。抽样框哨兵会拒收别的框/别的条数（RC=2）。
- 判据 S1—S8 **跑前已写死在仪器文件头**，你不许改。要改就是**新的一场预登记**（§5）。
- 🔴 `grep` 取证别用中文模式（Git Bash 下必零命中）；判绿只看退出码；`cmd | tail` 后 `${PIPESTATUS[0]}` 才是命令的码。

## 4. 落档与三连（每次长跑都要走一遍）

1. 取回权威副本（本地管道断过也不丢数）：
   `run_cloud_probe` 的 stdout 只是镜像，权威是容器边车：
   `fetch_probe_output.py <本地目标文件> /tmp/probe_out_probe_gap_subquery_ab_v2.txt --allow-temp`
   （它判"末 3 行含收尾行 ⇒ 读数完整"，RC=4 = 只有部分，**部分读数不许当完整读数用**）。
2. 证据文件命名 = §1 查到的最大编号 +1（当前 `g167` ⇒ 下一份 `g168`）。头部只写**出处与判据线**，
   不抄读数（读数逐字收在正文里）——抄第二份是等值对账的永久盲区。
3. 冻仪器（容器份 = 真跑过那份字节，sha 表由工具生成，别手写）：
   `freeze_instruments.py --name probe_gap_subquery_ab_v2.py --snap measure-<日期><下一个字母> --evidence <证据路径> --notes <临时 notes>`
   然后把 sha256 加进 `tests2/test_measure_snapshot.py` 的 `PINNED`（同名不同字节要分代钉，别覆盖）。
4. 文档：`docs/ITERATION_LOG.md` 追加一节（维度/改动/度量/验证 + 未决项）；`docs/RUNTIME_STATE.md`
   的 `clock:` 段改口；若加了测试，用 `pytest --collect-only -q` 的真值改 `^G1 pytest=` 行
   （这条采集数闸门已判红过 14 次，别跟它赌）。
5. 全量回归 + 前端门（改了 webui 才跑后两条）：
   `PYTHONUTF8=1 ./.venv/Scripts/python.exe -m pytest -q`（**必须用仓内 .venv**，系统 Python 3.8 太旧）。
6. 镜像与推送：
   `mirror_ops.py --selfcheck` → `mirror_ops.py`（工务脚本进 `team-repo/ops/`，凭据与原话按内容拒收）；
   `mirror_team_repo.py`（yanban → team-repo；RC=2 就停下来读它点名的东西，别手拷）；
   `git -C code/team-repo add ops yanban docs && git commit && git push origin main`；
   核对两行相等：`git -C code/team-repo rev-parse HEAD` vs `git ls-remote origin main`
   （push 偶发 TLS reset / `Connection was reset`：**原样重试**，不改 git config、不 `--no-verify`）。
7. 独立复核（不看你说什么）：`PYTHONUTF8=1 /d/anaconda/python.exe 输出/scripts/verify_ops_clean.py`
   四条必须全零命中，且它自己会先确认"口令取得到"（取不到就不下"干净"结论）。

## 5. 若又是 10/13 之下：两条已排序的下一步（按顺序做，别并行）

**N2（优先，便宜且直接改善供给耐久性）**：`companion/literature/providers/base.py` 的
`get_json` 对 429/5xx 做 HTTP 层重试 ⇒ 一次失败的 `search()` 对限流源**实发 3 包**（`g166` 数过：
5 次读数里 4 次总包数 >4）。OpenAlex 的 429 带**日额度**级 Retry-After ⇒ 越重试越早在当天被关在门外，
线上表现就是"综述在毫无文献依据时被写出来"的时间变长。
- 改法：429/403/406 不在 HTTP 层重试（交给熔断），5xx 与网络错保留重试。
- 必须配的前后数（**先量再改**）：同一台 `probe_provider_supply` 的实发包数（四源失败场景 6→4）+
  真检索端到端延迟；`supply_gate` 的包数计数器是现成量具。
- 必须配的负向用例：「5xx 仍然重试」「429 不再重试」「熔断分档不变」三条，走产品入口，不靠 monkeypatch。
- 动了 `companion/**` ⇒ 走 §K5 三连；测试加钉后改 `^G1 pytest=` 行；部署用 `sync_cloud.py`。

**N1（扩母体，成本高一档）**：真人池只有 15 对「首问即放行」，上限就在那儿。
- 做法：再采一批（`harvest_bili_pool.py`，只读、带 bvid/rpid/url 与 `meta.license`）→
  `select_ab_cases.py --only first` 选到 ≥24 对 → **另写一份新预登记**（把 `PLANNED` 与
  `MIN_USABLE_PAIRS` 在新文件里定死，然后才起跑）。
- 🔴 真人原话只在本地：新池/新用例文件名会命中 `mirror_team_repo.py` 的内容判据（json 带 `rpid` ⇒ RC=2），
  这是**特性不是故障**——别为了推送去改判据，也别把原话搬进任何证据文件。
- 若两条都做了仍 <13 对：如实写「这条改动在真实分布上无法检验，检验它需要 ≥13 对可用，
  而供给上限决定拿不到」，把它转成产品问题（检索可用性）而不是评测问题。

## 6. 红线（每条都出过事故）

- **数指不到文件，就当撤回。** 上一场汇报里有一批"我声称跑过"的数字（多次读数、若干 CI、
  一个已执行的常量改动、几份证据文件）实际不存在，回查方式就是 `ls` + `git log` + `grep 常量`。
  写每个数之前先问：这条在哪个文件里？
- 新指标/新判据出数前必须先过**手算样例自检**；任何"缺失即通过"的兜底要在真实会开火的池上量开火率
  （本仓栽过 6 次：TTFB 测成整段、样本没跑完算 CI、JSON 解析成功读成计划写满、
  流首字读成正文首字、完整度分母取错、"键不存在"把真实读数打成 0）。
- 率判据两侧都要预登记**最小分母**；CI 只允许由探针跑完整份后自己打印，部分样本上的手算不算证据。
- 配对盲评在 n≈18 时噪声 ±15pp，**不能逐轮归因**；长度方向要分层报（评委偏短，而判断题仪表偏长）。
- 阈值/字段清单一律派生自产品常量或参数默认值，不钉字面量；夹具句集只许一份。
- 加新闸门/新夹具不得把旧期望从"该留"改成"该丢"；要拆成留/丢一对。
- 长跑期间不部署、不改受闸门守护的文档；`sync_cloud.py` 的 Warn（例如"本地 webui 源码比 dist 新"）当失败处理。
- 探针仍在生产库里建项目：**不要清理**（删行不可逆，等人工点头），也别拿"项目数对账一致"当"环境干净"。

## 7. 不许做

无外部信号的自我批评/"再想一想"；BoN；FLARE/DRAGIN；训练检索分类器；换更强模型；
把"胜率超过 WorkBuddy/Elicit"写进任何材料；用自家造的题量自家的进步；
改 S1—S8 判据来"再试一次"；打印或落盘口令/密钥/`auth.json`；提交 `data/yanban.db`；
把真人原话或含凭据的文件推到任何仓库；代我发帖/送审（只交草稿）。

## 8. 给队友的汇报草稿模板（填实测数，指得到文件；填不了的行就写"未量"）

> **研伴 2.0 · 本轮：P3 缺口→子查询补检索的 A/B 有结论了**
> 1. 起跑前置：活的源 __/4（真发 __ 包，N2 是否在场：__）⇒ 于 __ 起跑（`g16_`）。
> 2. 分母：尝试 __ 对，可用对 __（下限 13）。损耗逐条归因：缺样 __ / 没走到检索轮 __ / 走到但 0 卡 __。
> 3. 三档指标（合并池率 + 配对 bootstrap 95% CI）：recall __% → __%（差 __pp，CI [__]）；
>    precision 挂过/列出 __% → __%；撑住/挂过 __% → __%。代价：调用 __ 次、整串对话中位延迟 A __s / B __s。
> 4. 结论（取 `decide()` 的码）：留下 / 不留下 / **未证明**；样本量定性：__。
> 5. 下一步已排序：N2（429 不重试，前后数=每失败源 3 包→1 包）→ N1（扩母体到 ≥24 对再开新预登记）。
> 6. 仓库：yanban `____`（本地）；team-repo `____` 已 push（两行相等）；证据 `g16_`–`g16_`；
>    仪器快照 `measure-____`。G1 现值以 `yanban/docs/RUNTIME_STATE.md` 的 `^G1 pytest=` 行为准。

## 9. 同学复核进来的四条待办 + 三处口径纪律（写任何材料都要守）

同学把本轮复述成"1 引用校验 / 2 补检索对照 / 3 统计现象 / 4 三个未解决 / 5 仓库与数据安全"，
方向都对。其中三条已登记在 `yanban/docs/METHOD_BACKLOG.md`，**本轮不要求做完，但不许写反**：

| 编号 | 内容 | 现在的状态 |
| --- | --- | --- |
| N2 | 一次失败的 `search()` 对限流源实发 3 包（429 的 HTTP 层重试在烧日额度） | 未治；§5 第一条就是它，改法与前后数量具已写死 |
| N3 | 「内容新增价值」没有可用量具（轮 94 的 +1.4pp 既不能算证明也不能算否证） | 未立项；可走的路是把"新增价值"拆成可机检子维度，每个都要配"关掉它就该变差"的植入证明 |
| N4 | 线上库里全是探针自造会话（无真实用户数据）；真人原话只留本地不外发 | 已核实并落成机制（内容判据 `rpid` ⇒ 镜像拒收）；写结论时必须带"在这个自造分布上" |

三处口径差（同学版与实测的措辞不一致处，出材料前逐条对）：
1. **是"机检通过率"，不是"机器打分"**。`grounding_report` 是字面重合的程序化尺子；模型评委对
   "编造引用"已被证明**没有判别力**（`g155`：fabricated 1/10）。两者互相背书＝假证据。
2. **"重试 3 次"应为"实发 3 包"**（1 次首发 + 2 次重试；四源体检 6 包，`g166`）。
   N2 的前后数按"每失败源包数 3→1"出，按"次数"出会与包数计数器对不上。
3. **"合格样本 10 个"应为"可用对 10 对"**（下限 13 对；一"对"= 同一串用户话在两臂各跑一次）。
   单位错一分母虚高一倍，符号检验的 n 跟着错。

另外同学版里"故意把参考文献顺序打乱一点点，正确率掉到 9.2%"这句要收紧成可复现表述：
**把依据池整体轮转一格**（`pool[1:]+pool[:1]`），接地率 85.1%→9.2%（9.25 倍，`g164`）——
"一点点"是不可复现的，别人照做可能转两格或随机洗，读数就不等价。

