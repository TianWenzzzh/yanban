"""轮 144 落档：ITERATION_LOG 追加一节 + RUNTIME_STATE 时钟换头 + 快照 README 收口一条。

三处都是字节级替换（这两份大文件是 CRLF，read_text/write_text 会把整份翻行）；每处锚点先断言
在且仅在一次，改后核 CRLF/LF 计数与预期差值。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
YB = ROOT / "code" / "yanban"
CRLF = bytes([13, 10])
LF = bytes([10])

LOG = YB / "docs" / "ITERATION_LOG.md"
RT = YB / "docs" / "RUNTIME_STATE.md"
SNAP = YB / "tools" / "snapshots" / "measure-20260925b" / "README.md"

SECTION = '''

## 轮 144（2026-09-25 06:4x–06:5x）：供给预检指回长跑那一份算术——量出旧口径注定与闸门各执一词

在跑的是 #25 的 70 对 A/B（红线：探针在跑不部署，也不额外打检索），空档收轮 140 登记的最后一条
未决项：`probe_supply_precheck.py` 仍钉着 `N_CASES = 24`、阈值由启动方抠成命令行参数。读代码时
发现的不是"数字过期"，而是**两台仪器各算各的**，且两个方向都会失配：

- 体检只取池子前 24 条，而长跑是 `cases = load_cases(...)[:N]`，用的是外部池、N=70；
- 体检判的是「24 条里 `cards ≥ 1` 的条数 ≥ MIN_USABLE」并印成「这一批料最多凑出 N 对可用」——
  那是**单臂**口径（一次检索有没有卡），而 `USABLE_RATE` 是**两臂都带卡**的率，两者不能互换。

改好的机器现算就是硬证据（`docs/evidence/g134_precheck_repoint.txt`，本机、零检索、零模型调用）：
**同一份外部池按旧体检的 24 对送进长跑闸门 ⇒ 预计可用 8.3 对 <16，长跑本就 RC=3 拒绝起跑**；
按 N=70 ⇒ 24.3 对，放行。所以旧体检完全可能印「够，起跑」而长跑一个模型调用都不发；反过来
24 条里只有 15 条有卡时它会判「别押三小时」，而 N=70 那一场照样该起。

改法（都在 `输出/scripts/`，那份不入版本控制，故改动以读数文件留证）：
1. `MIN_USABLE / USABLE_RATE / POOL_MIN / load_cases / pool_shortfall` 用 `ast` 从
   `probe_plan_ab.py` 的**源码**里抠，**不 import 整个脚本**——它在 import 期就
   `sys.stdout = _Tee(...)`、按 `sys.argv` 里的数字反推 N，一起 import 会把体检日志拐进长跑边车。
   抠不全 ⇒ RC=2，并印闸门字节 sha256[:12]，让记录能对上读的是哪一份代码。
2. 起跑算术（C1）挪到**任何检索之前**，判据就是调长跑那句 `pool_shortfall(len(cases))` ⇒ 两台
   仪器不可能再各执一词；C2 用「两臂都带卡 ⊆ 单臂带卡」这条并集界把今日实测量当**上界**用，
   单臂率降级成观察量并明写不许与 `USABLE_RATE` 互相换算。
3. 新增 `--budget <pool> <gate> [N...]`：本机零检索查分母（轮 139 那条"起跑前就能说出的乘法"
   现在不用起容器也能问）。

自检 5 条，含改名负对照（`pool_shortfall` 换个名字必须炸）。🔴 它首跑就红了一次，红因是我把植入
写成 `"def renamed_`（少了一对括号）⇒ 造出来的是一份语法就坏的假夹具，`ast.parse` 抛 SyntaxError
而不是抠不到名字——先让它成为合法改名，5/5 才过。旧命令行（第 2 位传 MIN_USABLE）现在判 RC=2
并说明作废，不会静默被当成路径去读。

未做（受红线管）：体检本身没在容器里跑——#25 在跑，额外检索会扰动 provider 熔断状态，而熔断
状态一变供给读数就换料。本轮零产品代码、零测试文件改动 ⇒ 不部署，G1 计数以 RUNTIME_STATE 那行为准。
'''

CLOCK_OLD = 'clock: 轮 143（'
CLOCK_NEW = ('''clock: 轮 144（2026-09-25 06:4x–06:5x，🆕 **供给预检换掉自带的第二份算术：量出它旧口径与长跑闸门注定各执一词**'''
             '''：轮 140 登记的最后一条未决项——`probe_supply_precheck.py` 钉着 `N_CASES = 24`、阈值由启动方抠进命令行——'''
             '''收口方式不是改那个数，是让体检**没有自己的算术**：用 `ast` 从 `probe_plan_ab.py` 的源码里抠 '''
             '''`MIN_USABLE / USABLE_RATE / POOL_MIN` 并直接调它的 `pool_shortfall(len(cases))` 与 `load_cases`'''
             '''（**不 import 整个脚本**：它 import 期就改 `sys.stdout`、按 `sys.argv` 反推 N，会把体检日志拐进长跑边车），'''
             '''起跑算术挪到任何检索之前。🔴 失配用本机零检索算出来了（`g134_precheck_repoint.txt`）：**同一份外部池按旧体检的 24 对'''
             '''送进长跑闸门 ⇒ 预计可用 8.3 对 <16，长跑本就 RC=3 拒绝起跑**，按 N=70 ⇒ 24.3 对放行——旧体检可能印「够，起跑」'''
             '''而长跑一个模型调用都不发，反过来 24 条里 15 条有卡时它判「别押三小时」而 N=70 那场照样该起。第二个错是口径：'''
             '''旧判据数的是**单臂** `cards ≥ 1`（一次检索有没有卡）却印成「凑得出 N 对可用」，而 `USABLE_RATE` 是**两臂都带卡**率'''
             '''⇒ 单臂率只当**上界**用（可用对 ⊆ 单臂带卡，不假设独立），并降级为观察量。新增 `--budget`：本机零检索查分母。'''
             '''自检 5 条含改名负对照，🔴 首跑红在自己造的植入是**语法就坏**的假夹具（`"def renamed_` 少括号 ⇒ SyntaxError 而非抠不到名字），'''
             '''改合法后 5/5；旧命令行（第 2 位 MIN_USABLE）判 RC=2 说明作废，不静默当路径。🔴 体检没在容器跑：#25 在跑，'''
             '''额外检索会扰动 provider 熔断状态而熔断一变供给就换料 ⇒ 等收尾后按 `--budget` 口径重跑再登记。零产品代码、零测试改动 ⇒ 不部署。）旧一轮 '''
             + CLOCK_OLD)

SNAP_ANCHOR = '''要么别再拿它的 RC=0 当"分母达标"。'''
SNAP_NEW = '''要么别再拿它的 RC=0 当"分母达标"。
  → 轮 144 已收口（这条留作当时的记录）：阈值与 `load_cases/pool_shortfall` 改为用 `ast` 从
  `probe_plan_ab.py` 现读、起跑算术挪到检索之前，并加 `--budget` 本机零检索查分母。
  读数 `docs/evidence/g134_precheck_repoint.txt`：同一份外部池按旧的 24 对口径送进长跑闸门
  ⇒ 预计 8.3 对 <16（长跑本就 RC=3 拒跑），按 N=70 ⇒ 24.3 对放行。容器内重跑仍未做（#25 在跑）。'''


def swap(path: pathlib.Path, old: bytes, new: bytes, d_lines: int, crlf: bool) -> None:
    raw = path.read_bytes()
    assert raw.count(old) == 1, f"{path.name}：锚点出现 {raw.count(old)} 次，不是恰好 1 次"
    nl = CRLF if crlf else LF
    assert raw.count(b"\n") == raw.count(b"\r\n") if crlf else True, f"{path.name} 行尾不纯"
    before_lf, before_crlf = raw.count(nl), raw.count(CRLF)
    out = raw.replace(old, new)
    path.write_bytes(out)
    after_lf, after_crlf = out.count(nl), out.count(CRLF)
    print(f"{path.name}: {before_lf}→{after_lf} 行尾({nl!r})｜CRLF {before_crlf}→{after_crlf}"
          f"｜字节 {len(raw)}→{len(out)}")
    assert after_lf - before_lf == d_lines, f"{path.name} 行数差 {after_lf - before_lf}≠{d_lines}"
    assert (out.count(CRLF) == out.count(b"\n")) if crlf else (out.count(CRLF) == before_crlf), \
        f"{path.name}：行尾被翻了"
    for probe in (new[-60:],):
        assert probe in out


def main() -> int:
    done = []
    before = LOG.read_bytes()
    heading = "## 轮 144".encode("utf-8")
    if heading in before:
        done.append("ITERATION_LOG 已有轮 144 节 ⇒ 跳过（重跑会把同一节抄第二遍）")
    else:
        tail_anchor = before.splitlines()[-1]
        LOG.write_bytes(before + CRLF + SECTION.replace("\n", "\r\n").encode("utf-8"))
        after = LOG.read_bytes()
        bchr = bytes([10])
        print(f"ITERATION_LOG.md: 行数 +{after.count(CRLF) - before.count(CRLF)}"
              f"｜CRLF {after.count(CRLF)}｜LF {after.count(bchr)}｜字节 {len(before)}→{len(after)}")
        assert after.count(CRLF) == after.count(bchr), "ITERATION_LOG 行尾被翻了"
        assert tail_anchor in after.splitlines(), "原来的最后一行没了"
        assert after.count(heading) == 1, "轮 144 那节的锚标题不是恰好一次"
    rt_raw = RT.read_bytes()
    if "clock: 轮 144（".encode("utf-8") in rt_raw:
        done.append("RUNTIME_STATE 时钟已换头 ⇒ 跳过")
    else:
        swap(RT, CLOCK_OLD.encode("utf-8"), CLOCK_NEW.encode("utf-8"), 0, True)
    snap_raw = SNAP.read_bytes()
    if "轮 144 已收口".encode("utf-8") in snap_raw:
        done.append("快照 README 已收口 ⇒ 跳过")
    else:
        swap(SNAP, SNAP_ANCHOR.encode("utf-8"), SNAP_NEW.encode("utf-8"),
             len(SNAP_NEW.splitlines()) - 1, False)
    for s in done:
        print(s)
    for p, key in ((LOG, heading), (RT, "clock: 轮 144（".encode("utf-8")),
                   (SNAP, "轮 144 已收口".encode("utf-8"))):
        n = p.read_bytes().count(key)
        print(f"核对 {p.name}：本轮锚文本出现 {n} 次")
        assert n == 1, f"{p.name} 出现 {n} 次 ⇒ 重复落档"
    return 0


if __name__ == "__main__":
    sys.exit(main())
