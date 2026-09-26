"""把 measure-20260923h 登记进 tests2/test_measure_snapshot.py 的 PINNED。

三条规矩：
① 哈希由脚本从**快照字节**算出来，不手抄（手抄的哈希一旦与文件分叉，"钉住了"只是看起来钉住了）；
② 找不到锚点就停，不按行号猜着插；
③ 同轮重冻（字节变了）必须把哈希一起换掉 —— 留着旧哈希等于让测试替一份已不存在的代码背书。
目标文件可能是 LF（源码）也可能是 CRLF（文档），插进去的片段跟着它走；
第一版按"整仓 CRLF"写死断言，对一份 LF 源码报了"换行被写坏了"，挡住了写入但理由是错的。
"""
import hashlib
import pathlib
import re
import sys

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
TEST = REPO / "tests2" / "test_measure_snapshot.py"
SNAP = REPO / "tools" / "snapshots" / "measure-20260923h"
KEY = "measure-20260923h"
BLOCK = re.compile(rf'    "{KEY}": \{{.*?\n    \}},\n', re.S)
COMMENT = ("    # h = 轮 117 起 g98 之前钉的新一代：逐样本行加「前置长度 + 接地率」两列、\n"
           "    # 代价按实质/过场两档分开、`--cases` 能吃 #19 的线上靶子池。\n"
           "    # 这一代的「改坏必须红」由 输出/scripts/mutate_tier_selfcheck.py 守着（README 记它的 sha）。\n")

files = sorted(p.name for p in SNAP.glob("*.py"))
assert files, "快照目录里没有 .py：先跑 freeze_r117_snapshot.py"
body_entry = (f'    "{KEY}": {{\n'
              + "".join(f'        "{n}":\n            "{hashlib.sha256((SNAP / n).read_bytes()).hexdigest()}",\n'
                        for n in files)
              + "    },\n")


def main() -> int:
    s = TEST.read_bytes().decode("utf-8")
    crlf = "\r\n" in s
    entry = (body_entry.replace("\n", "\r\n") if crlf else body_entry)
    if KEY in s:
        m = BLOCK.search(s)
        assert m, f"{KEY} 出现在文件里却找不到它自己的条目 —— 形状变了，手工看"
        if m.group() == entry:
            print("h 的哈希已经是当前字节的，无需改动")
            return 0
        out = s[:m.start()] + entry + s[m.end():]
        what = "同轮重冻 ⇒ 换成当前哈希"
    else:
        g = re.search(r'    "measure-20260923g": \{.*?\n    \},\n', s, re.S)
        assert g, "找不到 g 条目结尾 —— PINNED 的形状变了，手工看过再插"
        ins = COMMENT + entry
        out = s[:g.end()] + (ins.replace("\n", "\r\n") if crlf else ins) + s[g.end():]
        what = "首次登记"
    assert (out.count("\r") == out.count("\n")) if crlf else out.count("\r") == 0, "换行被写坏了"
    TEST.write_bytes(out.encode("utf-8"))
    print(f"登记 h（{len(files)} 个 .py，{'CRLF' if crlf else 'LF'}，{what}）→ {TEST.name}")
    print(body_entry.rstrip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
