"""独立复核 ops/ 里到底有没有口令与真人原话（不复用 mirror_ops 的判定，另开一条路）。

🔴 判据要区分"字段名"与"字段值"：`.py` 源码里出现 `"user_text"`/`"rpid"`/`"bvid"` 是**工具在读写字段**，
   不是别人的话；原话只活在数据文件里，而数据扩展名（json/txt/log/db）被收录规则挡在门外。
   首版我把源码里的字段名也算成命中，报了 35 个"问题"——那是判据错了，不是数据错了
   （一条天天误报的闸门，下一次就没人看了）。所以这里改成三条真判据：
   ① 口令原文（比对不回显）；② 数据扩展名文件根本不该存在；③ 源码里不许出现**真实的 BV 号/整段语料值**。
"""
import hashlib
import os
import pathlib
import re

OPS = pathlib.Path(r"E:/AIC智能体迁移包/code/team-repo/ops")
TASK_DIR = pathlib.Path(r"E:/AIC智能体迁移包/输出")
tick = chr(96)
secret = b""
if os.environ.get("DEPLOY_PW"):
    secret = os.environ["DEPLOY_PW"].encode()
else:
    for name in sorted(os.listdir(TASK_DIR)):
        if "任务书" in name and name.endswith(".md"):
            t = (TASK_DIR / name).read_text(encoding="utf-8", errors="replace")
            m = re.search(r"root 密码 " + tick + r"([^" + tick + r"]+)" + tick, t)
            if m:
                secret = m.group(1).rstrip(tick).rstrip("*").encode()
                break

BV = re.compile(rb"BV1[0-9A-Za-z]{7,}")
DATA_SUF = {".json", ".jsonl", ".txt", ".log", ".db", ".sqlite", ".env", ".csv"}
hits_secret, hits_data, hits_bv, hits_doc = [], [], [], []
n = 0
for f in sorted(OPS.rglob("*")):
    if not f.is_file():
        continue
    n += 1
    data = f.read_bytes()
    if secret and secret in data:
        hits_secret.append(f"{f.name}（口令 sha 前缀 {hashlib.sha256(secret).hexdigest()[:8]}，值不回显）")
    if f.suffix.lower() in DATA_SUF:
        hits_data.append(f.name)
    if BV.search(data):
        hits_bv.append(f"{f.name}：出现真实 BV 号 {BV.search(data).group(0).decode()}")
    if "任务书" in f.name:
        hits_doc.append(f.name)

print(f"扫了 {n} 个文件｜扩展名：{sorted({f.suffix for f in OPS.rglob('*') if f.is_file()})}")
print(f"① 部署口令原文命中：{hits_secret or '零'}")
print(f"② 数据类文件（原话的载体）：{hits_data or '零'}")
print(f"③ 源码里嵌真实 BV 号：{hits_bv or '零'}")
print(f"④ 任务书类文档：{hits_doc or '零'}")
print(f"⑤ 口令可否取到（决定①是不是真验过）：{'可（已逐文件比对）' if secret else '不可 ⇒ ①未验，别读成通过'}")
bad = hits_secret + hits_data + hits_bv + hits_doc
print("结论：" + ("干净（四条判据全零命中）" if not bad and secret else
                 ("有问题：" + str(bad) if bad else "①没验成，不下'干净'的结论")))
