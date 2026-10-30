# 轮 318 交接提示词 —— 主题抽取通用化

> **用法**：把下面「交接提示词」整段复制，粘贴到新对话的第一条消息里。
> 文档保留在本仓库 `ops/HANDOFF_R318.md`，新对话里的助手可以直接读这个文件。

---

## 交接提示词（复制以下全部内容）

我要继续上一个会话的工作：把「文献检索智能体」的**主题抽取**从"碰巧对几个词"修成**通用能力**。

### 一、目标（这一轮要交付什么）

上一轮（轮 317）已经修好了线上截图里的场景：Leader 问 `multi-agent systems`，送库查的不再是「一个名词短语就行」，而是真主题本身。**这个已经上线并验收通过。**

但用户 2026-10-30 反馈：**"多智能体协作"这一个关键词能跑通，只是碰巧，不够通用。** 用户要求做到通用效果，不能只有这一个场景可用。

所以这一轮的目标是：

1. **建立覆盖面矩阵**（回归门），把"主题"的各种说法形态都列出来，每次改抽取逻辑都跑一遍，**新增失败数必须为 0**。
2. **修掉矩阵里当前失败的用例**，且不是逐个关键词打补丁——要抽出**通用规则**。
3. 线上部署 + 公网 mTLS 验收，**通过数不低于当前基线**。

### 二、当前线上状态（已核实，可直接采信）

| 项 | 值 |
|---|---|
| 服务器 | `47.95.252.83`（阿里云**轻量应用服务器** `Ubuntu-fjqn`，实例 ID `3a2d5d487276417c9f35bc2b2f989e02`，地域 cn-beijing） |
| 部署目录 | `/opt/yanban/yanban/`（宿主）→ `docker cp` 进 `yanban-literature-1` 容器 `/app/` |
| 线上 `literature_partner.py` md5 | `a23ca17a55331041ad46aeb2344841c2`（轮 317 已上线） |
| 线上 `companion/intent/extractor.py` md5 | `12e96c6505c57c7db289b77dbc657ef1` |
| 线上 `sources.py` md5 | `0dd3374e51514f1b67ebeeb76df75f5c`（与本地一致） |
| 服务 | 8031（literature）/ 8443（mTLS 反代）/ 8021 8022 8032 8033 8034 8035 8041 |
| 回滚点 | `/tmp/lp316.bak`（轮 316）、`/tmp/lp309.bak`（轮 309） |
| 部署通道 | **SWAS 命令助手**（云助手），不需 SSH、不需公网 |

### 三、🔴 最关键的前提：本地 HEAD 与线上**不同构**

上一轮踩过一次线上事故：直接把本机 HEAD 的整份 `literature_partner.py` 覆盖到线上 ⇒ 容器 `ImportError: cannot import name 'year_range'` ⇒ 服务全挂（已回滚恢复）。

原因是本地仓库 HEAD 比线上**新**（轮 312+ 重构版），线上是轮 316/317 结构：

| 函数 | 本地 HEAD | 线上 |
|---|---|---|
| `_user_span` | 有 | **无** |
| `_topic_candidates` | 有 | **无** |
| `_request_clauses` | 有 | 有 |
| `_english_topic` | 有 | 有（轮 317 补丁加的） |
| `_quoted_looks_like_topic` | 有 | 有（轮 317 补丁加的） |
| `_is_instruction` | 有 | 有（轮 317 补丁加的） |
| `extractor.py` 的 `year_range` | 有 | **无** |

**⇒ 本轮务必先决定同步策略（推荐：打补丁到线上，与轮 317 同法），不要整文件覆盖。**
轮 317 的补丁脚本 `ops/deploy_r317_en_topic.py` 是模板：4 处定点插入，锚点不匹配就 `assert` 中止、**不动文件**，先 `sed` 改 TARGET 在副本上试跑，语法+指纹+md5 全过才落盘。

### 四、通用性体检基线（**当前 21/26**，这 5 条是本轮要修的）

体检工具已落库：`ops/topic_health_check.py`（26 条用例，覆盖 A-标记词 / B-动宾 / C-纯词 / D-口语 / E-英文 / F-负例 六组）。

跑法：
```bash
# 本地（跑本机仓库版）
cd D:/AIC智能体互联/code/team-repo/yanban
PYTHONPATH="D:/AIC智能体互联/code/ACPs-community/acps-sdk" python ../ops/topic_health_check.py

# 线上容器内（跑真正生效的那份）
sudo -n docker exec yanban-literature-1 sh -c "cd /app && python3 /tmp/topic_health_check.py"
```
**本地与线上结果完全一致（21/26）**，已双向核实。

#### 5 条失败 + 逐层根因（已精确定位到函数与正则）

| # | 输入 | 期望 | 实际 | 根因（分层诊断结果） |
|---|---|---|---|---|
| 1 | `调研一下联邦学习的现状` | `联邦学习` | `联邦学习的现状` | `extractor.py:135` 的 `调研(?:一下)?((?:.{2,18}?)(?:方法\|现状\|进展\|...))` —— **非贪婪 + 尾部锚点**导致捕获组吞掉了「现状」。`capture_topic` 与 `_strip_candidate` 两条通道**都**返回带壳的结果，最短者仍带壳 |
| 2 | `研究大语言模型微调方法` | `大语言模型微调` | `大语言模型` | `extractor.py:130` 的 `研究((?:.{2,20}?)(?:方法\|模型\|算法\|技术\|系统\|框架\|的$\|$))` —— 捕获组在「模型」处就停了（非贪婪 + `模型` 出现在尾部候选里），把「微调」切掉。**真主题应为「大语言模型微调」**，「方法」才是体裁壳 |
| 3 | `看看 Transformer 综述` | `Transformer` | `Transformer 综述` | `extractor.py:136` 的 `(?:看看\|...)(?:.{2,16}?)(?:综述\|文献\|论文\|方向\|进展)` —— 捕获组未把尾部体裁词排除在**捕获之外**（轮 152 的「讲 X 的文章」是对的写法，见 144 行，尾部在捕获组外；这条没有） |
| 4 | `讲讲图神经网络的文章` | `图神经网络` | `讲图神经网络` | `extractor.py:144` 的 `讲((?:[\w一-鿿]{2,16}?))(?:的)?(?:文章\|论文\|综述\|报告)` —— 原文是「讲**讲**图神经网络」，动词「讲」出现两次，正则只吃掉一个 ⇒ 前导动词残留 |
| 5 | `please find recent papers about federated learning` | `federated learning` | `''`（空） | `_english_topic` 的滑窗逻辑：`about` 虽在 `_EN_STOP` 里，但 `find` 之后的 `recent papers` 段与 `federated learning` 段被切成两段；`federated learning` 只有 2 个词、**不含连字符**，被 `_english_topic` 自己的「必须含连字符或 ≥3 词」判据否掉 ⇒ 返回空 |

**另外注意第 5 条的更深层问题**：即使放宽词数，`_strip_candidate` 那条通道返回整句（`_topic_ok=False`）也过不了筛。英文场景目前**只有 `_english_topic` 一条路**。

#### 🔴 一条重要的历史教训（不要重复踩）

`_topic_ok` 这个产品谓词（`extractor.py`）是**共享尺子**，改它会波及别处（轮 301 线上实测：老形状在 1403 条真实 user 行上 100% 非空，会把「我编程还行但没跑过模型」整句当主题送去 Crossref）。
⇒ **优先改 `literature_partner.py` 里的 partner 侧后处理**（`_strip_generic_tail` / 尾部剥离 / 前导动词剥离），**不要动 `extractor.py` 的共享正则**。若非动不可，必须同时跑 `yanban/tests2/` 全套并对比基线失败数。

#### 现成的语料与测试资产

- `yanban/tests2/fixtures_topic_corpus.py`（115 行，正例 + 负例夹具）
- `yanban/tests2/test_topic_capture_corpus.py`
- `yanban/tests2/test_partner_slot_topic_r316.py`（轮 316 槽位）
- `yanban/tests2/test_partner_topic_channel.py`（有 KNOWN_MISS 钉子）
- `yanban/tests2/test_partner_echo_layering_r311.py`（JSON 信封 `{"text": ...}` 负例）
- `ops/probe_topic_capture_corpus.py`（语料普查探针）

**基线失败数（必须逐条对比，不得新增）**：
```bash
cd D:/AIC智能体互联/code/team-repo/yanban
PYTHONPATH="D:/AIC智能体互联/code/ACPs-community/acps-sdk;." python -m pytest tests2/ -k "topic or partner" -q --no-header -p no:cacheprovider \
  --ignore=tests2/test_deploy_precheck_gate.py --ignore=tests2/test_pdf_span_location.py --ignore=tests2/test_phase_d_pdf.py
```
⇒ **当前基线：5 failed**（3 个是收集错误，与本次无关）。改动后必须仍是 5 failed，**零新增**。

### 五、工具链（全部就绪，已验证）

| 工具 | 作用 |
|---|---|
| `ops/swas_exec.py` | SWAS 命令助手执行器（手写 HMAC-SHA1 签名，绕开 SDK 2.16.1 只走 HTTP 的限制；含出口代理 502 的退避重试） |
| `ops/yb_tabbit.py` | Tabbit 浏览器控制封装（仅在需要登阿里云控制台时用） |
| `ops/probe_r316_topic.py` | **公网 mTLS 验收探针**，现 14 条（中文 9 + 英文 5），线上 14/14 通过 |
| `ops/topic_health_check.py` | **通用性体检**（本轮新增，26 条），本轮的门禁 |
| `ops/deploy_r317_en_topic.py` | 轮 317 的定点插入补丁脚本（本轮打补丁的模板） |
| `ops/r317_en_topic_addition.py.txt` | 轮 317 新增代码块（新增块的组织方式参考） |

**公网 mTLS 验收怎么跑**（`ops/probe_r316_topic.py`）：
```bash
cd D:/AIC智能体互联/code/team-repo/ops
PYTHONPATH="D:/AIC智能体互联/code/ACPs-community/acps-sdk" python probe_r316_topic.py
```
证书：`D:\AIC智能体互联\code\yanban-registry\secrets\certs\r308_05BB_trust.pem`（**注意是 CRLF，要先归一化**）

### 六、🔴 这一路踩过的坑（照着做能省几个小时）

1. **绝不整文件覆盖线上**（本机 HEAD ≠ 线上，见第三节）。
2. **线上文件是 CRLF 行尾**（Windows 上传带来的）⇒ 打完补丁 md5 必然 ≠ 本地（本地是 LF）。校验要「**归一化行尾后比对关键符号 + 调用点存在**」，比 md5 更能说明问题。
3. **SWAS `RunCommand` 命令内容有长度上限**（>约 30KB 报 `CmdContent.ExceedLimit`）⇒ 分块传（本次用 3500 字符/块，`printf '%s' '...' >> /tmp/xxx.b64`）。
4. **`run_command` 的 Output 被截断到约 2000 字符** ⇒ 取回大文件不能靠它，只能分块写。
5. **补丁脚本里的 `\n` 会被 shell 吞成字面 `n`** ⇒ 用 `NL = chr(10)` 构造。
6. **整段正则锚点太密容易差一个字符** ⇒ 改用**行首定位**（`src.index("    if not text:" + NL, i)`）。
7. **插入位置要插在 `if not text: return ""` 之后**（不是 `if not text:` 之后，否则插进 if 体里，语法直接坏）。
8. **阿里云账号归属**：生产机在 `nick5478496697`（ID `1138172110842040`，手机号 `18935029242`）名下，**不是**比赛账号 `nick9420531144`（那个账号下只有 9/19 的旧机 `47.114.38.125`）。跨账号 ⇒ SWAS API 报 `NotFoundInstance`，**症状像权限问题，实际是账号归属问题**。
9. **Tabbit**：task 名必须固定（换名会撞 `TAB_OWNERSHIP_CONFLICT`）；子进程 env 必须显式 `TEMP=D:\Temp`（**纯 ASCII**，中文用户名会被 Git Bash 转乱码）；`finish --discard` 会**真的关掉用户的标签页**，别乱用；RAM 弹窗里的「新增授权」是 span，要用 `dispatchEvent` 或鼠标坐标点击。
10. **SDK `aliyun-python-sdk-core` 2.16.1 只走 HTTP**，阿里云会拒（`InvalidProtocol.NeedSsl`）⇒ 必须手写签名 + httpx https。

### 七、验收标准（这一轮的完成定义）

1. `ops/topic_health_check.py` **本地与线上都 ≥ 26/26**（当前 21/26）。
2. `pytest tests2/ -k "topic or partner"` **仍是 5 failed，零新增**。
3. `ops/probe_r316_topic.py` 公网 mTLS **≥ 14/14**。
4. 8 个容器全 Up；8021/8031/8032/8033/8034/8035/8041 health 全 200；8443 https 正常；看门狗 `*/2 * * * *` 在跑。
5. **宿主与容器 md5 一致**；回滚点已留。
6. **换 3 个从没测过的关键词**在梧桐平台上真实对话验证（例如「知识图谱」「联邦学习」「大语言模型微调」），不只跑探针。

### 八、这一轮建议的技术路线（供参考，可推翻）

不要按 5 条失败逐条打补丁——那正是"只有这一个场景能用"的根源。三条更通用的路子：

- **A. 通用化"尾部体裁壳"识别**：把「现状/进展/综述/方法/文章/论文/文献」等**体裁词**与**主题成分**分开判定。现在 `_GENERIC_TAIL` 只用于**判空**（`_strip_generic_tail`），不用来**改写**主题——这个保守设计是缺口 1/3 的直接原因。可以引入一个「可安全剥离的体裁词」白名单（与 `_GENERIC_TAIL` 分开），只在**剥离后仍有 ≥2 个实词**时才剥。
- **B. 前导动词剥离**：`讲讲`/`看看`/`调研` 等动词前缀应由一条通用规则剥（`_strip_candidate` 的动词表目前漏了「讲」「看看」「找」等，且不处理叠字）。
- **C. 英文通道放宽 + 与中文通道对称**：`_english_topic` 现在要求「含连字符或 ≥3 词」，把 `federated learning`、`large language models` 这类标准 2 词术语否掉了。可改为：**词数 ≥2 且每个词都不是停用词**，并把 `about/on/regarding` 后的宾语作为强候选。⚠️ 已知反例（`tests2` 有钉子）：JSON 键名 `text`、枚举清单 `Cora CiteSeer PubMed`、纯中文句里夹的英文缩写（`用 BERT 方法`）都不能被当成主题 ⇒ 放宽时必须同时钉住这些负例。

**同时**：`_extract_topic` 目前是「两条规则通道各出一枚候选，过筛者取**最短**」。这个"最短优先"在通用场景下是个**启发式陷阱**（缺口 1/2/3/4 全是它选错了候选）。值得考虑改成**带权打分**（槽位信号 > 引号 > 标记词邻近 > 动宾宾语 > 裸名词；同权重取短），或对两条通道的候选做**一致性校验**（两条都认可才算）。

### 九、遗留待办（用户还没拍板，可在新对话里一并问）

1. **「不要检索任何东西」仍会执行检索**（抽出「不要任何东西」）——拒答逻辑独立于主题抽取，轮 316/317 都没动。
2. **清理冗余 RAM 子账号**：比赛账号 `nick9420531144` 下的 `yb-deploy`（含 `AliyunECSFullAccess` + `AliyunSWASFullAccess`）是多余的（生产机不在该账号），删掉可减少一个常驻 AK 的攻击面。**删除需要再给一次短信验证码**。生产机账号下的 `yb-deploy` 请保留——它是部署通道。

### 十、凭证（已在本机，勿外传）

- `~/.workbench/config.json`（mode=AK）→ 指向生产机所属账号 `nick5478496697`
- `D:\Temp\aliyunsign.py` 里的 `AK` / `SK` 常量同上
- `ops/swas_exec.py` 从环境变量 `YB_AK` / `YB_SK` 读，也支持直接改文件顶部

### 十一、开始前请先做这三件事

1. **读 `D:\AIC智能体互联\.workbuddy\memory\2026-10-29.md`** 的最后三节（轮 316 部署、轮 317 修复、本轮体检），那里有完整的上下文与踩坑记录。
2. **读 `D:\AIC智能体互联\code\team-repo\ops\HANDOFF_R318.md`**（本文件）。
3. **跑一遍 `ops/topic_health_check.py` 确认基线仍是 21/26**，再动手改。

---

## 附：本轮（轮 317→318 交界）的新增产物

| 文件 | 说明 |
|---|---|
| `ops/topic_health_check.py` | 通用性体检，26 条用例，6 组分类，本地/线上通用 |
| `ops/HANDOFF_R318.md` | 本交接文档 |
| `D:\Temp\health_check.b64` | 容器内体检脚本的传输中间件（可删） |

线上**未做任何改动**（轮 317 的成果保持在线上生效状态）。


---

# 轮 318 / 318b 上线结果（2026-10-30 17:30—18:35）

## 一、已上线（生产真实生效）

| 版本 | commit | 线上 md5（宿主=容器） | tag |
|---|---|---|---|
| 轮 318 | `598f1d7` | `c64ac1bc26cc386968fe9a01610f8a60` | `r318-topic-generalization` |
| 轮 318b | `d4032aa` | `4423861f272d74e1860f3b3e1bbd9eba` | `r318b-long-sentence` |

回滚点：`/tmp/lp317_r318.bak`（R317 原版）、`/tmp/lp318_r318b.bak`（R318 版）。
体检脚本：`/tmp/topic_health_check.py`（已同步 33 条版）。

## 二、验收数字（全部实测，非看断言颜色）

| 项 | 结果 |
|---|---|
| 容器内体检 | **33/33** |
| 公网 mTLS 探针（`ops/probe_r318_topic.py`） | **21/21** |
| 叮当式长句探针（`ops/probe_r318_dingdang_shape.py`） | **5/6**（未过那条是老通道已签字的既有行为，见下） |
| 8 容器 | 全 Up |
| 7 个健康端口 | 全 200 |
| 宿主 md5 = 容器 md5 | 一致 |
| 平台 discovery | ACS 在册、active、**alive=true** |

## 三、轮 318b 修的是什么（既有缺口，不是本轮回归）

**现象**：叮当里用户说自然语言长句（「帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展」），
主题抽空 ⇒ 调用方收到「请补充研究主题」。**R317 与 R318 行为逐字一致** ⇒ 既有缺口。

**根因**：`capture_topic` 的 12 条正则全是「触发词 + 固定尾词」形状，长句里没有触发词 ⇒ 空；
`_strip_candidate` 剥完的串超 20 字上限 ⇒ 整体被否。缺的是「在句内找术语」这一步。

**修法**（不用领域词表）：以**请求动词为锚点**、到**第一个虚词边界**（在/对/做/的/方法…）为止
切出术语核心；边界词表是通用虚词/体裁词。候选过四道闸：剥壳 / 名词短语 / 核心后有限定成分 /
同一把尺。共享负例语料 52 条实测**误捕 0**。

**接入边界**：只在**老通道失败**或**老通道全体含范围限定介词**时启用 ⇒ 老通道产出是权威
（`图神经网络的综述`、`强化学习的样本效率` 都是冻结后已签字的行为）⇒ **52 条共享语料行为差异 0**。

## 四、🔴 两条必须留痕的已知代价

1. **「检索一下大语言模型做代码生成的评测方法有哪些」→ `代码生成`**（叮当式探针唯一未过的一条）。
   老通道（`capture_topic` 的「做X生成」那条正则）先给出 `代码生成`，回退通道给的是更贴题的
   「大语言模型」，但**老通道产出属已签字的冻结行为，不在本轮改动范围**。
   已在 `tests2/test_partner_topic_generalization_r318.py` 用
   `test_long_sentence_where_the_old_channel_already_answers_is_not_touched` 显式钉住。
   ⇒ 下一轮若要改，判据应是「动作宾语型正则抓到的是**做什么**、不是主题」，不是逐词补。
2. **共享语料 `capture_topic` 期望 vs partner 层实际口径本就不同**（如期望 `幻觉`、partner 层
   给 `大语言幻觉的缓解方法`）。这是历史冻结行为，本轮**未改**，差分已确认与上线版逐字一致。

## 五、🔴 梧桐 UI 端到端对话：仍未做（需用户配合）

叮当的真实入口是 `POST https://wt.ioa.pub/dingdang/api/chat/send`，需要**平台 UI 登录态的
`access_token`**。本机 registry 令牌在叮当域被 401 拒绝（域隔离），且历史记录明确写过
「平台登录必须由用户本人完成」（通行密钥要系统弹窗确认）。

⇒ **需要用户在浏览器登录 wt.ioa.pub 后，在叮当里对「研伴·文献检索智能体」发一轮**，
例如「帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展」，看返回的主题是不是「联邦学习」。

## 六、🔴 SWAS 回显解析假象（本轮踩过，务必记住）

`ops/swas_exec.py` 对 SWAS 返回的 Output **无条件再 Base64 解码一次**，而传输层已经自动解过一层：

- 32 位十六进制 md5 → 被当 Base64 解成 24 字节二进制 ⇒ **误判「md5 不符」**；
- 长文本恰好触发 padding 异常被吞 ⇒ 看起来正常 ⇒ 同一份代码两次读数不一致的假象来源。

**解法**：判定用**非 4 倍数的哨兵串**（如 `LP318_MD5_CHECK_OK`），客户端解析用
`D:/Temp/r318_online/swas_safe.py`（只改客户端解析，不改仓库）。
