r"""轮 306：给计数面那五道新判据出「真的会咬人」的证明（植入 ⇒ 各自红名下 ⇒ 按字节还原）。

为什么必须跑这台：这道门的承诺是"新开一条入站路却没人决定它算不算被调用 ⇒ 红"。
没被测过的门等于没有门——本项目已经犯过多次"长绿的装饰"（见记忆 [[feedback-measure-before-gate]]）。

形状规矩（都是踩过的坑）：
  · 植入前先断言锚点在文件里**恰好出现 1 次**（0 次＝锚点漂了，2 次＝会改到别人身上）；
  · 每枚植入必须拆掉**唯一那道防线**，改在冗余防线上等于没改（等价改写那枚就该不红，作对照）；
  · 判定用 `rc≠0 且失败数≥1` 两条一起看（只看 rc 会把"采集期就崩"读成"植入开火"）；
  · 还原用植入前保存的**原始字节**写回，不"再插一遍"；还原后比 sha **且** mtime_ns；
  · 每枚植入后清掉被测模块的 `.pyc`（(mtime,size) 相同的改写会蒙过缓存，轮 215 实测）。
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", "code", "yanban"))
PY = os.path.join(REPO, ".venv", "Scripts", "python.exe")

# (编号, 文件, 锚点, 改成, 该红的用例 -k 表达式)
PLANTS = [
    ("I1 群组邀约不再登记进计数面", "literature_partner.py",
     'mark_counted(PARTNER_NAME, "/group/rpc")\n', "",
     "test_every_inbound_route_is_either_counted_or_declared"),
    ("I2 邀约落账调用整个去掉", "literature_partner.py",
     '        await note_access(access_emitter, callee_aic=PARTNER_AIC, callee_name=PARTNER_NAME,\n'
     '                          route="/group/rpc", caller=caller, code=code, raw_len=raw_len,\n'
     '                          duration_ms=int((time.monotonic() - t0) * 1000))\n', "",
     "test_group_invite_writes_one_record_naming_the_inviter"),
    ("I3 MQ 指令落账调用整个去掉", "literature_partner.py",
     '        await note_access(access_emitter, callee_aic=PARTNER_AIC, callee_name=PARTNER_NAME,\n'
     '                          method="mq", route="mq:group", caller=command.senderId or "unknown",\n'
     '                          code=code, raw_len=raw_len, duration_ms=int((time.monotonic() - t0) * 1000))\n', "",
     "test_mq_task_command_writes_one_record"),
    ("I4 缺 taskId 时不补（放行 None）", "partner_base.py",
     '        if not command.taskId:\n            command.taskId = "task-" + str(uuid.uuid4())\n',
     '        if False:\n            command.taskId = "task-" + str(uuid.uuid4())\n',
     "test_start_without_task_id_answers_and_counts_instead_of_crashing"),
    ("I5 内部异常又穿回崩栈", "partner_base.py",
     '            resp = RpcResponse(id=None, error=JSONRPCError(\n'
     '                code=-32603, message="Internal error", data=str(exc)[:300]))\n'
     '            code = status_from_rpc_response(resp)\n',
     '            raise\n',
     "test_internal_failure_returns_jsonrpc_error_not_a_crash"),
    ("E1 等价改写（括号/写法变、语义不变）应当不红", "partner_base.py",
     '            caller=AccessParticipant(aic=caller, serviceName=caller),',
     '            caller=AccessParticipant(aic=(caller), serviceName=(caller)),',
     "test_one_inbound_call_writes_exactly_one_access_record or test_internal_failure_returns_jsonrpc_error_not_a_crash"),
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def run_plant(label, fname, anchor, repl, kexpr) -> tuple[bool, str]:
    path = os.path.join(REPO, fname)
    with open(path, "rb") as fh:
        original = fh.read()
    text = original.decode("utf-8")
    # 🔴 行尾：这两颗文件是 CRLF，锚点里带 \\n 的话逐字符匹配必然 0 次命中
    #    （第一版就是这么"没植入却报成结论无效"的——别把行尾差读成锚点漂）。
    nl = "\r\n" if "\r\n" in text else "\n"
    anchor = anchor.replace("\n", nl)
    repl = repl.replace("\n", nl)
    n = text.count(anchor)
    if n != 1:
        return False, f"锚点在 {fname} 出现 {n} 次（要求恰好 1 次）⇒ 这枚没植入，结论无效"
    st = os.stat(path)
    with open(path, "wb") as fh:
        fh.write(text.replace(anchor, repl, 1).encode("utf-8"))
    for d, _, files in os.walk(REPO):
        for f in files:
            if f.endswith(".pyc") and f.startswith(os.path.splitext(fname)[0]):
                os.remove(os.path.join(d, f))
    cmd = [PY, "-m", "pytest", "-q", "tests2/test_counting_surface.py", "tests2/test_amp_access_audit.py",
           "-k", kexpr, "-p", "no:cacheprovider"]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = (p.stdout or "") + (p.stderr or "")
    m = re.search(r"(\d+) (?:failed|error)", tail)
    nfail = int(m.group(1)) if m else 0
    collected = re.search(r"collected (\d+)", tail)
    detail = "rc=%s 失败/错误=%s 采集=%s" % (p.returncode, nfail,
                                          collected.group(1) if collected else "?")
    with open(path, "wb") as fh:
        fh.write(original)
    st2 = os.stat(path)
    back = sha(open(path, "rb").read()) == sha(original)
    is_equiv = label.startswith("E")
    ok = (nfail == 0 and p.returncode == 0) if is_equiv else (p.returncode != 0 and nfail >= 1)
    verdict = ("未红（符合等价改写预期）" if ok else "红了（等价改写不该红）") if is_equiv \
        else ("开火" if ok else "没开火")
    return ok, "%s｜还原 sha=%s｜mtime_ns 变过=%s ⇒ %s" % (
        detail, back, st.st_mtime_ns != st2.st_mtime_ns, verdict)


def main() -> int:
    if not os.path.exists(PY):
        print("🔴 找不到被测解释器 %s ⇒ PLANT_RC=2（仪器没连上被测物）" % PY)
        return 2
    # 起跑前把每颗被测文件的字节钉住：还原自证比的是**这一份**，不是 git HEAD
    # （本轮文件本来就带着未提交的新改动，比 HEAD 会把正常现场读成"没还原"）。
    pinned = {f: open(os.path.join(REPO, f), "rb").read()
              for f in sorted({p[1] for p in PLANTS})}
    bad = []
    for label, fname, anchor, repl, kexpr in PLANTS:
        ok, why = run_plant(label, fname, anchor, repl, kexpr)
        print("%-46s %s" % (label, why), flush=True)
        if not ok:
            bad.append(label)
    for fname, blob in pinned.items():
        now = open(os.path.join(REPO, fname), "rb").read()
        if now != blob:
            print("🔴 %s 还原后与起跑前不等（起跑 sha=%s／现在 sha=%s）" % (fname, sha(blob), sha(now)))
            bad.append(fname + " 未还原")
        else:
            print("还原自证｜%s 与起跑前逐字节相等（sha=%s）" % (fname, sha(now)))
    if bad:
        print("判读｜🔴 有 %d 项不达预期：%s ⇒ PLANT_RC=1" % (len(bad), "；".join(bad)))
        return 1
    print("判读｜✅ %d 枚植入各自红名下、等价改写不红、两颗文件逐字节还原 ⇒ PLANT_RC=0"
          % len([p for p in PLANTS if not p[0].startswith("E")]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
