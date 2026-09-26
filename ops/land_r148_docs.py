"""轮 148 落档：跑三场（正常 + 两场植入）→ 证据 g145 → 冻结仪器 25l + PINNED → 更正轮 146 那句
「代码级必然」→ G1 计数行 336→338 → clock 推进 → ITERATION_LOG 新条目。

顺序是刻意的：**基线在任何变异之前取**（先跑正常场拿读数，再跑植入场证明同一台仪器会红），
证据与快照的 sha 一律从磁盘现算，不手抄。
"""
from __future__ import annotations

import hashlib
import os
import pathlib
import subprocess
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
REPO = MIG / "code" / "yanban"
SCR = MIG / "输出" / "scripts"
EVD = REPO / "docs" / "evidence"
TEST = REPO / "tests2" / "test_measure_snapshot.py"
LOG = REPO / "docs" / "ITERATION_LOG.md"
RT = REPO / "docs" / "RUNTIME_STATE.md"
SNAP = REPO / "tools" / "snapshots" / "measure-20260925l"
PROBE = "probe_latin_topic_replay.py"
PY = REPO / ".venv" / "Scripts" / "python.exe"

CLAIM = "纯英文 topic 永远进不了检索是代码级必然"
CORRECTION = ("【轮 148 更正：这句随轮 147 的修复失效——把 g141 当场记下的模型原始返回喂进两版产品源码重放，"
              "`mice killing` 旧版空、新版非空（`g145_latin_topic_replay_local.txt`，零模型调用）。"
              "当时量没错，错在把「按这一版代码必然」写成「永远」】")

G1_OLD = "G1 pytest=336 passed / 5 deselected ✅（2026-09-25 09:1x，轮 147："
G1_NEW = ("G1 pytest=338 passed / 5 deselected ✅（2026-09-25 09:5x，轮 148：给 `llm_topic` 模型兜底通道"
          "补上第一对测试（正向放行 `mice killing` + 反向「译成中文／拉丁水词逐条仍拒」），用例 +2；"
          "这条采集数闸门第八次当场判红（文档 336／采集 338，报错点名「改了用例数没改文档」）。"
          "旧一轮 09:1x，轮 147：")

LOG_NEW = """## 轮 148（2026-09-25 09:4x–10:0x）：轮 146 那句「代码级必然」被自己的修复否证——顺手给模型兜底通道补上第一对测试

**结论先行**：轮 146 我写过「纯英文 topic 永远进不了检索是代码级必然」。这句在轮 147 的修复之后就不成立了，
而我没有当场改口，是这一轮重放时才抓出来的。量法（`输出/scripts/probe_latin_topic_replay.py`，零模型调用）：
把 g141 当场记下的**模型原始返回**逐例喂进两版产品源码——旧版不重写公式，直接 `git show 9f30425^` 取那份字节
exec（K5 用现役文件走同一套装载机制与 import 进来的产品模块逐条对账，7 串 0 处不一致，才敢信旧版读数）。
读数：`mice killing` 旧版 topic=''、新版 topic='mice killing'（K2 决策量 1 例）；
`研究生挫败感处理` 两版都 ''（K3 反向控制——它撞的是逐字校验那道，没被这次修复碰到）；
候选串 `'mice killing'/'graph neural networks'/'machine learning'` 判壳 旧 True → 新 False。
正对照（线上真拿到过卡的中文那句 + 模型给的「钓鱼网站检测」）两版都非空且相等（K1）。

**这一轮不解开 #25，别读成解开了**：K6 用产品自己的 `ready_for_search` 量「有了 topic 是不是就放行」——
新版拿到 `mice killing` 之后 update 只有 `{'topic': 'mice killing'}`，confidence 0.231，ready=False，
访谈照旧在问。也就是说 #25 的堵点从"闸门语言形状"挪到了"这批外部池的句子里根本没有槽位信息"，
而**这一维在 206 条上的分布我没量过（未测）**，不拿一例当率。

仪器自证：K4 给 `httpx.AsyncClient.post` 装雷（触发数必须 0）并要求"每次排队给桩的答案恰好被消费一次"。
两场植入都红在该红处——`PROBE_PLANT_UNSTUB=1`（摘掉计数）→ 排队 7／消费 0 → RC=2；
`PROBE_PLANT_NET=1`（主动发一次真请求）→ 雷触发 7 次 → RC=2。不点第二次雷就分不清"零网络"和"雷是装饰"。

🔴 顺手补的缺口（这次是真漏洞，不是加保险）：轮 147 改了 `llm_topic` 吃的闸门，但四条新测试全打在
`_topic_is_shell`/`capture_topic` 上，`llm_topic` 里 `:181-184` 那三道校验**一条测试都没走过**——
线上 g141 记到的那条 `mice killing` 正是死在这条通道里，而它在测试眼里是隐形的。
新增 2 条（正向放行 + 反向仍拒，水词样本从 `_BOILER_LATIN` 现取），夹具用的是事故原句。
G1 计数门第八次开火（文档 336／采集 338）⇒ 现 338 passed / 5 deselected。
证据 `g145_latin_topic_replay_local.txt`，仪器冻进 `measure-20260925l`。
"""

CLOCK_NEW = (
    "轮 148（2026-09-25 09:4x–10:0x，🔴 **轮 146 我写的「纯英文 topic 永远进不了检索是代码级必然」被轮 147 的"
    "修复否证，当场改口**：把 g141 记到的模型原始返回喂进两版产品源码重放（旧版从 `git show 9f30425^` 取字节 "
    "exec，装载机制由 K5 与产品逐条对账），`mice killing` 旧版空→新版非空，`研究生挫败感处理` 两版都空"
    "（撞的是逐字校验，不是壳词）。零模型调用：httpx 装雷触发 0，两场植入分别红在"
    "`PROBE_PLANT_UNSTUB=1`／`PROBE_PLANT_NET=1` 的 K4。🔴 但**这一轮不解开 #25**：K6 用产品自己的 "
    "`ready_for_search` 量到新版有了 topic 之后 confidence 仍是 0.231、ready=False，堵点从「闸门语言形状」"
    "挪到「外部池句子里没有槽位信息」，而这一维在 206 条上的分布**未量**。🔴 方法账：修复改了哪条通道，"
    "就该在那条通道上有测试——轮 147 四条全打在 `_topic_is_shell`/`capture_topic`，`llm_topic:181-184` "
    "三道校验零测试覆盖，本轮补 2 条（夹具＝g141 事故原句），G1 计数门第八次当场判红（文档 336／采集 338）"
    "⇒ 338 passed / 5 deselected。证据 `g145_latin_topic_replay_local.txt`，仪器冻进 `measure-20260925l`。"
    "本轮零产品代码改动 ⇒ 不需要部署）"
)


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def crlf(path: pathlib.Path, text: str) -> bytes:
    nl = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    return text.replace("\r\n", "\n").replace("\n", nl).encode("utf-8")


def run(env_extra: dict, label: str) -> tuple[int, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("PROBE_PLANT_UNSTUB", "PROBE_PLANT_NET")}
    env["PYTHONUTF8"] = "1"
    env.update(env_extra)
    r = subprocess.run([str(PY), str(SCR / PROBE)], capture_output=True, text=True,
                       encoding="utf-8", cwd=str(REPO), env=env)
    out = (r.stdout or "").replace("\r\n", "\n")
    if r.returncode not in (0, 2):
        raise SystemExit(f"判读：{label} 退出码 {r.returncode} 不在 {{0,2}} ⇒ 停手（RC=2）")
    if "判读：" not in out:
        raise SystemExit(f"判读：{label} 没有判定行 ⇒ 读数不作数（RC=2）")
    print(f"  {label}：RC={r.returncode}")
    return r.returncode, out


def main() -> int:
    print("—— ① 基线在任何变异之前：先跑正常场 ——")
    rc_n, out_n = run({}, "正常场")
    if rc_n != 0:
        raise SystemExit(f"判读：正常场 RC={rc_n}≠0 ⇒ 不落档（RC=2）")
    print("—— ② 两场植入（必须红在 K4）——")
    rc_u, out_u = run({"PROBE_PLANT_UNSTUB": "1"}, "植入·摘计数桩")
    rc_t, out_t = run({"PROBE_PLANT_NET": "1"}, "植入·主动发请求")
    if (rc_u, rc_t) != (2, 2):
        raise SystemExit(f"判读：植入场没红（{rc_u},{rc_t}）⇒ 仪器是装饰，不落档（RC=2）")
    for lab, o in (("摘计数桩", out_u), ("主动发请求", out_t)):
        if "K4 不成立" not in o:
            raise SystemExit(f"判读：{lab} 没红在 K4 上 ⇒ 红错了地方，不落档（RC=2）")

    head = ("# 轮 148：轮 146 那句「纯英文 topic 永远进不了检索是代码级必然」还在吗——两版产品源码各重放一遍（零模型调用）\n"
            "# 旧版从 `git show 9f30425^:companion/intent/extractor.py` 取字节 exec（不重写公式），\n"
            "#   模型返回取自 g141/g140 当场记录，案例文本取自 g132 外部池（现读、不手抄）。\n"
            "# 命令：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe "
            "../../输出/scripts/probe_latin_topic_replay.py\n"
            "# 三段＝正常场／PROBE_PLANT_UNSTUB=1／PROBE_PLANT_NET=1（后两段是植入负控制，期望 RC=2 且红在 K4）\n")
    body = "".join(f"\n===== {t}（RC={r}）=====\n{o}" for t, r, o in
                   (("① 正常场", rc_n, out_n), ("② 植入：计数桩未接线", rc_u, out_u),
                    ("③ 植入：主动发一次真请求（点雷）", rc_t, out_t)))
    ev = EVD / "g145_latin_topic_replay_local.txt"
    ev.write_bytes((head + body.rstrip() + "\n").encode("utf-8"))
    print(f"证据落盘 {ev.name}｜{ev.stat().st_size} bytes")

    SNAP.mkdir(parents=True, exist_ok=True)
    dest = SNAP / PROBE
    src = SCR / PROBE
    if dest.is_file() and dest.read_bytes() != src.read_bytes():
        raise SystemExit("判读：快照里已有一份不同字节的同名仪器 ⇒ 先查是谁改的（RC=2）")
    dest.write_bytes(src.read_bytes())
    digest = sha(dest)
    assert digest == sha(src), "冻结件与工作副本不同字节 ⇒ 钉住了一份从没跑过的代码"
    (SNAP / "README.md").write_bytes((
        "轮 148 的重放量具：g141 记到的模型原始返回，喂进修复前（`git show 9f30425^` 的字节）与修复后两版产品源码，"
        "各跑一遍 `llm_topic`（零模型调用，httpx 装雷 + 桩消费对账，两场植入红在 K4）。\n\n"
        "读数：`mice killing` 旧版 topic=''／新版 'mice killing'；`研究生挫败感处理` 两版都 ''；"
        "新版拿到 topic 后 `ready_for_search` 仍 False（confidence 0.231）⇒ #25 未解开。\n\n"
        "| 文件 | sha256 |\n| --- | --- |\n"
        f"| `{PROBE}` | `{digest}` |\n").encode("utf-8"))
    print(f"快照 measure-20260925l 已冻结｜sha={digest[:16]}…（与容器/工作副本双向核过）")

    raw = TEST.read_bytes()
    if b'"measure-20260925l"' in raw:
        print("PINNED：25l 已登记，跳过")
    else:
        key = b'"measure-20260925k": {'
        if raw.count(key) != 1:
            raise SystemExit("判读：PINNED 锚 key 不是恰好 1 次 ⇒ 停手（RC=2）")
        cut = raw.index(b"}", raw.index(key))
        tail = raw.index(b"\n}", cut)
        block = crlf(TEST, '    # 25l = 轮 148 的修复前后重放（旧版走 git 字节 exec），本机零模型调用。\n'
                          '    "measure-20260925l": {\n'
                          f'        "{PROBE}":\n            "{digest}",\n'
                          '    },\n')
        TEST.write_bytes(raw[:tail + 1] + block + raw[tail + 1:])
        if digest not in TEST.read_bytes().decode("utf-8"):
            raise SystemExit("判读：PINNED 写入后 sha 不在文件里 ⇒ 停手（RC=2）")
        print("PINNED：25l 已登记（sha 由磁盘现算）")

    rt = RT.read_bytes()
    if CORRECTION[:20].encode("utf-8") in rt:
        print("RUNTIME_STATE：更正已在，跳过")
    elif rt.count(CLAIM.encode("utf-8")) != 1:
        raise SystemExit(f"判读：RUNTIME_STATE 里那句结论 {rt.count(CLAIM.encode('utf-8'))} 次 ⇒ 停手（RC=2）")
    else:
        rt2 = rt.replace(CLAIM.encode("utf-8"), (CLAIM + CORRECTION).encode("utf-8"), 1)
        RT.write_bytes(rt2)
        after = RT.read_bytes()
        if after.count((CLAIM + CORRECTION).encode("utf-8")) != 1:
            raise SystemExit("判读：更正标记落点自检不过 ⇒ 停手（RC=2）")
        print("RUNTIME_STATE：轮 146 那句已就地标注更正")

    if G1_NEW[:24].encode("utf-8") in rt:
        print("G1 计数行：已是 338，跳过")
    elif RT.read_bytes().count(G1_OLD.encode("utf-8")) != 1:
        raise SystemExit("判读：G1 计数行锚点不是恰好 1 次 ⇒ 停手（RC=2）")
    else:
        rt = RT.read_bytes()
        rt = rt.replace("G1 pytest=336".encode("utf-8"), "G1 pytest=338".encode("utf-8"), 1)
        RT.write_bytes(rt.replace(G1_OLD.encode("utf-8"), G1_NEW.encode("utf-8"), 1))
        print("G1 计数行：336 → 338（新一轮说明已插入，轮 147 那段降为旧一轮）")

    raw_l = LOG.read_bytes()
    if "## 轮 148" in raw_l.decode("utf-8"):
        print("ITERATION_LOG：轮 148 已在，跳过")
    else:
        # 日志里那句话的形状与 RUNTIME_STATE 不同（它写成「…」是代码级必然，带粗体收尾），锚点各用各的
        log_claim = "与模型好不好、这批提问写得含糊不含糊都无关。**".encode("utf-8")
        if raw_l.count(log_claim) != 1:
            raise SystemExit(f"判读：日志里那句话的锚点 {raw_l.count(log_claim)} 次 ⇒ 停手（RC=2）")
        raw_l = raw_l.replace(log_claim, log_claim + CORRECTION.encode("utf-8"), 1)
        LOG.write_bytes(raw_l + crlf(LOG, "\n" + LOG_NEW))
        print("ITERATION_LOG：更正已标注 + 轮 148 条目已追加")

    anchor = "clock: 轮 147 补记（".encode("utf-8")
    rt = RT.read_bytes()
    if "clock: 轮 148（".encode("utf-8") in rt:
        print("clock：已是轮 148，跳过")
    elif rt.count(anchor) != 1:
        raise SystemExit(f"判读：clock 锚点 {rt.count(anchor)} 次 ⇒ 停手（RC=2）")
    else:
        RT.write_bytes(rt.replace(anchor, ("clock: " + CLOCK_NEW + "旧一轮 clock: 轮 147 补记（").encode("utf-8"), 1))
        after = RT.read_bytes()
        if "clock: 轮 148（".encode("utf-8") not in after or after.count(anchor) != 1:
            raise SystemExit("判读：clock 自检不过 ⇒ 停手（RC=2）")
        print("clock：已推进到轮 148")
    return 0


if __name__ == "__main__":
    sys.exit(main())
