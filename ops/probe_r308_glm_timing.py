r"""轮 308：量 `_glm_review`（综述框架那颗 GLM 调用）的**真实耗时**，为 CAPABILITY_BUDGET_S 定档。

为什么现在要量：轮 307 把能力预算写死成 20 秒（为压在 SDK 客户端那个 30 秒写死超时之下，B4 那条门
钉的就是这件事），但**当时没量过 GLM 自己要多久**。今天一发真调用就撞上
「综述框架生成未在 20 秒预算内完成」⇒ 服务端答 failed。预算定低了等于把这条能力判成常败，
定高了又顶穿调用方的 30 秒——两头的错都得先有数才能分。

形状：把测量件 sftp 到宿主 `/tmp` → `docker cp` 进容器 `/tmp` → `docker exec python3` 跑它。
🔴 不在命令行里塞脚本（引号与 GBK 双坑），也不在仪器里复刻 prompt/max_tokens——
**直接 import 产品模块调它自己的 `_glm_review`**，量的就是线上那条路径（含产品自己的 httpx timeout=60）。

判线（跑前写死）：
  M1 打印容器里现读的 GLM_MODEL 与 `max_tokens`（只印这两个，🔴 绝不印 key）。
  M2 连打 N 次（`YANBAN_GLM_SAMPLES`，默认 3），逐次印 秒数／成功与否／产物字数。
  M3 印 min/median/max，判档留给读数的下一轮（这台不下产品结论）。
退出码：0＝N 次全成功｜3＝有任何一次抛异常（连不通别记成"慢"）｜2＝通道或仪器不成立。
零改动：只在容器里发推理请求并计时；不写 /app、不重启、不改代码；临时件只落 /tmp。
"""
from __future__ import annotations

import base64
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
CONTAINER = "yanban-literature-1"

# 走 base64 落到容器 /tmp，避免中文与引号经 shell 时被 GBK 弄乱
SNIPPET = '''
import asyncio, os, re, sys, time
sys.path.insert(0, "/app")
import httpx, literature_partner as lp  # noqa: F401  (httpx 只为确认容器里确实装着它)
src = open("/app/literature_partner.py", encoding="utf-8").read()
mt = re.findall(r'"max_tokens":\\s*(\\d+)', src)[:3]
to = re.findall(r"AsyncClient\\(timeout=(\\d+)", src)[:3]
print("M1|model=%s|max_tokens=%s|httpx_timeout=%s" % (lp.GLM_MODEL, mt, to))
n = int(os.environ.get("YANBAN_GLM_SAMPLES", "3"))
ts, ok = [], 0
for i in range(n):
    t0 = time.time()
    try:
        txt = asyncio.run(lp._glm_review("多智能体协作与文献综述自动化", "学位论文相关工作章节"))
        st, chars = "ok", len(txt or "")
        ok += 1
    except Exception as e:
        st, chars = type(e).__name__, 0
    el = time.time() - t0
    ts.append(el)
    print("M2|sample=%d %.2fs %s chars=%d" % (i + 1, el, st, chars))
s = sorted(ts)
print("M3|min=%.2f median=%.2f max=%.2f n=%d ok=%d" % (s[0], s[len(s) // 2], s[-1], n, ok))
print("GLM_TIMING_RC=%s" % (0 if ok == n else 3))
'''.strip("\n")


def main() -> int:
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    print("M0｜目标机现读：" + ds.target(), flush=True)
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        print("M0|🔴 SSH 通道不可用 %r ⇒ GLM_TIMING_RC=2" % (e,), flush=True)
        return 2

    def r(cmd, to=480):
        _, o, er = conn.exec_command(cmd, timeout=to)
        return (o.channel.recv_exit_status(), o.read().decode("utf-8", "replace"),
                er.read().decode("utf-8", "replace"))

    b64 = base64.b64encode(SNIPPET.encode("utf-8")).decode("ascii")
    rc1, _, e1 = r("printf '%%s' '%s' | base64 -d > /tmp/r308_glm_timing.py "
                   "&& docker cp /tmp/r308_glm_timing.py %s:/tmp/r308_glm_timing.py" % (b64, CONTAINER))
    if rc1 != 0:
        print("M1|🔴 测量件没落进容器 rc=%s err=%s ⇒ GLM_TIMING_RC=2" % (rc1, e1[:200]), flush=True)
        return 2
    rc2, out2, err2 = r("docker exec -e YANBAN_GLM_SAMPLES=%s -e PYTHONUTF8=1 %s python3 /tmp/r308_glm_timing.py"
                        % (os.environ.get("YANBAN_GLM_SAMPLES", "3"), CONTAINER))
    for line in (out2 or "").strip().splitlines():
        print(line, flush=True)
    if (err2 or "").strip():
        print("STDERR|" + err2.strip()[:300], flush=True)
    if "GLM_TIMING_RC=" not in (out2 or ""):
        print("判读｜🔴 没读到判定行（容器 rc=%s）⇒ GLM_TIMING_RC=2（仪器坏了，别记成产品慢）" % rc2, flush=True)
        return 2
    code = 0 if "GLM_TIMING_RC=0" in out2 else 3
    r("rm -f /tmp/r308_glm_timing.py; docker exec %s rm -f /tmp/r308_glm_timing.py" % CONTAINER)
    print("判读｜容器 rc=%s｜临时件已清 ⇒ 见上面 GLM_TIMING_RC 那行" % rc2, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
