"""轮 116 补记（仪器部分，与 g97 读数无关，所以现在就落）：纯 append，先归一换行再写。"""
from __future__ import annotations

import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """

### 本轮已经付掉的两笔仪器账（g97 读数还没回来，这一段不含任何新读数）

- **#17 收尾判据分家**：`fetch_probe_output.py` 原来只有一条判据——末 3 行里找收尾行。
  那是按**文本边车**设计的，所以取一份已经写完的 50 条 JSON 夹具会被判 RC=4。
  现在两条路分开：文本仍认收尾行；**JSON 认「能解析 + 条数 == 你声明的 N」**，
  没声明 N 就只说得出「可解析」、判不了完整（RC=4）——**这条刻意做成不方便**：
  任何率都要有分母，取数据这一侧也一样。离线用真夹具验过 6 个分支（含三条负向：
  条数不符→4、没声明→4、文件截断解析不过→2），`输出/scripts/test_fetch_verdict_offline.py` RC=0。
- **顺手抓到一条自己踩的坑**：那条离线测试第一次跑，两个文本分支**判反了**。
  原因不是代码错，是我拿错了样本——`g96b_gate_yield_n48.txt` 是**人工整理过的证据**，
  探针自己的 `结论：` 那行被后面的注解压到文件中部，所以按"末 3 行"判它永远 RC=4；
  换成真正从边车取回的 `g96a_citegap_online.txt`（末行就是 `现场已存…`）两个分支立刻对上。
  ⇒ 结论写死：**RC=4 只描述"这份边车没写完"，不描述"这份证据不完整"**；
  以后谁拿整理过的证据文件去跑 fetch，看到 RC=4 别回头怀疑探针。
- **/tmp 防呆落地**：`fetch_probe_output.py` 现在拒绝把产物落在本机临时目录（RC=2 并说明
  Git Bash 把 `/tmp/...` 静默翻译成了 `C:\\Users\\...\\AppData\\Local\\Temp`），
  要落 Temp 得显式加 `--allow-temp`。负测跑过：传 `/tmp/g97_gate.txt` → RC=2，
  且印出来的正是被翻译后的真实落点。
- **改口三处**：两份快照 README 把证据文件名写成 `g96b2_gate_yield.txt`，仓里实际叫
  `g96b_gate_yield_n48.txt`（`g96b2` 这个编号根本不存在）。快照 .py 字节没动、哈希仍对得上，
  改的是说明。改完拿 `parse_gate_yield_lines.py` 对真文件复解析：48 条、`no_citation 0/48`、
  并印「这批行里没有卡数字段 ⇒ 带卡分母未知」——上一段说过的复解析结论这次是对着真文件名重做的。
"""


def main() -> int:
    old_bytes = PATH.read_bytes()
    old = old_bytes.decode("utf-8")
    assert "\r\r\n" not in old, "已存在 \\r\\r\\n，先修"
    assert old.count("\r") == old.count("\n"), "换行不齐，先查"
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    text = body
    assert text.count("\r") == text.count("\n") and "\r\r\n" not in text, "换行归一失败"
    PATH.write_bytes(text.encode("utf-8"))
    print(f"补记已纯 append：{len(old_bytes)} → {len(text.encode('utf-8'))} 字节，"
          f"行数 {old.count(chr(10))} → {text.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
