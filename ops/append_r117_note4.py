"""轮 117 补记四：判分器落地 + 两处"仪器自己会假绿"的形状。纯 append，不改历史。"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """### 轮 117 补记四：判分器落地（Q0—Q6 由机器判），顺带堵住两处只会长绿的形状

等 g98 的这段时间没有闲着，做的事只有一件：**把"跑完之后我来判"换成"跑完之后这台机器判"**。
理由是本报告里已经两次写下"部分样本手算 ⇒ 结论写歪"，那两次都是我在收尾阶段手工聚合。

- `parse_gate_yield_lines.py` 多了一个 `--judge`：Q0（池子与上限自证）、Q1/Q3（两档开火率）、
  Q2（开火样本的长度中位降幅 ≤15%）、Q4（任何「✗ 变差」压过一切）、Q5（对账）、Q6（调用数）
  全部只看探针收尾**真会打印**的那几行，最后印一句结论：留下 / 收窄到 ≥200 字 / 回退 / 先修闸门 / 判不了。
  离线测试 `test_judge_g98_offline.py` **11/11 过**，每条分支都有一条"必须这样判"的用例。
- 🆕 写判分器的过程中抓到一处**只会长绿的形状**：`one()` 遇到轮 117 之前的旧行格式时
  报的是"两档代价无从还原"并**返回 0** —— 如果 `--judge` 只看这个返回值，它就会对着
  g97 印出「Q5 对账 ✅」。"没比对"和"比对通过"被同一个 0 混成了一件事，
  这正是本轮键名事故（读不到 ⇒ 静默变 0）的孪生形态。
  正解：`one()` 现在把"比对了几个档"写进 `stat`，`main()` 据此算出三态
  `ok / mismatch / not-comparable`，`judge()` 只对 `ok` 往下判。
  并且补了两条**走 `main()` 的 CLI 级用例**（一份真能对上 ⇒ 继续判到被 Q0 拦下；一份旧格式 ⇒ 停在 Q5），
  因为 `recon` 这个字符串本身就是 `main()` 算的 —— 只测 `judge()` 等于把要验的那一步跳过。
- 🆕 长跑进度核对成一条命令：`probe_ps_check.py` 现在除了"还有没有探针进程 / 边车还在不在长"，
  还印 **已跑多少秒**（读 `/proc/<pid>/stat` 第 22 字段对上 `/proc/uptime`）、**逐样本行了几条**、
  **最后一行原文** 与 **边车 mtime**。此前我判"它是不是卡住了"要手工量两次字节数，
  而"活着但停在最后一条"恰恰是最需要看出来的一种。
- 🆕 修掉镜像脚本一个真实缺陷：`mirror_team_repo.py` 的 docstring 声称 data 不在镜像范围内，
  但 `data/yanban.db` 是**已跟踪**的（那句话是错的），于是每跑一次探针攒下的垃圾项目都会
  被拷进 `code/team-repo` 等着被提交 —— 这条"每次镜像都要记得手动还原"的规矩已经靠我记性执行了十几轮。
  现在它在 SKIP 名单里不拷，且拷完立刻 `git restore --staged --worktree` 还原回 HEAD，
  **还原不掉就 RC=2 点名**。负测（真做过，不是推理）：把源仓 db 字节直接写进镜像那份
  ⇒ `git status` 报脏 ⇒ 跑一遍镜像脚本 ⇒ 它自己还原干净（跑完 porcelain 为空）。
- ⚠️ **本轮欠自己一笔**：判分器是新的仪器，g98 由它出结论，所以那份结论对应的
  `parse_gate_yield_lines.py` 字节必须**另起一个快照目录冻结并 pin**（`measure-20260923h` 已经 pin 过
  就不动它 —— 改一个已 pin 的快照等于伪造"当时跑的就是这份"）。等 g98 落定再冻。
"""


def main() -> int:
    old = PATH.read_bytes().decode("utf-8")
    assert "轮 117 补记四" not in old, "补记四已经写过了，别重复 append"
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行被写坏了"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"补记四已 append → {PATH.name}：CR {body.count(chr(13))} == LF {body.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
