"""轮 117 预登记段：纯 append 进 docs/ITERATION_LOG.md（CRLF 保持，改前断言是纯追加）。"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """## 轮 117（2026-09-24 01:3x）：把代价做成能算的 —— 两列、两档、一台会红的自检

### 这一轮先还的账（全部离线、零模型调用，改的是仪器不是产品）
- `probe_gate_yield_v2.py` 逐样本行补了「（前置 N）」与「｜接地 g/c」两列，并把代价汇总拆成
  **实质回复（前置 ≥200 字）/ 过场句（前置 <200 字）** 两档 —— 轮 116 的 N2/N3 判据之所以落空，
  就是因为这台仪器当时既没印前置长度也没印接地率，判据绑定在它不产出的字段上。
- 新增 `--selfcheck`：`main()` 在 `LLM_MOCK=1` 下直接退出，所以这段汇总打印平时**一次都不会被执行**；
  自检用手算样例喂 `tier_report()`，七项断言（A 空池 / B 0 次开火 / C 角标句 0 / D 中位数算术 /
  E 切分线归属 / F 空池不进档 / G 用例池去重）。跑法 `PYTHONUTF8=1 .venv/Scripts/python.exe 输出/scripts/probe_gate_yield_v2.py --selfcheck` → 7/7 过 RC=0。
- 自检自己也假绿过一次：`mutate_tier_selfcheck.py` 第一轮把「两档切分线 200」改成 0，
  前四项样例照样全绿 —— 样例全在 ≥200 字那一侧。**已固化为一条命令**（四条→五条变异，
  每条断言"红在该抓的那一项"），现在 M1—M5 全部被抓到，RC=0。
- `parse_gate_yield_lines.py` 换成正则命名字段，并新增**与探针汇总对账**：
  两档各自把逐样本行还原出的「条数 / 开火数 / 接地 g/c」与文件里探针自印的「代价·…」比一次，
  对不上就 ❌ 并返回非 0（复刻一份汇总而不比对 = 幻影读数）。
  旧证据 `g97` 复跑：仍还原 50 条、并明确报「两档代价无从还原」RC=0；
  离线测试 `test_parse_tier_offline.py` 4/4 过（含"汇总少算一条必须作废"的反例）。
- `--cases <池子.json>`：情景可以换成 #19 从线上库捞的靶子池（实测 31 行 → 去重 19 个提问、追问 0 条）。
  找不到文件就 RC=2 拒绝出数，**不静默退回内置 5 情景** —— 那会印出一份看着像池子读数其实不是的数。

### g98 预登记（现在写，跑完不许改口径；每条都绑定这台仪器真会打印的字段）
样本：`--cases g98_cite_pool.json`，N=4 ⇒ 上限行自报 19 情景 × 4 轮 = **76 条回复**。
- **Q0 输入自证**：屏幕上必须先出现「用例池：31 行 → 去重后 19 个提问」和
  「探针上限：… = 76 条回复」。缺任一行 ⇒ 这份不是 g98（跑错情景集）。
- **Q1 产量**：`no_citation 开火 f/t` 只在**带卡分母**上算；实质档 t<8 ⇒ 该维记「未测」，
  既不得写"没有代价"也不得写"不会误伤"。
- **Q2 代价·实质回复档**：取「长度中位 a → b 字」那行，**b ≥ a×0.85 判通过**（下降不超 15%）；
  开火数 <8 ⇒ 只作个案描述，不判显著。
- **Q3 代价·过场句档**：这一档是**误伤候选**（过场句本来无话可引）。判据：该档 t≥8 且开火率 >50%
  且汇总行显示「带角标句 0 条」⇒ 判"闸门在这档没有可治对象"，下一步是把适用面收窄到 ≥200 字；
  t<8 ⇒ 同样记未测（两侧都要最小分母，这条是轮 106 立的规矩）。
- **Q4 回退触发**：逐道闸门任何一行出现「✗ 变差」⇒ 先修它，别去看胜率。
- **Q5 对账**：`parse_gate_yield_lines.py` 跑这份证据必须两档都「✅ 对上了」；
  出现 ❌ ⇒ 整份读数作废（RC 非 0），不进结论。
- **Q6 成本**：只有跑完才有的「平均 X 次调用/回复」；中途被杀则这一维判不了（逐样本行不含 calls）。
- **已知代价**：这一跑会在生产 SQLite 里新建约 76 个项目 —— 评测垃圾，用户 2026-09-23 已决定
  本轮不清理、只登记。跑前照例先做只读体检：`check_cloud_drift.py` 必须 0，且容器里没有别的探针在跑。
"""


def main() -> int:
    old = PATH.read_bytes()
    text = old.decode("utf-8")
    assert text.endswith("\r\n"), "日志结尾不是 CRLF 换行，先看清再 append"
    body = text.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(text.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行被写坏了"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"append {len(SECTION)} 字符 → {PATH.name}：{len(old)} → {len(body.encode('utf-8'))} 字节，"
          f"CR {body.count(chr(13))} == LF {body.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
