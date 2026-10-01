"""轮 227：把未决 20「学生说了形状，屏上仍是长答复」从一张截图量成一个分布（只读、0 次模型调用）。

为什么先量不先修：闸门阈值不能拍脑袋。产品里"形状让位"只证明了三条"多给东西"的闸门会收手（轮 215），
但**模型自己听不听话**没有分布——现在只有两个线上样本（轮 219/224，其中 224 是 14 句 / 544 字）。
库里躺着真实问答对，所以能直接量：学生这一轮提了形状要求的那些回合，助手回了几句、几字。

判线（跑前写死，不参与"修好了"的判定，只决定下一步做什么）：
  D1 样本量：n_pairs ≥ 10 才出分布结论；不足 ⇒ **独立 RC=3**（样本不够，不能读成"没问题"也不能读成"有问题"）。
  D2 系统性：形状回合里「句数 > 2」的占比 ≥ 0.5 ⇒ 未决 20 记**系统性**（下一步做 shape 闸门，阈值取自本分布的
     中位数与产品默认档）；< 0.2 ⇒ 记**偶发**（下一步补线上复现样本，不动产品）；0.2—0.5 ⇒ 记**中间态**，
     两个下一步都要做，不假装已决。
  D3 尺子自证：同一把分句正则必须能数出已知形状——对"一句话"夹具得 1，对三句夹具得 3；
     不自证通过 ⇒ 分布作废（RC=2）。

只读自证：SQL 只有 SELECT；探针文件只落 /tmp（宿主机 + 容器内各一份）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

INNER = r'''
import json, re, statistics
from companion.conversation import dialogue_manager as dm
SHAPE = re.compile("(一句话|简短|简洁|不要展开|别展开|不用展开|三行|两行|几条|列三条|少一点|别太长)")
SENT = re.compile("[。！？!?]+")
conn = dm._conn()
rows = conn.execute(
    "SELECT m.id, c.project_id, m.role, m.content FROM messages m "
    "JOIN conversations c ON c.id = m.conversation_id ORDER BY m.id ASC").fetchall()
pairs = []
for i, r in enumerate(rows):
    if r[2] != "user":
        continue
    ut = r[3] or ""
    if not SHAPE.search(ut):
        continue
    nxt = rows[i + 1] if i + 1 < len(rows) else None
    if not nxt or nxt[2] != "assistant":
        continue
    body = (nxt[3] or "").strip()
    sents = [s.strip() for s in SENT.split(body) if len(s.strip()) > 1]
    pairs.append({"uid": r[0], "aid": nxt[0], "pid": (r[1] or "")[:8],
                  "sents": len(sents), "chars": len(body),
                  "ut": ut[:60]})
def ns(lst, k):
    return statistics.median([p[k] for p in lst]) if lst else None
over2 = [p for p in pairs if p["sents"] > 2]
r1 = [s.strip() for s in SENT.split("图神经网络最常用的公开数据集是 Cora。") if len(s.strip()) > 1]
# 🔴 第一版三句夹具写成"甲。乙。丙。"，被 len>1 的噪声过滤全吃掉 ⇒ D3 自证判 0，分布作废重跑。
#    夹具必须与真实文本同形（每句 ≥2 字），否则自证测的是过滤而不是分句。
r3 = [s.strip() for s in SENT.split("第一句说明范围。第二句给出方法。第三句留下待办。") if len(s.strip()) > 1]
selfcheck = {"one": len(r1), "three": len(r3)}
print("PROBE_JSON=" + json.dumps({
    "n_pairs": len(pairs), "over2": len(over2),
    "rate_over2": (len(over2) / len(pairs)) if pairs else None,
    "median_sents": ns(pairs, "sents"), "median_chars": ns(pairs, "chars"),
    "max_sents": max([p["sents"] for p in pairs], default=None),
    "selfcheck": selfcheck,
    "sample": pairs[:12]}, ensure_ascii=True))   # 容器里 LANG 可能不是 UTF-8 ⇒ 只回 ASCII，中文由本地再解码
'''


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)

    def sh(cmd, timeout=300):
        _i, o, e = c.exec_command(cmd, timeout=timeout)
        return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")

    ps, _ = sh("docker ps --format '{{.Names}}|{{.Ports}}'")
    cname = next((ln.split("|")[0] for ln in ps.splitlines() if "8041" in ln), "")
    if not cname:
        print("🔴 没找到监听 8041 的容器 ⇒ RC=2")
        return 2
    print(f"容器（按端口现认）：{cname}")
    inner_local = Path("E:/AIC智能体迁移包/输出/_scratch/r227_inner_shape_volume.py")
    inner_local.write_text(INNER, encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(inner_local), "/tmp/r227_inner.py")
    sftp.close()
    o, e = sh(f"docker cp /tmp/r227_inner.py {cname}:/tmp/r227_inner.py && "
              f"docker exec {cname} python /tmp/r227_inner.py")
    c.close()
    Path("E:/AIC智能体迁移包/输出/_logs/r227_shape_volume.log").write_text(
        o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((l for l in o.splitlines() if l.startswith("PROBE_JSON=")), "")
    if not line:
        print("🔴 探针没出读数 ⇒ RC=2\n", o[-400:], e[-300:])
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    sc = d["selfcheck"]
    if sc.get("one") != 1 or sc.get("three") != 3:
        print(f"🔴 D3 尺子自证不过（{sc}）⇒ 分布作废 RC=2")
        return 2
    n = d["n_pairs"]
    print(f"D3 ✓ 尺子自证：一句话夹具={sc['one']} 三句夹具={sc['three']}")
    print(f"D1 样本量：形状回合 n_pairs={n}（门槛 ≥10）")
    if n < 10:
        print(f"判读：样本不足（{n} < 10）⇒ RC=3 独立退出码，这份分布不充当读数")
        print("样本示例：" + json.dumps(d["sample"], ensure_ascii=False)[:600])
        return 3
    rate = d["rate_over2"]
    print(f"D2 分布：句数>2 的占比={rate:.2f}（{d['over2']}/{n}）｜句数中位={d['median_sents']} "
          f"字数中位={d['median_chars']}｜最大句数={d['max_sents']}")
    print("样本前 8：" + "；".join(f"#{p['aid']} 句{p['sents']} 字{p['chars']} 问「{p['ut'][:18]}…」"
                                   for p in d["sample"][:8]))
    if rate >= 0.5:
        verdict = "系统性 ⇒ 下一步做 shape 闸门（阈值取自本分布），并配植入"
        rc = 0
    elif rate < 0.2:
        verdict = "偶发 ⇒ 下一步补线上复现样本，不动产品"
        rc = 0
    else:
        verdict = "中间态 ⇒ 两个下一步都要做（补样本 + 起草闸门），不假装已决"
        rc = 0
    print(f"判读：未决 20 定性为{verdict}｜MEASURE_RC={rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
