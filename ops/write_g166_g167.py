"""拼两份证据：g166（A 的多次供给读数）与 g167（B 的挂角标负担普查 + 两条植入）。"""
import pathlib
import sys

EV = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban/docs/evidence")
PUB = pathlib.Path(r"C:/Users/Public")
BAR = "=" * 72


def read(name: str) -> str:
    p = PUB / name
    if not p.is_file():
        print(f"判读：缺少 {p} ⇒ 不落证据（RC=2）")
        sys.exit(2)
    return p.read_text(encoding="utf-8", errors="replace")


def head() -> str:
    return (
        "A：起跑前供给体检的多次读数（零模型调用，每源一次检索）\n"
        "轮 155 追加四，2026-09-26；仪器 `probe_provider_supply.py`：\n"
        "  · 第 2、3 段跑的是 `tools/snapshots/measure-20260926h` 那份字节（旧退出码语义）；\n"
        "  · 第 4、5 段跑的是 `measure-20260926j`（退出码拆成 0/3/5 之后的版本，理由见该目录 README）。\n"
        "为什么量多次：事项二那场 A/B 判「未测」的成因是供给（当时只剩 Crossref 活着，"
        "`g165` 就是那一场），\n"
        "  而供给随时间抖 ⇒ 单次读数不足以支撑「现在可以重跑」这句话。\n"
        "判据跑前写死在仪器文件头：P2「活」= 拿到 ≥1 条（0 条与不可用分开记）；"
        "P3 外发包数在 httpx 传输层数；P4 活的源 ≥2 才许起跑。\n")


SEGS = [
    ("第 1 段（本会话第 2 次读数）· 活的源 3、外发 4 包 ⇒ 每源只敲一包，允许起跑", "g166_supply.txt"),
    ("第 2 段（第 3 次读数）· 活的源 2、外发 6 包 ⇒ 旧版判 RC=2「仪器在刷配额」，"
     "这条归因是错的（多出来的包由产品对 429 的重试发出）⇒ 催生 20260926j 的语义更正",
     "g166_supply_3rd.txt"),
    ("第 3 段（第 4 次读数）· 换代后：活的源 3、外发 6 包 ⇒ RC=5「可以起跑，但 N2 在场」",
     "g166_supply_4th.txt"),
    ("第 4 段（第 5 次读数）· 活的源 2、外发 6 包 ⇒ RC=5（同上）", "g166_supply_2nd.txt"),
]

body = head()
for label, fn in SEGS:
    body += "\n" + BAR + f"\n【{label}】\n" + read(fn)
body += ("\n" + BAR
         + "\n结论：活的源在 2↔3 之间来回（arXiv 每次都是 406 = 这台出口 IP 被恒定拒绝），"
           "按 P4 线**现在具备重跑事项二的供给条件**；\n"
           "  但 5 次读数（含 `g165` 那次只剩 1 源）里 4 次外发 >4 包 ⇒ "
           "未治项 N2（429 的 HTTP 层重试，每撞一次限流多敲两包）稳定复现，不是偶发。")
(EV / "g166_supply_repeat_readings.txt").write_bytes(body.replace("\n", "\r\n").encode("utf-8"))

g167 = (
    "B：综述末尾「引用论文」里列出的论文，有多少一次都没被正文挂过角标（零模型调用、只读）\n"
    "母体 = 线上 40 份带「引用论文」节的真报告；仪器 = `tools/snapshots/measure-20260926i`；\n"
    "判据 F1—F7 跑前写死在文件头。\n"
    "决策线（跑前定）：≤10% 不收窄 / ≥25% 收窄候选成立 / 10—25% 记未决；"
    "被列出总数 <40 ⇒ 只作定性（RC=3）。\n"
    + BAR + "\n【主读数 RC=1】\n" + read("g167_burden.txt")
    + "\n" + BAR + "\n【植入一 --plant-hung：强制全挂 ⇒ 负担率必须 0.0%】\n" + read("g167_plant_hung.txt")
    + "\n" + BAR + "\n【植入二 --plant-none：强制全不挂 ⇒ 负担率必须 100.0%】\n" + read("g167_plant_none.txt")
    + "\n" + BAR
    + "\n复跑一致性：主读数与两条植入各跑过两次，数字逐位相同（32.5% / 0.0% / 100.0%）"
      "⇒ 这是确定性普查，不是采样。")
(EV / "g167_reference_burden_census.txt").write_bytes(g167.replace("\n", "\r\n").encode("utf-8"))

for f in (EV / "g166_supply_repeat_readings.txt", EV / "g167_reference_burden_census.txt"):
    t = f.read_text(encoding="utf-8")
    print(f"{f.name}: {f.stat().st_size} 字节｜判定行在位={'判读：' in t}｜分段数={t.count(BAR)}")
