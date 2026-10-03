# 轮 264 工装：把 2026-10-03 用户手工清理掉的历史证据路径，从**闸门自己的失败输出**里
# 生成一份逐条名单，落进 git 受管位置 `code/yanban/docs/EVIDENCE_SWEEP_20261003.txt`。
#
# 为什么这么生成：名单不许手抄（抄一遍就会把"我以为在的"当成"在的"）。唯一来源＝
# `tests2/test_doc_evidence_paths.py` 那次判红打印的 missing 集（现读 `输出/_logs/r264_docpaths.log`）。
#
# 判据（跑前写死）：
#   S1 只认 `输出/_logs/` 与 `输出/_scratch/` 两个前缀 ⇒ 任何一条不以此开头就 RC=2
#      （豁免范围必须钉死在"被清掉的那两个目录"，不许顺手把 docs/screenshots 也放进来）。
#   S2 条数地板 ≥300（轮 264 实测：闸门一次报出数百条；真值由本支现场打印，不写进文档当抄本）。
#   S3 每条此刻必须**确实不在盘上**（在盘上说明名单过期 ⇒ RC=2，别把还活着的东西宣布成丢了）。
#   S4 落盘后回读逐字节相等，且打印前缀分布与"两个前缀各多少条"。
# 退出码：0 名单成立 / 2 判据不过 / 4 目标文件已存在（不覆盖）。
import os
import re
import sys

ROOT = "E:/AIC智能体迁移包"
LOG = os.path.join(ROOT, "输出/_logs/r264_docpaths.log")
OUT = os.path.join(ROOT, "code/yanban/docs/EVIDENCE_SWEEP_20261003.txt")
PREFIXES = ("输出/_logs/", "输出/_scratch/")
FLOOR = 300

txt = open(LOG, encoding="utf-8").read()
head = [l for l in txt.splitlines() if l.startswith("E       AssertionError: 文档点了不存在的证据文件")]
if len(head) != 1:
    print("判读：S0 闸门判读行命中 %d 次（要求恰好 1）⇒ SWEEP_RC=2" % len(head)); sys.exit(2)
body = head[0].split("：", 1)[1]
# 🔴 扩展名集合必须与闸门那份 PATH_RE **逐字同形**（`tests2/test_doc_evidence_paths.py:24`，
#    里面没有 json）⇒ 多一个扩展名就会把闸门根本没判的东西写进豁免名单，名单就成了自造的第二把尺。
paths = set(re.findall(r"(?:输出|docs|code)/[\w./\-\u4e00-\u9fff]+\.(?:py|mjs|log|png|jsonl|md)", body))
if len(paths) < FLOOR:
    print("判读：S2 只提出 %d 条（地板 %d）⇒ 提取器或判读行不对，SWEEP_RC=2" % (len(paths), FLOOR)); sys.exit(2)
bad = sorted(p for p in paths if not p.startswith(PREFIXES))
if bad:
    print("判读：S1 有 %d 条不在两个前缀下：%s ⇒ SWEEP_RC=2" % (len(bad), bad[:6])); sys.exit(2)
back = sorted(p for p in paths if os.path.exists(os.path.join(ROOT, p)))
if back:
    print("判读：S3 有 %d 条此刻又在盘上（名单过期）：%s ⇒ SWEEP_RC=2" % (len(back), back[:6])); sys.exit(2)

per = {pre: sum(1 for p in paths if p.startswith(pre)) for pre in PREFIXES}
lines = ["# 2026-10-03 21:29→21:51 之间，用户手工清理了 输出/_scratch/（整目录）与 输出/_logs/（全部内容）。",
         "# 本名单＝那一刻 `tests2/test_doc_evidence_paths.py` 判红时打印的 missing 集，逐条原样冻结；",
         "# 闸门对**名单内**的路径只申报不判红，名单外（含这两个前缀下轮 264 之后新增的任何一条）照旧判红。",
         "# 生成器＝输出/scripts/sweep_inventory_r264.py（S1–S4 判据在文件头），来源日志＝输出/_logs/r264_docpaths.log。",
         ""]
lines += sorted(paths)
blob = "\n".join(lines) + "\n"
if os.path.exists(OUT):
    print("判读：目标已存在 ⇒ SWEEP_RC=4（不覆盖）"); sys.exit(4)
tmp = OUT + ".tmp"
open(tmp, "wb").write(blob.encode("utf-8"))
os.replace(tmp, OUT)
back_bytes = open(OUT, "rb").read()
if back_bytes != blob.encode("utf-8"):
    print("判读：回读不等 ⇒ SWEEP_RC=2"); sys.exit(2)
print("名单 %d 条｜前缀分布 %s｜%d B" % (len(paths), per, len(back_bytes)))
print("判读：S1–S4 全过 ⇒ SWEEP_RC=0")
sys.exit(0)
