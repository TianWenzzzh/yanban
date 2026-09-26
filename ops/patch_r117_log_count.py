"""把轮 117 日志里「七项断言」改成实数八项（H 是写完日志之后才加的）。

同轮内修自己刚写错的字面数，不算改历史；但照样走「锚点命中恰好一次」的替换，
不手写整段，避免顺手改到别处。
⚠️ 必须 read_bytes：`read_text()` 在 Windows 上会把 CRLF 折成 LF，锚点里的 \r\n 就永远命中不了
（第一版就栽在这儿 —— 断言 0 命中，替我把错误挡住了）。
"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")
OLD = ("自检用手算样例喂 `tier_report()`，七项断言（A 空池 / B 0 次开火 / C 角标句 0 / D 中位数算术 /\r\n"
       "  E 切分线归属 / F 空池不进档 / G 用例池去重）。跑法 `PYTHONUTF8=1 .venv/Scripts/python.exe "
       "输出/scripts/probe_gate_yield_v2.py --selfcheck` → 7/7 过 RC=0。")
NEW = ("自检用手算样例喂 `tier_report()` 与用例池读入，八项断言（A 空池 / B 0 次开火 / C 角标句 0 /\r\n"
       "  D 中位数算术 / E 切分线归属 / F 空池不进档 / G 用例池去重 / H 用例池路径找不到必须拒）。跑法\r\n"
       "  `PYTHONUTF8=1 .venv/Scripts/python.exe 输出/scripts/probe_gate_yield_v2.py --selfcheck` → 8/8 过 RC=0；\r\n"
       "  `mutate_tier_selfcheck.py` → M1—M6 六条改坏全部被抓到、各自红在该抓的那一项。")

s = PATH.read_bytes().decode("utf-8")
assert s.count(OLD) == 1, f"锚点命中 {s.count(OLD)} 次，不动"
body = s.replace(OLD, NEW)
assert body.count("\r") == body.count("\n"), "换行被写坏了"
PATH.write_bytes(body.encode("utf-8"))
print(f"已改：七项→八项；CR {body.count(chr(13))} == LF {body.count(chr(10))}")
