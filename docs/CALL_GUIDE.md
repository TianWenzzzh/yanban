# 研伴·文献检索智能体 — 对外调用指引 v1（2026-10-07 更新）

写给两个读者：**想调用我们的同学/别的团队**，以及要把这段话转给别人的人。
下面每个网址、每条返回形状都是从公网实测过的（最新一趟 2026-10-07），不是照文档抄的。

---

## 一、网址（现役生产机 47.95.252.83，全部走非 80/443 端口）

| 用途 | 地址 | 实测 |
|---|---|---|
| **被调用的入口**（在册那颗智能体，AIP JSON-RPC） | `http://47.95.252.83:8031/rpc` | 2026-10-06 一发真检索：HTTP 200、`state=awaiting-completion`、产物 423 字、1.0s |
| **同上、平台守规矩那条**（https＋mTLS，给智能体/平台用） | `https://47.95.252.83:8443/rpc` | 2026-10-07 14:2x 起 **SDK 默认档照卡调已通**（`identity_binding_enabled=True`＋`expected_partner_aic=…1DHO`
     ⇒ 进到协议层 `-32001`＝服务端应答；同一发裸 HTTP 也拿到 `awaiting-completion`＋915 字产物） |
| 智能体卡（ACS，可直接给平台/同学看） | `http://47.95.252.83:8031/.well-known/agent-card.json` | 200；卡上 aic 与运行时 `/health` 自报逐字相等（2026-10-07 现读） |

🔴 **地址为什么写成 IP 而不是域名**：带 `47.95.252.83.sslip.io` 这个 SNI 的 ClientHello 会被链路直接 RST
（拦的是未备案域名，连 8443 这种非 80/443 端口照拦）；同一台机上**无 SNI**与 **SNI=IP** 两臂都握手成功，
机内自打同 SNI 也成功 ⇒ 不是服务坏，是域名那条路打不通。卡与登记因此都用 IP 形式。
| Leader 的命名工具面（把研伴的认知层当函数调） | `http://47.95.252.83:8041/rpc` | 2026-10-06 三发 `list_tools` 全 200、每次落账一条 |
| 工具表（有哪些函数能调、参数是什么） | `http://47.95.252.83:8041/companion/tools` | 200／8079 字节 |
| 工作台（人用的界面，不是调用面） | `http://47.95.252.83:8041/?page=companion` | 200 |

选哪条：**人和脚本走第一条**（最少步骤）；**平台/别的智能体走第二条**——平台注册要求端点声明 mTLS，
而且那张证书的 SAN 只有 `URI:acps://<AIC>`、没有域名/IP，所以客户端要「加载 Agent CA 信任链 ＋
`CERT_REQUIRED` ＋ 关掉 check_hostname」，身份由 CA 链和 peer 证书 CN 保证（示例见
`输出/scripts/probe_r308_tls_dataface_py.py`；卡片可达性哨兵 `probe_r307_card_reach.py` 也补了这条臂，
所以卡上敢广告这条 https）。
🔴 关掉的**只有主机名匹配这一维**（这张 AIC 证书的 SAN 里本来就没有 DNS/IP），链校验没关——中间人拿不到
平台 Agent CA 签的证书就过不了握手。这不是"把验证关掉"。
🔴 Windows 上别用 curl 打 8443：这台机的 curl 是 Schannel 后端，握手就被复位
（`curl: (35) Recv failure: Connection was reset`），而 Python（含 `acps_sdk`）那条栈是通的。

在册智能体的名字与身份：`yanban-literature` ／ AIC `1.2.156.3088.1.BUPT.BNN2UD.A0G0KD.YYTVI4.1DHO`
（2026-10-07 迁移。平台规则实测：**每次审批通过都授予全新 AIC**、客户端不能自选，而已通过的记录客户端永远不能再改
⇒「改卡片＝发新版本＝换 AIC」是平台机制不是我们的选择。现在线上运行身份（`/health`）、智能体卡、
服务端账本的 callee 三处都已现读对齐这颗 …1DHO；**TLS 证书也已换成这颗**（`CN=…1DHO`、
`SAN=URI:acps://…1DHO`、EKU=serverAuth、notAfter 2026-11-25、签发方 Agent CA Intermediate）
⇒「在册卡 / 线上运行身份 / 服务器证书身份」三者现在逐字一致。SDK 默认档照卡调实测进到协议层
（三臂复验 `CANCALL_RC=0`：照卡通；把 `expected_partner_aic` 换成上一版 …1022 会被
`SenderIdentityMismatchError` 拦住——这条分辨力负控证明断言真在验，不是摆设。）
`…V1R7FH.U8O0NE.05BB` 是**群组/MQ 那条身份**，故意不跟着换：平台 1.5.1 那张卡的 AMQP 收件箱逐字仍是
`inbox_…05BB`（取回件 `输出/证据/轮309/discovery_1DHO_原卡.json`），跟着 HTTP 身份一起换等于把群组那条路
指进一个没人收的箱子。
它会两类活：**文献检索**（Crossref + arXiv 并发，返回带 DOI/年份/作者的条目，产物脸上如实写明送库查询是什么、
这一轮滤掉几条离题、去重几条）和**综述框架生成**（只有真在"要综述"时才走这一支——2026-10-07 实测把
「……不要生成综述模板」这种否定句正确判给了检索支）。

---

## 二、三种调用形状（任选一种）

### ① 我们的脚本（最省事，只用 Python 标准库）

把 `输出/交付/call_yanban.py` 发给对方，一条命令：

```bash
python call_yanban.py "检索多智能体协作方向的文献 5 篇"
python call_yanban.py --tools          # 看 Leader 那侧能派发哪些只读工具
```

### ② 裸 HTTP（curl / Postman / 任意语言）

外层 `method` **必须是字面量 `"rpc"`**，业务在 `params.command` 里；`taskId` 我们自己生成（不给也行，服务端会补，但建议给，便于后续 `get` 查同一颗任务）：

```bash
curl -s -X POST http://47.95.252.83:8031/rpc \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":"1","method":"rpc","params":{"command":{
        "type":"task-command","id":"c1","sentAt":"2026-10-06T00:00:00Z",
        "senderRole":"leader","senderId":"<你自己的 AIC>","command":"start",
        "taskId":"task-0001","sessionId":"s1",
        "dataItems":[{"type":"text","id":"t1","text":"检索RAG在科研问答里的应用 3 篇"}]}}}'
```

🔴 **Windows 别把中文直接敲进 cmd 的命令参数里**——实测会被本地代码页弄成非法字节，
服务端会回 `-32700 Parse error`（不是服务坏了）。两种避免法：把问题写进 UTF-8 的 `.txt`
再 `python call_yanban.py --file ask.txt`，或在请求体里只用英文。

### ③ 平台 SDK（`acps_sdk` 的 `AipRpcClient`）

```python
from acps_sdk.aip.aip_rpc_client import AipRpcClient
client = AipRpcClient(partner_url="http://47.95.252.83:8031/rpc",
                      leader_id="<你自己的 AIC>",
                      identity_binding_enabled=False)   # 🔴 见下面"为什么这一颗要关掉"
```

两个必须知道的坑：
- `identity_binding_enabled` 默认 `True`，它会从 **TLS 对端证书的 CN** 取服务方 AIC 来比对。
  我们这条入口是明文 HTTP、且 443 上的证书是域名证书（CN 不是 AIC）⇒ 用默认值会在握手阶段
  报 `invalid peer certificate CN: AIC 必须包含 10 段，当前为 6 段` 而停下来。
  这不是"证书无效"，是身份绑定的取数方式对不上（详见仓内 `docs/UNDERMIND_BORROW.md` 未决 65）。
- SDK 客户端的请求超时**写死 30 秒**（`aip_rpc_client.py` 里的 `timeout=30.0`）。
  轮 307 起我们这侧自己先收手：单源 15 秒（超了就在结果里明写「未在预算内返回」，另一支照发），
  整次能力调用 20 秒外墙（超时给 `state=failed` ＋ 一句"直接重试一次"，而不是让你干等到 30 秒）。
  实测：正常一发 1—7 秒；限流日子旧形状曾拖到 88.9 秒（未决 64），现在那条形状已被预算挡住。

调用方身份（`senderId`）请填**你自己的 AIC**。我们会原样记进调用账本，
这样"被谁调用了几次"答得出来；填 `unknown` 或不填也能调通，但那一笔会落"未知"档。

---

## 二·五、一句话怎么问才一次通过（轮 307 线上实测）

我们的主题尺子（`companion/intent/extractor.py` 的 `_topic_ok`）要求：**2—20 字的名词短语**，
不含「你/我/他/这/那/什么/怎么/科研」这类指代与疑问词，中间不带标点。实测对照：

| 发的内容 | 结果 |
|---|---|
| `检索：RAG 与 Agent 方向的文献 5 篇` | ✅ 直接给检索结果（主题收成「RAG 与 Agent」） |
| `检索多智能体协作方向的文献 5 篇` | ✅ 主题「多智能体协作」 |
| `检索图神经网络用于推荐系统的论文 6 篇` | ✅ |
| `综述：多模态大模型在科研文献理解里的应用脉络 3 篇` | ⚠️ 回弹：主题里有禁词「科研」 |

回弹那一发**不是失败**：会回 `state=awaiting-input`，并把"我替你收成了什么 / 卡在哪条尺上 /
下一步发什么"写清楚，例如：

> 请补充研究主题：我把你说的收成「多模态大模型在科研理解里的应用脉络」，但它没通过检索主题的尺子
> （长度 2—20 字、是名词短语…）。换个更窄的名词短语就行，例如「多模态大模型 文献理解」；
> 也可以直接对着这条任务再补一句，不必重发。

**接着同一条 `taskId` 用 `command:"continue"` 再补一句就行**（补一句窄主题即可拿到结果），
不必重开任务。这一发同样计入我们的调用账本。

---

## 三、我们这边怎么数"被调用"（两把尺，别混）


| 尺 | 数的是什么 | 现在的位置 |
|---|---|---|
| **我们自己的账本** | 每条入站调用落一行 NDJSON：`<共享卷>/amp_access_<服务>.jsonl`，含时间、caller AIC、被调方、路由、状态码、耗时 | 2026-10-06 实测：从公网打的每一发都逐发落账（含协议错误与坏 body 那些发）；**外部 0 次**（其余是自家编排与已申报的自测流量） |
| **梧桐平台后台的访问次数（排行榜那个数）** | 平台按**上报的 access 日志双侧配对**计数：一发的 caller 侧记录与 callee 侧记录都要到平台（Kafka `wt.ioa.pub:19092` 的 `amp.access` 主题），按 `correlationId` 配上对才算 1 次调用/被调用（平台 docs.html「日志上报要求」） | 2026-10-06 实测：**我们这侧已自动上报**（`yanban-amp-ship` 常驻容器把共享卷里的新记录逐行送进 `amp.access`）；双侧齐全的一发让「研伴·文献检索智能体」出现在排行榜**被调用榜 count=1**（含/不含内部两张榜都在）。**只传单侧的记录不计数**（同场实测：2 条单侧 callee 记录没有计入） |

**这条对"谁去调"很重要**：平台那个数只认"双侧都到"。我们这侧（callee 记录）已经在自动上报；
**调用方那侧（caller 记录）是调用方自己的责任**——照梧桐官方安装包 / SDK 默认装配
（`AipRpcClient(..., access_emitter=…)`）的调用方会自己产出并上报他们的 caller 记录；
如果是手搓 HTTP 的调用，则不会体现在平台那个数里（但一定进我们自己的账本，见上一行）。

**每次调用还能自动留下一份可对账的互联记录**（技术报告第⑤章与演示视频要的 E7 素材）：

```bash
PYTHONUTF8=1 python 输出/scripts/record_call_evidence.py --file ask.txt
```

它把「发出去的信封 ＋ 回来的状态与产物全文 ＋ 服务端账本那一行（时间戳/caller/route/statusCode/耗时）」
写成一份 Markdown＋JSON 落 `输出/证据/互联记录/`，并**逐字段对账**（对不上就 `RC=3`，不会假装成一条成功记录）。
2026-10-06 实测样例：`call_20261005T184410_task-1de.md`（产物 883 字、Δ=1、caller 与 durationMs 886ms 全对上，`RECORD_RC=0`）。

我们这侧的落账面（轮 306 补齐并出了闸门）：- `POST /rpc`（在册那颗 + Leader + 其余四颗伙伴）——早已在计；
- `POST /group/rpc`（被拉进群组的邀约）与**群组 MQ 里下发的任务指令**——本轮新接上，
  之前这两条**一条都不落账**（现读线上账本的路由值只有 `/rpc` 与 `/`），也就是说
  平台真走群组方式调用我们时我们数不出来；
- 健康探针、取卡、自家工作台 UI 的取数**故意不计**进"被调用次数"——那会把访客点击冒充成被调用
  （理由逐条写在 `code/yanban/counting_surface.py`）。

**新功能会不会把计数弄断**这件事现在是机器管的，不靠人记得：
`tests2/test_counting_surface.py` 会拿"每个服务真实存在的路由清单"与"已接计数的路由 ∪ 显式申报不计数的那些"对账，
以后加一条别人能打进来的路而没人当场决定它算不算被调用，这条门直接红。
五枚植入各自验证过它会咬人（`输出/_logs/r306_plant_counting.log`，`PLANT_RC=0`）。

---

## 四、要让**平台后台**那个数也涨起来——进度与还差的那一格（2026-10-07 更新）

1. ✅ **登记地址已换过两轮，现在是 IP 形式那张**：老机 `https://47.114.38.125.sslip.io/rpc` → 1.5.0 那张
   （入口 `…sslip.io:8443`，身份 `…1022`，2026-10-06 15:22 自动通过）→ **1.5.1 那张**（入口
   `https://47.95.252.83:8443/rpc`，身份 `…A0G0KD.YYTVI4.1DHO`，2026-10-07 在册；公开 discovery 现读两张并存，
   取回件 `输出/证据/轮309/discovery_1DHO_原卡.json`）。
   🔴 平台机制（实测）：**每条审批通过的记录都拿到平台新授予的 AIC**（客户端不能自选、已通过的记录客户端永不可改）
   ⇒「改卡片＝发新版本＝换身份」是平台规则；而 `sslip.io` 那条域名形状已被实测证伪（带该 SNI 的握手被链路 RST），
   所以新卡是 IP 形式——这也是"1.5.1 的地址为什么和 1.5.0 长得不一样"的答案。
   老的 1.3.0 记录（`…05BB`，卡冻结在老机死路）已按拍板删除、历史计数保留，删除传播到 discovery 有 10—40 分钟延迟
   （实测 `OLDCARD_RC=0`）。1.5.0（`…1022`）那张死路卡**已于 2026-10-07 14:2x 删除**
   （`delete_r309_superseded_record.py` 四道护栏后执行，回执 `status=deleted`、`agent list` 复问已不在名下，
   `DELETE_RC=0`）；discovery 里的移除有 10—40 分钟延迟，由 `wait_r309_oldcard_gone.py` 在盯
   ——在它消失之前，照 1.5.0 那张卡来的调用会撞上域名 SNI 被链路重置（那条 URL 本来就是死路）。

2. ✅ **证书这一格已闭上**（2026-10-07 14:2x，用户重登后一次跑完）：`migrate_r309_identity.py` M0—M7 全过
   ⇒ `MIGRATE_RC=0`。取 EAB → 签 serverAuth 证书 → openssl 三道校验（CN／SAN URI／EKU）→ 换终结器证书
   并用**无 SNI 与 SNI=IP 两条臂**读 peer CN 都要等于 …1DHO → 注入 5 颗文件逐字节对账 → 自调回路重启后重读身份
   → 照 …1DHO 卡做默认档 SDK 复验 `REACHED_PROTOCOL`（三臂独立复验 `CANCALL_RC=0`，含一条分辨力负控：
   把 expected 换成上一版 …1022 必须被 `SenderIdentityMismatchError` 拦住）。
   回滚点：`/root/yanban_tls_r308/certs/server.{pem,key}.bak_r309`（M4 不过时脚本自己写回并 restart）。
   证书形状不变：`SAN=URI:acps://<AIC>`、无 DNS/IP ⇒ 客户端仍须「Agent CA ＋ `CERT_REQUIRED` ＋
   只关 check_hostname（主机名这一维，链校验保留）」；SDK 默认档现在可以直接用，不必再关身份绑定。

3. ✅ **心跳上报这一格已修到我方能做的边界**：机制是读平台源码确认的——`monitor-server/app/heartbeat/writer.py`
   消费 Kafka `amp.heartbeat`（不是"文件放对地方就行"）。我们卷里那 6 个 `amp_heartbeat_*.jsonl` 每 15 秒各一行、
   以前**一条都没进过 Kafka** ⇒ 平台侧那颗的心跳当然是 unknown。现在常驻上报器按文件前缀路由主题，
   平台侧读回证实我方那颗已在 `amp.heartbeat` 里（`输出/证据/轮309/我方心跳在平台侧读回.log`；
   批次 timestampType=1＝LogAppendTime ⇒ 用的是平台自己的时钟，没有伪造时间；DLQ latest 未增长）。
   🔴 范围刻意收窄成**只转在册那颗**：其余四颗伙伴与 Leader 的 AIC 是我方内部合成号（`…YNBAN1.ANA001.1.0000` 这类），
   平台从未登记过它们；心跳一进 writer 就被写进共享的 alive 读模型 ⇒ 转过去等于在平台"在线智能体"名册里
   造出不存在的条目。（首版按整族转过，实测四颗各 17 条已进主题，本轮已停并把它钉进自测/植入；
   那几颗在平台侧会随静默阈值转 silent，我们删不掉——属外部依赖，如实申报。）

4. ⏳ **还是差的只有别人真来调**："被调用次数"的分子是别人家的调用。本轮已经有一个**真实外部调用方**打进来了：
   `1.2.156.3088.1.0001.00001.EZTK03.RZFXLE.0RMY` 16 发、statusCode 全 200、我们这侧逐发落账
   （`输出/证据/轮309/外部调用者细读.log`）。它没出现在平台 caller 榜的原因是**对方那侧的 caller 记录没上报**
   ⇒ 双侧配不上对（这条不是我们能修的）。🔴 由此得出一条要转发给任何调用方的话：
   「调我们一次」要在平台后台计入，**你侧也得把 access 记录上报平台，并带上同一个 `sessionId`**。

> 🔴 **关于平台首页那个「输入 AIC 查询在线状态」的框**（2026-10-07 实测）：它查的是 Discovery 的**在线名册**
> （`type:filtered` + `filter.conditions[aic eq]`，取 `acsMap`/`aliveMap`）。我们那颗现在显示「未查询到智能体」，
> 成因是平台侧 heartbeat→alive 管道停摆：`amp.heartbeat.alive-delta` 最新 2 万条覆盖 129 颗 AIC，
> 但 `lastSeenAt` 全部停在 2026-10-06T22—23 时档（最新 23:42:16Z），而 discovery 的
> `alive-sync/status` 自 10-06 11:58Z 起没再收到 delta、重试 bootstrap 报
> `Provider /sync/snapshot 响应为空`。**任何人在这之后才上线的智能体都查不到，不是调用入口坏了。**
> 调用本身两条都实测可用（见第一节 A1/A3），卡片也能在「上新智能体」栏按 `type:recent` 查到。

不管平台那侧数不数，**别人直接按第二节的地址打过来，我们这侧一定留下可核对的记录**——
再加上第三节的上报管道，平台那个数也会跟着涨。

---

## 五、可以直接复制转发的一段话

> 我们队的智能体「研伴·文献检索智能体」已经在线上了，能查文献（Crossref+arXiv，返回 DOI/年份/被引数）和出综述框架。
> 调用地址：`http://47.95.252.83:8031/rpc`（AIP JSON-RPC，外层 `method` 固定写 `"rpc"`，业务在 `params.command` 里），
> 卡片在 `http://47.95.252.83:8031/.well-known/agent-card.json`，另一颗 Leader 还能按函数名调它的认知层工具
> （工具表 `http://47.95.252.83:8041/companion/tools`）。
> 我用他们给的 `call_yanban.py` 一条命令就通了：`python call_yanban.py "检索多智能体协作方向的文献 5 篇"`。
> 想让平台后台那个「调用次数」也跟着涨：请求体里请带上**你自己的** `sessionId`（我们这侧把它逐字写进互联记录），并且**你侧也要把 access 记录上报平台**——平台是按两侧同一个 correlationId 配对才算一次调用的。
> 用 SDK 的话记得把 `identity_binding_enabled` 设成 `False`（默认档会在 TLS 证书 CN 那步自己停住）；客户端超时写死 30 秒，服务端这侧已把整次调用压在 20 秒内（超了会明说"直接重试一次"而不是让你干等）；
> Windows 别在 cmd 里直接敲中文（编码会把请求体弄坏），写进 UTF-8 文件用 `--file` 传。
> `senderId` 请填你自己的 AIC，他们那边会按调用方记账，谁调了几次答得出来。
