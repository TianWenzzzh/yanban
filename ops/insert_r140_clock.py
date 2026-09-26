"""把轮 140 那条 clock 记录插进 RUNTIME_STATE.md 的 clock 行（CRLF 文件，字节级替换）。

为什么不用文本编辑器改：这一行是**一整行几万字**，Edit 的锚点要在里面精确匹配一次；
字节级 replace 配「锚点必须恰好出现 1 次」的断言，改错了会直接抛，不会静默改到别处。
"""
import pathlib

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")
ANCHOR = "clock: 轮 139（2026-09-25 04:1x，".encode("utf-8")
NEW = ("clock: 轮 140（2026-09-25 04:5x，🆕 **#26 自己做完了：206 条外部真人提问进池，"
       "三关判定「自家代码树 0 命中」而正对照 7/7 抓得到 ⇒ #25 的分母不再是瓶颈**："
       "人给不出非自家语料，那就自己去拿——Stack Exchange 2.3 只读 GET，10 个（站点,标签）各取高票题，"
       "`user_text` **只放标题原文、零加工**（「不是我写的」这件事不能被我自己的手污染），每条带 "
       "question_id／永久链接／作者／发布时间／CC BY-SA 署名。四关里最要紧的是**正对照**："
       "把 `scan_title_origin.TITLES`（已知全是自家写死的情景）喂同一把尺子必须 7/7 命中，"
       "否则「外部语料 0 命中」完全可能只是扫描器根本没在扫。🔴 提前堵掉一个坑：外部语料落地后也躺在 "
       "`docs/evidence/*.json`，逐字扫描**必须跳过被扫语料自身**，不然它把自己的句子读成「自家情景」，"
       "0 命中永远拿不到。闸门首跑当场咬到：① 出处 206/213 ⇒ RC=3 拒发池子（7 条是账号注销后 owner "
       "整个消失）——修在**生产者**侧（缺出处不收＋计数），不是把闸门调松。门槛 46 由判定脚本用 `ast` "
       "从 `probe_plan_ab.py` 现读 `MIN_USABLE/USABLE_RATE` 算出，不抄第二份。两向都验过：新池 206 对 ⇒ "
       "起跑预算放行并印出「去重后取 206 对」；同一份池子按 N=12 传 ⇒ 照样 RC=3 拒跑"
       "（`g132_ab_gate_passes_on_external_pool.txt`／`g132_question_origin_gate.txt`）。"
       "🔴 三条如实的限制：(a) 这批是**英语科研社区**提问，解掉「提问不是我写的」，**不解**"
       "「线上=真实用户」——那句不许外推的限制照旧挂着；(b) 本地跑到第一条就 `没走到 repair`"
       "（此刻这台机器连不上模型），所以「放行」只证明预算这一关过了，真 A/B 必须在容器跑；"
       "(c) `probe_supply_precheck.py` 仍盯着 g98 的题号口径，换池重跑前别再拿它的 RC=0 当「分母达标」。"
       "外网这一小时抖了两次（`RemoteDisconnected`／`10060`，与轮 138 那次 SSH reset 同类），"
       "没改配置，重试＋离线补齐解决。两份仪器按日期冻结 `measure-20260925b` 并钉 sha256。"
       "本轮零产品代码改动 ⇒ 不部署。）旧一轮 ").encode("utf-8")

raw = P.read_bytes()
n = raw.count(ANCHOR)
assert n == 1, f"锚点出现 {n} 次，必须恰好 1 次才动手"
assert "轮 140".encode("utf-8") not in raw, "已经插过了，别插第二遍"
out = raw.replace(ANCHOR, NEW + "轮 139（2026-09-25 04:1x，".encode("utf-8"), 1)
P.write_bytes(out)
print(f"插入 {len(NEW)} 字节｜CRLF {out.count(b'\r\n')}｜裸 LF {out.count(b'\n') - out.count(b'\r\n')}")
