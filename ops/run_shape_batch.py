"""轮 235 批驱：按轮 234 预登记的规则跑改后 n=8 线上形态回合，只回答一个问题——
「闸门开火但不收敛」（未决 23）会不会复现。判据与分桶规则**在看到数据之前**写在这里。

仪器与判据一字不改：仍用 `输出/scripts/ui_verify_r210_shape_live.mjs`（屏面并集尺：句数 ≤2、
清单（文本行 ∪ `<li>`）=0、正文 ≤200 字），退出码 0 全绿／3 产品红／2 仪器没起跑。

预登记（轮 234 拍板，写进 `docs/UNDERMIND_BORROW.md` 台账 23）：
  · n=8 跑满才出累计读数；**中途不写率**，逐样本只落日志。
  · 累计到 24（本批 8 ＋ 轮 233c/234 的 16）：「开火但不收敛」再出现 **≥1 例** ⇒ 判稳定失效模式，
    下一轮做「只给形状违约单开一轮重采样」；**0 例** ⇒ 判 2/16 为小样本波动，不动 `REPAIR_ROUNDS`。
  · 每条 LIVE_RC=3 都要过 `probe_r234_attrib_key.py` 的硬键分桶（开火不收敛 vs 判据盲区），
    屏上折叠条「上一版（按核对结果改写过）」永不作为归因凭据（§0.9）。

仪器护栏（不是判据，是防自己白烧配额）：
  · 起跑先探一次可达；**连续两次 RC=2**（仪器没起跑，不是产品红）⇒ 停批写 ABORT，不硬跑满 8。
  · 单写者：本脚本独占 tally；每个 `SAMPLE i` 标记恰好出现 1 次。
  · outdir 先建（"日志 0 字节"有一种成因是目标目录不存在，整条命令启动瞬间就失败）。

用法：PYTHONUTF8=1 python 输出/scripts/run_shape_batch.py [批次标记，默认 r235] [样本数，默认 8]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包")
LOGS = ROOT / "输出/_logs"
SCRIPTS = ROOT / "输出/scripts"
sys.path.insert(0, str(SCRIPTS))
from run_blind_eval import HOST          # base 从运行时取，不抄 IP

PY = sys.executable
TAG = (sys.argv[1] if len(sys.argv) > 1 else "r235").strip()
N = int(sys.argv[2] if len(sys.argv) > 2 else 8)
TALLY = LOGS / f"{TAG}_tally.log"
PORT0 = 9640 if TAG == "r235" else 9700 + int(re.sub(r"\D", "", TAG) or "0") % 40


def main() -> int:
    if TALLY.exists():
        print(f"🔴 {TALLY.name} 已存在 ⇒ 不覆盖（单写者判据），先人工处置")
        return 4
    outdir = ROOT / "输出/_scratch" / f"tmp_{TAG}_live"
    outdir.mkdir(parents=True, exist_ok=True)
    tally_lines, twos = [], 0
    for i in range(1, N + 1):
        p = subprocess.run(
            ["node", str(SCRIPTS / "ui_verify_r210_shape_live.mjs"),
             "--base", f"http://{HOST}:8041",
             "--port", str(PORT0 + i),
             "--outdir", str(outdir),
             "--prefix", f"{TAG}s{i}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=str(ROOT))
        (LOGS / f"{TAG}_s{i}_live.log").write_text(
            p.stdout + (("\n[stderr]\n" + p.stderr) if (p.stderr or "").strip() else ""),
            encoding="utf-8")
        verdict = next((ln for ln in p.stdout.splitlines() if "LIVE_RC=" in ln), "")
        m = re.search(r"LIVE_RC=(-?\d+)", verdict)
        # 判定行没打印时退回进程退出码（"末行判定行没打印"本身就是仪器事故，不能读成绿）
        code = int(m.group(1)) if m else int(p.returncode)
        tag2 = "" if m else "（判定行缺失，取进程 RC）"
        print(f"样本{i} LIVE_RC={code}{tag2}｜{verdict.strip()[:120]}", flush=True)
        tally_lines.append(f"SAMPLE {i} LIVE_RC={code}")
        if code == 2:
            twos += 1
            if twos >= 2:
                print("🔴 连续两次 RC=2（仪器没起跑）⇒ 停批，不硬跑满", flush=True)
                TALLY.write_text("\n".join(tally_lines) + "\nABORT instrument-unreachable\n",
                                 encoding="utf-8")
                return 2
        else:
            twos = 0
    o = subprocess.run([PY, "-u", str(SCRIPTS / "probe_r230_gate_fires.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=str(ROOT))
    (LOGS / f"{TAG}_probe_after.log").write_text(o.stdout + (o.stderr or ""), encoding="utf-8")
    tally_lines.append(f"PROBE_RC={o.returncode}")
    tally_lines.append("DONE")
    TALLY.write_text("\n".join(tally_lines) + "\n", encoding="utf-8")
    reds = [ln for ln in tally_lines if ln.endswith(" LIVE_RC=3")]
    print("跑满：" + json.dumps({"n": N, "红样本": [ln.split()[1] for ln in reds],
                                 "tally": str(TALLY.name)}, ensure_ascii=False), flush=True)
    print("下一步（硬键分桶）：PYTHONUTF8=1 python 输出/scripts/probe_r234_attrib_key.py " + TAG +
          " <红样本号> - -", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
