"""轮 145 落档第 1 步：跑三场（自检 / 正常 / 植入负控制）→ 写证据 → 冻结仪器字节并记 sha。

证据文件的构造方式：正文是**当场捕获的 stdout**，不是我事后敲的字（一次运行同时留下 RC）。
三场的期望在跑前写死；任何一条不满足就整段落空（RC=2），不产出「看起来有证据」的文件。
"""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
ROOT = MIG / "code" / "yanban"
WORK = MIG / "输出" / "scripts" / "probe_wants_results.py"
EVID = ROOT / "docs" / "evidence" / "g139_wants_results_local.txt"
SNAP = ROOT / "tools" / "snapshots" / "measure-20260925f"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run(args: list[str], env_extra: dict | None = None) -> tuple[int, str]:
    import os
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env.update(env_extra or {})
    r = subprocess.run([str(VENV_PY), str(WORK), *args], capture_output=True, text=True,
                       encoding="utf-8", cwd=str(ROOT), env=env, timeout=600)
    return r.returncode, r.stdout.replace("\r\n", "\n")


def main() -> int:
    rc_st, out_st = run(["--selftest"])
    rc_ok, out_ok = run([])
    rc_pl, out_pl = run([], {"PROBE_PLANT_UNWIRE": "1"})
    print(f"三场退出码：selftest={rc_st} 正常={rc_ok} 植入={rc_pl}")

    bad = []
    if rc_st != 0 or "判读：W0 桩与 mock 都自证过" not in out_st:
        bad.append(f"selftest 场：期望 RC=0 且打印自证判定，实得 RC={rc_st}")
    if rc_ok != 3:
        bad.append(f"正常场：期望 RC=3（0 条 < POOL_MIN），实得 RC={rc_ok}")
    if "W0b 一致性" not in out_ok or "⇒ 成立" not in out_ok:
        bad.append("正常场：W0b 没打印或没成立 ⇒ 计数桩没接上，读数不作数")
    if rc_pl != 2 or "W0b 不成立" not in out_pl:
        bad.append(f"植入场（负控制）：期望 RC=2 且红在 W0b，实得 RC={rc_pl}")
    if bad:
        for b in bad:
            print("判读：" + b + " ⇒ 不落盘（RC=2）")
        return 2

    header = (
        "# 轮 145：外部提问池里有多少条**首问就能进检索轮**——本机跑，零模型调用、零网络（这一条现在由 W0/W0b 盯着）\n"
        "# 判定逐字复刻 dialogue_manager.prepare_context：\n"
        "#   still_clarifying = compose_interview_reply(intent) is not None and not wants_results(user_text)\n"
        "# 命令：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe ../../输出/scripts/probe_wants_results.py\n"
        "#   （仪器自己把 LLM_MOCK 设成 1：`extractor.py:227` 的 `capture_topic(text) or llm_topic(text)`\n"
        "#     在不设 mock 时会真发请求，本机实测单次 1.32s、返回空串）\n"
        "#\n"
        "# 🔴 v1 那份读数作废在本文件里更正（同一批 206 条、同一个 0，但口径不同）：\n"
        "#   v1 文件头写着「零模型调用、零网络」，而那一句**没有任何东西盯着**。实测它是假的——\n"
        "#   每条提问都走进 llm_topic 的网络分支（本机 llm.API_KEY 为空 ⇒ 请求发不出去、异常被吞、\n"
        "#   topic 留空），v1 那一场因此发了约 208 次失败的网络尝试、单场耗时从 0.46s 变成分钟级。\n"
        "#   所以 v1 的 0/206 只是「规则通道单独放行几条」，**不是**「产品真实路径（线上 llm_topic 可用）会怎么判」。\n"
        "#   v2 把这句话变成机制：W0 断言 mock 生效、W0b 要求「进入兜底通道的次数 = 规则通道漏掉的条数」，\n"
        "#   并配 PROBE_PLANT_UNWIRE=1 的植入负控制（摘掉计数桩必须红在 W0b）。下方三段是当场捕获的 stdout。\n"
    )
    body = (
        f"\n===== ① 仪器自检（--selftest，RC={rc_st}）=====\n{out_st}"
        f"\n===== ② 正常场（RC={rc_ok}）=====\n{out_ok}"
        f"\n===== ③ 植入负控制 PROBE_PLANT_UNWIRE=1（期望红在 W0b，RC={rc_pl}）=====\n{out_pl}"
    )
    EVID.write_bytes((header + body).encode("utf-8"))
    print(f"证据落盘 {EVID.name}｜{EVID.stat().st_size} bytes")

    raw = WORK.read_bytes()
    SNAP.mkdir(parents=True, exist_ok=True)
    (SNAP / WORK.name).write_bytes(raw)
    if (SNAP / WORK.name).read_bytes() != raw:
        print("判读：冻结落盘字节与工作副本不一致 ⇒ 不写 README（RC=2）")
        return 2
    readme = (
        "轮 145 的 #25 前置量具：外部提问池里有多少条**首问就能进检索轮**（本机跑，零模型调用、零网络，"
        "这一条由 W0/W0b 两条判据盯着）。\n"
        "读数见 `docs/evidence/g139_wants_results_local.txt`：206 条去重提问里 **0 条** 首问直接进检索、"
        "**0 条** 被规则通道抽出非空 topic；进入 `llm_topic` 兜底通道 206 次（mock 分支，未联网）；"
        "两条控制都开着（正对照 = g98 里轮 139 真拿到卡的中文情景，直接进检索 True；"
        "负对照 = 英语求助句，被反问 True）⇒ 按预登记判读 RC=3。\n\n"
        "钉字节的理由：这条读数撑起 #25 的「第四次盲跑没有理由」。判据 W0/W0b/W1/W1c/W2 与那句 "
        "`clarifies()` 复刻（`compose_interview_reply(...) is not None and not wants_results(t)`，"
        "走 `extract_update` 规则通道）任一改动，0/206 就复现不出来。\n\n"
        "🔴 v1→v2 的更正记在这里：v1 的文件头断言「零模型调用、零网络」但**没有任何机制盯着它**，"
        "实际每条提问都走进了 `llm_topic` 的网络分支（本机没配 key，请求失败、异常被 `except` 吞掉、"
        "topic 留空）。v1 的数没错但口径写错了。v2 加 W0（断言 `llm.LLM_MOCK` 为真）+ W0b"
        "（进入兜底通道的次数必须等于规则通道漏掉的条数）+ `PROBE_PLANT_UNWIRE=1` 植入负控制"
        "（摘掉计数桩必须红在 W0b，实测 RC=2）。\n\n"
        "本机仪器没有容器份可比；🔴 快照里的副本**不能在原位复跑**（`ROOT` 由自身路径深度算），"
        "复跑用 `输出/scripts/` 那份。\n\n"
        f"| 文件 | sha256 |\n| --- | --- |\n| `{WORK.name}` | `{sha(raw)}` |\n"
    )
    (SNAP / "README.md").write_bytes(readme.encode("utf-8"))
    print(f"冻结完成 {SNAP.name}｜文件={sorted(p.name for p in SNAP.iterdir())}｜sha={sha(raw)[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
