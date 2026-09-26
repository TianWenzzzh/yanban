"""轮 150 落档：容器里跑两场（正常 + argv 植入）取真读数 → 证据 g147 → freeze_instruments 从容器 /tmp 取字节冻 25n
→ PINNED 登记 → 阻塞段加 #26 这条已定性的负结果 → clock + 日志。

为什么仪器字节必须从容器取（第四次同一课）：工作副本在跑完之后又改过，复制过去等于钉一份从没跑过的代码。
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
SNAP = "measure-20260925n"
PROBE = "probe_online_user_msgs.py"
POOLS = ["g132_external_questions_pool.json", "g98_cite_pool.json", "g114_question_pool_full70.json"]

BLOCK_ANCHOR = "  口径注意：普查走的是规则通道（`LLM_MOCK=1`），所以 topic 那一维是**下界**不是产品实判。"
BLOCK_NEW = BLOCK_ANCHOR + """
- #26 换掉自家提问（轮 150 定性，`g147`）：**线上库里没有一条外部中文料**——容器内只读数（mode=ro、
  零模型调用）1223 条 `role='user'` 消息，逐字比对三份自家池命中 **1223/1223**，未知来源 **0** 条
  （分类器两条分支各配植入：库里那条必须命中 S、给它尾巴加 11 字必须落 U，实测都过）。
  ⇒ 产品自己的日志不能当 #26 的来源，外部中文料只能走公网；这是**有效负结果**，不是"没测"。"""

LOG_NEW = """## 轮 150（2026-09-25 10:4x–11:0x）：#26 的来源问题先量清一件事——线上库里 1223 条用户消息全是自家造的

轮 149 把 #25 的堵点定成"要先有外部中文料"。动手爬公网之前，先量一条更便宜的假设：
**产品自己的日志里是不是已经有真实用户的中文原话**（若有，它就是最合法的 #26 料源：真实分布、逐字可得、
不用 scraping）。容器内只读盘点（`mode=ro`、零模型调用、零落库）：`messages.role='user'` 共 1223 条，
按"逐字命中哪份池子"机械分三类——外部英语池 g132 命中 **0** 条、自家池（g98 手工情景 + g114 线上盘点）
命中 **1223** 条、两份都不命中的未知来源 **0** 条。⇒ 假设否证：**线上库里一条外部料都没有**，
#26 只能走公网来源。这条负结果本身有价值：它把"我们收过真实用户"这句默认假设划掉了。

两处方法论账，都记在这轮：
1. 🔴 **E 侧 0 命中不是仪器坏，是我把预期读数写成了硬门槛**。第一版要求"E/S 两侧各至少命中一条"，
   于是 RC=2 停手——可 g132 那批英语提问从没走过线上对话路径（轮 144 只喂纯函数 `extract_update`，
   没有落 messages），库里本来就不该有它。改成：分类器两条分支各配**植入**用例（库里那条必须命中 S；
   给它尾巴加 11 个字符必须落 U），E=0 降级为读数。
2. 🔴 **容器侧的植入开关只能用 argv，不能用本地环境变量**。第一场用 `PROBE_PLANT_TRIP=1` 点雷，
   结果 `httpx post 触发=0`、照样 RC=0——`run_cloud_probe` 是把脚本送进 `docker exec` 执行的，
   本地 shell 的变量根本不会跟进去。这不是"雷没响"，是**我那条负控压根没落进被测进程真正读到的状态**；
   换成 `--plant-trip` 参数后触发=1、红在 Z 行、RC=2。

自证：DB 的 mtime+size 取在任何查询之前、跑完再取一次，逐位相同；`LLM_MOCK` 由仪器自己设为 1
（容器里默认是关的，线上要真调用）。仪器字节从容器 /tmp 取回冻进 `measure-20260925n`。
本轮零产品代码改动 ⇒ 不需要部署；G1 338 passed / 5 deselected / RC=0（零用例增减）。
"""

CLOCK_NEW = (
    "轮 150（2026-09-25 10:4x–11:0x，🔴 **#26 的第一条假设被否证：线上库里一条外部料都没有**："
    "容器内只读盘点 1223 条 `role='user'` 消息，逐字比对 g132 外部英语池命中 0、自家池（g98+g114）命中 "
    "1223、未知来源 0 ⇒ 产品日志不能当 #26 的料源，只能走公网（有效负结果）。"
    "两处方法账：① E 侧 0 命中被我误写成硬门槛，导致一次 RC=2——真相是 g132 从没走过线上落库路径，"
    "判据改成分类器两条分支各配植入（那条真消息必须命中 S、尾巴加 11 字必须落 U）；"
    "② 🔴 容器侧植入只认 argv：用本地环境变量 `PROBE_PLANT_TRIP=1` 点雷时触发=0 且照样 RC=0，"
    "那是假绿——`run_cloud_probe` 走 `docker exec`，本地变量不跟进；换 `--plant-trip` 后触发=1、RC=2。"
    "零模型调用（仪器自己设 LLM_MOCK=1，容器默认关）＋DB mtime/size 前后逐位相同；"
    "证据 `g147_online_user_msgs_census_online.txt`，仪器从容器 /tmp 取字节冻进 `measure-20260925n`；"
    "本轮零产品代码改动 ⇒ 不需要部署，G1 338 passed / 5 deselected / RC=0）"
)

NOTES = f"""轮 150 的线上库只读盘点：`messages.role='user'` 逐字比对三份池子，量「库里有没有不是我们造的用户原话」。

读数：1223 条 user 消息，外部英语池命中 0、自家池命中 1223、未知来源 0 ⇒ #26 不能从产品日志取料。
自证：mode=ro、零模型调用（仪器自己设 LLM_MOCK=1）、DB mtime+size 跑前跑后逐位相同；
植入 `--plant-trip` 主动撞 httpx 雷 ⇒ 触发 1、红在 Z 行、RC=2。
"""


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def crlf(path: pathlib.Path, text: str) -> bytes:
    nl = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    return text.replace("\r\n", "\n").replace("\n", nl).encode("utf-8")


def cloud(extra_args: list[str], label: str, expect: tuple[int, ...]) -> tuple[int, str]:
    cmd = ["uv", "run", "--no-project", "--python", "3.12", "--with", "paramiko",
           "python", str(SCR / "run_cloud_probe.py"), str(SCR / PROBE)]
    cmd += [str(EVD / n) for n in POOLS]
    cmd += extra_args
    env = {**os.environ, "PYTHONUTF8": "1", "MSYS_NO_PATHCONV": "1"}
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       cwd=str(MIG), env=env, timeout=900)
    out = "\n".join(ln for ln in (r.stdout or "").replace("\r\n", "\n").split("\n")
                    if not ln.startswith("上传 "))
    if r.returncode not in expect:
        raise SystemExit(f"判读：{label} RC={r.returncode} 不在 {expect} ⇒ 停手（RC=2）")
    if "判读：" not in out:
        raise SystemExit(f"判读：{label} 没有判定行 ⇒ 读数不作数（RC=2）")
    print(f"  {label}：RC={r.returncode}")
    return r.returncode, out


def main() -> int:
    rc_n, out_n = cloud([], "① 正常场（容器只读盘点）", (0,))
    rc_p, out_p = cloud(["--plant-trip"], "② 植入：argv 点雷", (2,))
    if "Z 零网络自证：httpx post 触发=1" not in out_p:
        raise SystemExit("判读：植入场没让雷响 ⇒ 那条负控没落地，不落档（RC=2）")
    if "触发=0" not in out_n:
        raise SystemExit("判读：正常场没印「触发=0」⇒ 自证行缺失（RC=2）")

    head = ("# 轮 150：线上库里有没有**不是我们造的**中文用户原话（容器内 mode=ro、零模型调用、零落库）\n"
            "# 命令：cd 迁移包根 && MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --python 3.12 "
            "--with paramiko \\\n"
            "#         python 输出/scripts/run_cloud_probe.py 输出/scripts/probe_online_user_msgs.py "
            "<g132> <g98> <g114> 的绝对路径\n"
            "#   第二段＝同一条命令再加 `--plant-trip`（容器侧植入只认 argv：本地环境变量不会跟进 docker exec）\n"
            "# （run_cloud_probe 自己打印的「上传 …」行不属于读数，已剥掉）\n")
    ev = EVD / "g147_online_user_msgs_census_online.txt"
    ev.write_bytes((head + f"\n===== ① 正常场（RC={rc_n}）=====\n{out_n}"
                    + f"\n===== ② 植入：argv 点雷（RC={rc_p}）=====\n{out_p}").encode("utf-8"))
    print(f"证据落盘 {ev.name}｜{ev.stat().st_size} bytes")

    notes = SCR / "_r150_notes.txt"
    notes.write_bytes(NOTES.encode("utf-8"))
    fcmd = ["uv", "run", "--no-project", "--python", "3.12", "--with", "paramiko", "python",
            str(SCR / "freeze_instruments.py"), "--name", PROBE, "--snap", SNAP,
            "--evidence", f"docs/evidence/{ev.name}", "--notes", str(notes)]
    fr = subprocess.run(fcmd, capture_output=True, text=True, encoding="utf-8",
                        cwd=str(MIG), env={**os.environ, "PYTHONUTF8": "1"}, timeout=600)
    print((fr.stdout or "").replace("\r\n", "\n")[-800:])
    if fr.returncode:
        raise SystemExit(f"判读：冻结脚本 RC={fr.returncode} ⇒ 不落 PINNED（RC=2）")
    frozen = REPO / "tools" / "snapshots" / SNAP / PROBE
    digest = sha(frozen)
    if digest != sha(SCR / PROBE):
        print("判读：容器取回的字节与工作副本不同 ⇒ 以容器份为准，PINNED 钉那份（下面这行是差异）")

    raw = TEST.read_bytes()
    if f'"measure-20260925n"'.encode() in raw:
        print("PINNED：25n 已登记，跳过")
    else:
        key = b'"measure-20260925m": {'
        if raw.count(key) != 1:
            raise SystemExit("判读：PINNED 锚 key 不是恰好 1 次 ⇒ 停手（RC=2）")
        cut = raw.index(b"}", raw.index(key))
        tail = raw.index(b"\n}", cut)
        block = crlf(TEST, '    # 25n = 轮 150 的线上库只读盘点，字节从容器 /tmp 取回（跑完之后工作副本又改过就是事故）。\n'
                          '    "measure-20260925n": {\n'
                          f'        "{PROBE}":\n            "{digest}",\n'
                          '    },\n')
        TEST.write_bytes(raw[:tail + 1] + block + raw[tail + 1:])
        if digest not in TEST.read_bytes().decode("utf-8"):
            raise SystemExit("判读：PINNED 写入后 sha 不在文件里 ⇒ 停手（RC=2）")
        print(f"PINNED：25n 已登记（sha={digest[:16]}… 由磁盘现算）")

    rt = RT.read_bytes()
    if "#26 换掉自家提问（轮 150 定性" in rt.decode("utf-8"):
        print("阻塞段：#26 已在，跳过")
    elif rt.count(BLOCK_ANCHOR.encode("utf-8")) != 1:
        raise SystemExit(f"判读：阻塞段锚点 {rt.count(BLOCK_ANCHOR.encode('utf-8'))} 次 ⇒ 停手（RC=2）")
    else:
        RT.write_bytes(rt.replace(BLOCK_ANCHOR.encode("utf-8"), BLOCK_NEW.encode("utf-8"), 1))
        print("阻塞段：#26 的负结果已落进 RUNTIME_STATE")

    raw_l = LOG.read_bytes()
    if "## 轮 150" in raw_l.decode("utf-8"):
        print("ITERATION_LOG：轮 150 已在，跳过")
    else:
        LOG.write_bytes(raw_l + crlf(LOG, "\n" + LOG_NEW))
        print("ITERATION_LOG：轮 150 条目已追加")

    anchor = "clock: 轮 149（".encode("utf-8")
    rt = RT.read_bytes()
    if "clock: 轮 150（".encode("utf-8") in rt:
        print("clock：已是轮 150，跳过")
    elif rt.count(anchor) != 1:
        raise SystemExit(f"判读：clock 锚点 {rt.count(anchor)} 次 ⇒ 停手（RC=2）")
    else:
        RT.write_bytes(rt.replace(anchor, ("clock: " + CLOCK_NEW + "旧一轮 clock: 轮 149（").encode("utf-8"), 1))
        after = RT.read_bytes()
        if "clock: 轮 150（".encode("utf-8") not in after or after.count(anchor) != 1:
            raise SystemExit("判读：clock 自检不过 ⇒ 停手（RC=2）")
        print("clock：已推进到轮 150")
    notes.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
