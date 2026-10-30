#!/usr/bin/env python3
"""把轮 317 的英文主题支持打进线上轮 316 版的 literature_partner.py。

🔴 为什么是"打补丁"而不是"覆盖整个文件"：本机仓库的 literature_partner.py 已经比线上新
（它依赖 `year_range`，线上轮 309 的 companion/extractor 里没有 ⇒ 直接覆盖会让容器
ImportError 起不来，服务全挂）。所以只做 4 处定点插入，其余字节一个不动。
"""
import base64, shutil

TARGET = "/opt/yanban/yanban/literature_partner.py"
BACKUP = "/tmp/lp316.bak"
ADD_B64_PATH = "/tmp/r317_add.b64"

raw = open(TARGET, "rb").read()
crlf = b"\r\n" in raw
src = raw.decode("utf-8").replace("\r\n", "\n")
ADD = base64.b64decode(open(ADD_B64_PATH).read()).decode("utf-8").replace("\r\n", "\n")


def must(old, new, label, count=1):
    global src
    n = src.count(old)
    assert n == count, f"{label}: 锚点出现 {n} 次（期望 {count}）"
    src = src.replace(old, new, count)
    print(f"  OK {label}")


# 1) 新增块插到 _slot_topic 之前
must("def _slot_topic(text: str) -> str:",
     ADD + "def _slot_topic(text: str) -> str:", "插入新增块")

# 2) _slot_topic 开头加"引号优先"
must(
    '    if not text:/n'
    '        return ""\n'
    '    s = re.sub(r"[「『【\\[]\\s*([^」』】\\]]{2,20})\\s*[」』】\\]]", r"\\1", text)',
    '    if not text:/n'
    '        return ""\n'
    '    # 🔴 引号优先（轮 317 线上实测）：真主题躺在引号里，而同一句后面跟着指令文字\n'
    '    #    （"主题是一个名词短语就行"）。按标记词只会抓到那句指令 ⇒ 先认引号里的。\n'
    '    for q in _quoted_spans(text):\n'
    '        if _is_instruction(q):\n'
    '            continue\n'
    '        if _quoted_looks_like_topic(q):\n'
    '            return q.strip()\n'
    '    s = re.sub(r"[「『【\\[]\\s*([^」』】\\]]{2,20})\\s*[」』】\\]]", r"\\1", text)',
    "引号优先")

# 3) 槽位候选循环加指令过滤
must(
    "    for raw in cands:/n"
    "        v = _strip_candidate(raw)",
    "    for raw in cands:/n"
    "        if _is_instruction(raw):\n"
    "            continue\n"
    "        v = _strip_candidate(raw)",
    "指令过滤")

# 4) _extract_topic 加英文通道
must(
    "    valid = [x for src in sources for x in (capture_topic(src), _strip_candidate(src)) if _usable_topic(x)]\n"
    "    if valid:/n"
    "        return _trim_edges(min(valid, key=len))",
    "    valid = [x for src in sources for x in (capture_topic(src), _strip_candidate(src)) if _usable_topic(x)]\n"
    "    if valid:/n"
    "        return _trim_edges(min(valid, key=len))\n"
    "    # 🔴 轮 317：整句纯英文的外部调用（\"search for papers on multi-agent systems\"）——\n"
    "    #    中文那套标记词一条都不认它，老通道只能抓到\"论文\"\"相关\"这类泛化尾巴 ⇒ 补一条英文通道。\n"
    "    #    放在老通道**之后**：中文场景一律走老通道，这条只兜英文，不改变既有行为。\n"
    "    en = _english_topic(t)\n"
    "    if en:/n"
    "        return en",
    "英文通道")

shutil.copy2(TARGET, BACKUP)
out = src.replace("\n", "\r\n") if crlf else src
open(TARGET, "w", encoding="utf-8", newline="").write(out)
print("WROTE", TARGET, len(out), "bytes | crlf =", crlf)
