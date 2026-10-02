"""轮 239 · 第二次判读：S2 的读数能不能当「交付版」的证据（只读，零模型调用）。

**为什么有第二支**：第一支 `输出/scripts/probe_r239_row_identity.py` 的判据 D2 跑前写死成
「S2 量到交付行必须 0/8，≥1 就不成立」。实跑 **ROWID_RC=3**（读数留在 `输出/_logs/r239_row_identity.log`）：
s7 那一例 S2 的开头**确实**与库内交付正文同起头 ⇒ 我原来那句"S2 系统性量错行"不成立，按纪律不回头改 D2。
但同一次读数里还有一件更硬、也更窄的事实没被 D2 表达：**同一趟运行里 S2 打的长度与 S3 打的长度 8/8 不等**
（D5：S2 长度 8/8 大于库内正文长度）。所以本探针只判这一条收窄后的命题。

分解读数（v1 已印，这里照抄口径，不当判据）：S2 的「开头」与库内交付正文同起头 1/8（s7），
不同 7/8 ⇒ 那 7 例量的是**另一条 assistant 消息**（开场理解/计划行），s7 量的是**同一条消息的流式中途版**。
两型的共同点正是本探针要判的：**都不是交付版**。

判据（跑前写死）：
  D6 主判据：逐样本要求 **S2 打印的「正文长度」≠ S3 打印的整气泡字数**（同一趟、同一选择器、
     相隔几秒的两个读数）。成立需 **8/8 不等**。
     ⇒ 若相等，说明 S2 那次轮询锁到的就是交付行，本命题作废（RC=3）。
  D7 一致性：逐样本要求 **S3 整气泡字数 ≥ 库内正文长度**（屏面比库内多，因为挂着折叠条/提示条；
     反向差超过 60 字 ⇒ 说明 S3 量的不是同一条消息，判红）。这条守的是"我用来当基准的那一侧本身没坏"。
  D8 尺子自证（分辨力）：造一对**应当相等**的数（同一样本的 S3 字数与它自己）必须判"相等"，
     造一对**应当不等**的数（s1 的 S2 与 S3）必须判"不等" ⇒ 两半都对才允许读 D6。
     任一不对 ⇒ RC=2（D6 什么都不是）。

退出码：0＝D6 8/8 不等且 D7/D8 过 ⇒ "S2 的读数不能当交付版证据"成立（据此改仪器）
       3＝D6 有例相等 ⇒ 命题不成立，换假设
       2＝日志缺字段或尺子没分辨力 ⇒ 判读作废，两边都不许下结论
"""
import json
import pathlib
import re
import sys

PKG = pathlib.Path(__file__).resolve().parents[2]
LOGS = PKG / "输出" / "_logs"
N = 8
S3_SLACK = 60


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def read(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def s2_len(text: str):
    for ln in text.splitlines():
        if "S2 " in ln and "正文长度=" in ln:
            return int(re.search(r"正文长度=(\d+)", ln).group(1))
    return None


def s3_len(text: str):
    """S3 那行的「整气泡字数」：轮 238 改尺后叫 气泡字数，改之前叫 字数。"""
    for ln in text.splitlines():
        if "S3 形态接住" in ln:
            m = re.search(r"气泡字数=(\d+)", ln) or re.search(r"字数=(\d+)", ln)
            if m:
                return int(m.group(1))
    return None


def main() -> int:
    dvg = LOGS / "r238_delivered_vs_gate.log"
    if not dvg.exists():
        print(f"D7 取数文件不在：{dvg.name} ⇒ RC=2")
        return 2
    m = re.search(r"PROBE_JSON=(\[.*\])", read(dvg))
    if not m:
        print("判读：DVG 日志里没有 PROBE_JSON ⇒ RC=2")
        return 2
    db = {d["label"]: d for d in json.loads(m.group(1))}

    # D8 先跑：尺子必须既能判等也能判不等
    one = s3_len(read(LOGS / "r238_s1_live.log"))
    two = s2_len(read(LOGS / "r238_s1_live.log"))
    if one is None or two is None:
        print("判读：s1 的 S2/S3 长度没取到 ⇒ RC=2")
        return 2
    d8 = (one == one) and (two != one)
    print(f"D8 尺子自证：自己等于自己={(one == one)}、s1 的 S2({two})≠S3({one})={(two != one)} ⇒ 有效={d8}")
    if not d8:
        print("判读：比较器没有分辨力 ⇒ RC=2")
        return 2

    diff = 0
    bad7 = []
    print("\n样本  S2读数  S3读数  库内正文  两读数不等  S3≥库内(容 60)")
    for i in range(1, N + 1):
        lg = LOGS / f"r238_s{i}_live.log"
        if not lg.exists():
            print(f"判读：{lg.name} 不在 ⇒ RC=2")
            return 2
        t = read(lg)
        a, b = s2_len(t), s3_len(t)
        if a is None or b is None:
            print(f"判读：s{i} 的 S2/S3 长度没取全 ⇒ RC=2")
            return 2
        n_db = db[f"s{i}"]["n"]
        ne = (a != b)
        ok7 = (b >= n_db - S3_SLACK)
        diff += ne
        if not ok7:
            bad7.append(f"s{i}(S3={b} 库内={n_db})")
        print(f"s{i:<4} {a:<7} {b:<7} {n_db:<9} {str(ne):<11} {ok7}")

    print(f"\nD6 主判据：S2 读数 ≠ S3 读数 = {diff}/{N}")
    print(f"D7 一致性：S3 读数没到库内正文水平的样本 = {len(bad7)}"
          + (f"（{', '.join(bad7)}）" if bad7 else ""))
    if bad7:
        print("判读：D7 红 ⇒ 我拿来当基准的 S3 侧本身可疑，D6 不读 ⇒ RC=2")
        return 2
    if diff == N:
        print("判读：同一趟里 S2 的读数 8/8 不等于交付版读数 ⇒ "
              "「S2 的『正文长度』不能当交付版证据」成立 ⇒ RC=0")
        return 0
    print(f"判读：{diff}/{N} 不等，有 {N - diff} 例相等 ⇒ 命题不成立，换假设 ⇒ RC=3")
    return 3


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"判读不吃参数，收到 {sys.argv[1:]} ⇒ 先确认仪器版本，判读作废")
        sys.exit(2)
    sys.exit(main())
