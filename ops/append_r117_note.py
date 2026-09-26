"""轮 117 补记：预登记之后又改了什么（Q0—Q6 判据一字未动）。纯 append，CRLF 保持。"""
import pathlib
import sys

PATH = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")

SECTION = """### 轮 117 补记（接 g98 之前）：接线时撞出一个自己造的坑，h 同轮重冻过一次

- `--cases` 第一次接真池子就露馅：`run_cloud_probe.py` 会把**本地存在的文件**当数据上传、并从 argv 里剔掉，
  所以 `--cases <本地绝对路径>` 到了容器里只剩一个光杆 `--cases` ⇒ 探针会静默改用内置 5 情景，
  印出一份与 g97 长得一模一样、输入却完全不同的数。两端各堵一次：
  探针新增 `cases_preflight`（判 RC=2，对应自检 I 与变异 M7）；
  runner 对 `/tmp/` 开头的容器内路径不再报「文件不存在」（那条护栏是为本地路径打错设的）。
- 冻结之后又动了仪器 ⇒ **h 在同一轮里重冻过一次**。允许的理由写清楚：h 还没产出任何读数，
  换字节不会让「钉住的哈希」与「跑出读数的字节」分家；一旦跑出读数就只许另起日期目录。
  `pin_r117_snapshot.py` 现在会跟着换成当前哈希（留着旧哈希＝让测试替一份不存在的代码背书）。
- `freeze_r117_snapshot.py` 加了一步：**拿快照里那份字节跑 `--selfcheck`**，不绿就不算冻结完成。
  工作副本绿不代表钉住的绿 —— 这两份可以完全不同。实测快照字节 9 项全过 RC=0。
- 现行数（2026-09-24 02:0x）：`--selfcheck` **9 项全过**；`mutate_tier_selfcheck.py` **M1—M7 七条改坏全部被抓到**
  且各自红在该抓的那一项；`test_parse_tier_offline.py` **4/4**；G1 **260 passed / 5 deselected / RC=0**（64.40s）；
  `check_cloud_drift.py` **RC=0**（42 个 .py 逐文件一致 + 前端逐份核对），线上仍是 `329ff71`，本轮产品代码零改动。
- g98 的起法（照抄即可，别再现场想）：

      PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \\
          输出/scripts/probe_gate_yield_v2.py code/yanban/docs/evidence/g98_cite_pool.json \\
          --cases /tmp/g98_cite_pool.json 4

  容器里没有别的探针在跑（`ps -eo args | grep probe_` 空）才开始；先读「用例池 31 行 → 去重 19」
  与「探针上限 … = 76 条回复」两行再走开（Q0）。
"""


def main() -> int:
    old = PATH.read_bytes().decode("utf-8")
    body = old.rstrip("\r\n") + "\r\n" + SECTION.replace("\n", "\r\n")
    assert body.startswith(old.rstrip("\r\n")), "不是纯 append，停"
    assert body.count("\r") == body.count("\n") and "\r\r\n" not in body, "换行被写坏了"
    PATH.write_bytes(body.encode("utf-8"))
    print(f"补记已 append → {PATH.name}：CR {body.count(chr(13))} == LF {body.count(chr(10))}")
    tweak_state()
    return tweak_log_counts()


# 顺带把 RUNTIME_STATE 时钟行里那两个已 over 的字面数改到实数（自检 8→9、变异 M1—M5→M1—M7）。
# 同轮改自己刚写错的计数可以，但一样要走「锚点命中恰好一次」。
STATE = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\RUNTIME_STATE.md")
TWEAKS = [
    ("`--selfcheck`（八项手算样例，8/8 过）",
     "`--selfcheck`（九项手算样例 A—F 档位与措辞、G 去重、H 路径、I `--cases` 光杆，9/9 过）"),
    ("（M1—M6，逐条断言红在该抓的那一项，6/6 抓到）",
     "（M1—M7，逐条断言红在该抓的那一项，7/7 抓到）"),
]


def tweak_state() -> int:
    s = STATE.read_bytes().decode("utf-8")
    for a, b in TWEAKS:
        n = s.count(a)
        assert n == 1, f"时钟行锚点命中 {n} 次，不动：{a[:24]}…"
        s = s.replace(a, b)
    assert s.count("\r") == s.count("\n")
    STATE.write_bytes(s.encode("utf-8"))
    print("RUNTIME_STATE 时钟行的两处计数已改到实数（9 项 / M1—M7）")
    return 0


# 日志那节里也有同两处计数（写完之后又加了 H、I 两项与 M6/M7），一起改到实数。
LOG_TWEAKS = [
    ("八项断言（A 空池", "九项断言（A 空池"),
    ("H 用例池路径找不到必须拒）", "H 用例池路径、I `--cases` 光杆缺值）"),
    ("→ 8/8 过 RC=0", "→ 9/9 过 RC=0"),
    ("M1—M6 六条改坏全部被抓到", "M1—M7 七条改坏全部被抓到"),
]


def tweak_log_counts() -> int:
    s = PATH.read_bytes().decode("utf-8")
    for a, b in LOG_TWEAKS:
        n = s.count(a)
        assert n == 1, f"日志锚点命中 {n} 次，不动：{a[:24]}…"
        s = s.replace(a, b)
    assert s.count("\r") == s.count("\n")
    PATH.write_bytes(s.encode("utf-8"))
    print("日志轮 117 那节的两处计数已改到实数（9 项 / M1—M7）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
