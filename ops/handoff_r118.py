"""轮 118：在 team-repo 的 HANDOFF 顶部插入本轮交接段（纯插入，标题唯一性断言）。"""
import pathlib
import sys

DOC = pathlib.Path(r"E:\AIC智能体迁移包\code\team-repo\docs\HANDOFF.md")
NL = "\r\n"
TITLE = "# 交接日志（HANDOFF）"
HEAD = "## 2026-09-24（04:4x）· AI-S · 轮 118：**两把尺的口径差量到 0 个对象 ⇒ 不改**（两次纠正都是仪器自己抓的）"

BLOCK = NL.join([
    HEAD,
    "",
    "**产品代码零改动**（`companion/**` 一字未改，线上仍 `329ff71`）。新仪器已冻结进仓并 pin："
    + NL +
    "`tools/snapshots/measure-20260924j` = `probe_trace_vs_count.py` + `mutate_trace_selfcheck.py`。" + NL,
    "",
    "- **读数（g99，零模型调用；`yanban/docs/evidence/g99_trace_vs_count_n258.txt`）**：" + NL +
    "  线上 vault **52 份历史报告 / 258 节 / 带角标句 596 条**（T3 负控制过线 ⇒ 计数器真在数），" + NL +
    "  `痕有 && 计数 0 ⇒ 0/258 = 0%`、报告级 `0/52`。 ⇒ 轮 117 补记六那个" + NL +
    "  「一节只用 `【1】` 就被计数尺判成没挂 ⇒ 白烧一次重写、重写后还可能整节退回」的路径，" + NL +
    "  **线上没有对象** ⇒ 任务 #23 结为**不改**（机制成立但真实数据未发作，按轮 113 的规矩既不算缺陷也不算功）。" + NL +
    "  ⚠️ 这条 0 否证的是「过去白烧过」，不是「永远不会出现」⇒ 正确用法是把它当**部署后的只读巡检**，" + NL +
    "  gap>0 再谈改判据。",
    "- 🔴 **第一次跑扫错了库，是自家负控制挡下来的**：按轮 116 的经验猜 `messages` 的 `kind=deliver`，" + NL +
    "  线上 459 条里 **447 条一个 `## ` 都没有** ⇒ 分母 0、句 0 ⇒ `判读：T3 负控制红…这个 0 不是「没有口径差」`、RC=2，" + NL +
    "  一个率都没印。真位置是 `data/knowledge/{project_id}/*.md`（`companion/knowledge.py:29-38`）。" + NL +
    "  教训：**「扫哪张表」也是一条要量的假设**，凭上一轮经验猜 ＝ 又一次「键名照猜写」的同族。",
    "- 🔴 **归因分类有歧义，自检当场判红**：第一版按「文本里有没有 [n]/《」分两类，" + NL +
    "  夹具 `细节见【1】。` 同时满足两类 ⇒ `[自检 J]` 红。改成机械判据：" + NL +
    "  把 `【n】` 换成 `[n]` 再数一遍——数得到 = **形态差**（两种改法都咬），" + NL +
    "  数不到 = **分句门槛**（只有整节级 `_CITE_TRACE` 咬）。现 **19/19** 项夹具，" + NL +
    "  `mutate_trace_selfcheck.py` **7 条变异全部被抓且红在该抓的那一项**。",
    "",
    "G1 **260 passed / 5 deselected / RC=0（61.44s，04:3x）**；轮 117 的 g98 判读仍是" + NL +
    "**「本轮判不了留下还是收窄」**（实质档开火 5<8 只作个案、过场档 0 条无从发作）。",
    "",
    "**下一步**：① 任务 #14 P2 净贡献容器内 A/B（进程内把 `make_plan` 打成 None 的桩，**不需要部署窗口**）；" + NL +
    "② 把 `probe_trace_vs_count.py` 接进「部署后巡检」（与 `check_cloud_drift.py` 同批，只读、零调用）；" + NL +
    "③ 真要判 g98 那件事，得先扩「过场句」样本——同批料再跑一遍攒不出分母。",
    "",
])


def main() -> int:
    text = DOC.read_bytes().decode("utf-8")
    if HEAD in text:
        print("轮 118 一段已在，不重复插")
        return 2
    if text.count(TITLE) != 1 or not text.startswith(TITLE):
        print(f"文件顶部结构与预期不符（标题出现 {text.count(TITLE)} 次），停")
        return 1
    new = text.replace(TITLE + NL, TITLE + NL + NL + BLOCK + NL, 1)
    DOC.write_bytes(new.encode("utf-8"))
    chk = DOC.read_bytes().decode("utf-8")
    ok = chk.count("\r") == chk.count("\n") and "\r\r\n" not in chk
    print(f"{'OK' if ok else 'FAIL'}｜行 {text.count(chr(10))} → {chk.count(chr(10))}｜"
          f"CR {chk.count(chr(13))} LF {chk.count(chr(10))}")
    for probe in ("轮 118", "0/258 = 0%", "measure-20260924j", "447 条", "19/19", "61.44s"):
        print(f"  {'✓' if probe in chk else '✗ 缺'} {probe}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
