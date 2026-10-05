# 研伴·文献检索智能体 — 对外调用指引 v1（2026-10-06）

写给两个读者：**想调用我们的同学/别的团队**，以及要把这段话转给别人的人。
下面每个网址、每条返回形状都是 2026-10-06 从公网实测过的，不是照文档抄的。

---

## 一、网址（现役生产机 47.95.252.83，全部走非 80/443 端口）

| 用途 | 地址 | 实测 |
|---|---|---|
| **被调用的入口**（在册那颗智能体，AIP JSON-RPC） | `http://47.95.252.83:8031/rpc` | 2026-10-06 一发真检索：HTTP 200、`state=awaiting-completion`、产物 423 字、1.0s |
| 智能体卡（ACS，可直接给平台/同学看） | `http://47.95.252.83:8031/.well-known/agent-card.json` | 200／3632 字节 |
| Leader 的命名工具面（把研伴的认知层当函数调） | `http://47.95.252.83:8041/rpc` | 2026-10-06 三发 `list_tools` 全 200、每次落账一条 |
| 工具表（有哪些函数能调、参数是什么） | `http://47.95.252.83:8041/companion/tools` | 200／8079 字节 |
| 工作台（人用的界面，不是调用面） | `http://47.95.252.83:8041/?page=companion` | 200 |

在册智能体的名字与身份：`yanban-literature` ／ AIC `1.2.156.3088.1.BUPT.BNN2UD.V1R7FH.U8O0NE.05BB`。
它会两类活：**文献检索**（Crossref + arXiv 并发，返回带 DOI/年份/被引数的条目）和**综述框架生成**
（输入含"综述/框架/脉络/开题"时走这一支）。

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
- SDK 客户端的请求超时**写死 30 秒**（`aip_rpc_client.py` 里 `timeout=30.0`）。
  文献检索正常 1—7 秒，但文献源被限流时会拖过 30 秒；要稳就自己发裸 HTTP（形状见②），
  或先 `start` 再用 `get` 轮询同一颗 `taskId`。

调用方身份（`senderId`）请填**你自己的 AIC**。我们会原样记进调用账本，
这样"被谁调用了几次"答得出来；填 `unknown` 或不填也能调通，但那一笔会落"未知"档。

---

## 三、我们这边怎么数"被调用"（两把尺，别混）

| 尺 | 数的是什么 | 现在的位置 |
|---|---|---|
| **我们自己的账本** | 每条入站调用落一行 NDJSON：`<共享卷>/amp_access_<服务>.jsonl`，含时间、caller AIC、被调方、路由、状态码、耗时 | 2026-10-06 实测：从公网打的每一发都逐发落账（含协议错误与坏 body 那些发）；总 139 行，**外部 0 次**（其余是自家编排与已申报的自测流量） |
| **梧桐平台后台的访问次数** | 平台侧统计的、经平台路由到我们的调用 | 需要**平台侧产生**，本地账本代替不了（口径见 `输出/02-技术报告落地大纲.md` E8） |

我们这侧的落账面（轮 306 补齐并出了闸门）：
- `POST /rpc`（在册那颗 + Leader + 其余四颗伙伴）——早已在计；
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

## 四、要让**平台后台**那个数也涨起来，还差两步（都要人工，我做不了）

1. **重新登记地址**：平台上的卡还指着老机 `https://47.114.38.125.sslip.io/rpc`，
   而那条 URL 在中国内地节点上会被阿里云**按域名拦**（未备案域名走 80/443 拦截，实测拿到 403 拦截页），
   老机现在只是"待下线的旧副本"（未决 69）。要换成 `http://47.95.252.83:8031/rpc`
   这种**非 80/443 端口**的形状，需要有人用 `acps-cli auth login` 登录平台再改登记
   （我们这边的 token 现在是 `INVALID_REFRESH_TOKEN`，我不代填凭据）。
2. **证书身份那层**：如果调用方坚持用 SDK 默认档（`identity_binding_enabled=True`），
   需要给在册那颗 AIC 签一张 AIC 形态的证书挂在入口上（未决 65 的两条出路，都要平台账号操作）。
   在那之前，请对方按上面②/③的形状调（裸 HTTP，或关掉身份绑定）。

不管平台那侧数不数，**别人直接按第二节的地址打过来，我们这侧一定留下可核对的记录**——
这就是"调用起来增加次数"现在能立刻生效的那一半。

---

## 五、可以直接复制转发的一段话

> 我们队的智能体「研伴·文献检索智能体」已经在线上了，能查文献（Crossref+arXiv，返回 DOI/年份/被引数）和出综述框架。
> 调用地址：`http://47.95.252.83:8031/rpc`（AIP JSON-RPC，外层 `method` 固定写 `"rpc"`，业务在 `params.command` 里），
> 卡片在 `http://47.95.252.83:8031/.well-known/agent-card.json`，另一颗 Leader 还能按函数名调它的认知层工具
> （工具表 `http://47.95.252.83:8041/companion/tools`）。
> 我用他们给的 `call_yanban.py` 一条命令就通了：`python call_yanban.py "检索多智能体协作方向的文献 5 篇"`。
> 用 SDK 的话记得把 `identity_binding_enabled` 设成 `False`，客户端超时 30 秒，检索偶发会超；
> Windows 别在 cmd 里直接敲中文（编码会把请求体弄坏），写进 UTF-8 文件用 `--file` 传。
> `senderId` 请填你自己的 AIC，他们那边会按调用方记账，谁调了几次答得出来。
