"""轮 239 · S2「气泡写完」到底量的是哪一行（只读测量，零模型调用）。

**为什么先量这一条**：轮 238 我在台账里登记了一句理由——「S2 数的容器与 S3 数的容器不是同一个」。
本轮开头去读源码，发现这句话**是错的**：`输出/scripts/ui_verify_r210_shape_live.mjs` 的 S2 轮询与 S3 读数
用的是同一个表达式 `[role=log] .justify-start` 的最后一行（:249-250 与 :264-265）。但 r238v 那次验证跑
确实留下两个对不上的数（S2「正文长度=285」而 S3「气泡字数=73」）⇒ 现象是真的，我写的**机制是错的**。
所以本探针不预设结论，先把"量的到底是哪一行"量出来。

判据（跑前写死，先于任何读数）：
  D1 语义地基：产品源码 `code/yanban/webui/src/pages/Companion.tsx` 里 `.justify-start` 必须挂在
     「按 `messages` 顺序渲染的 assistant 气泡」上（同一处 `map` 里 user 走 `justify-end`）。
     读不到 ⇒ RC=2（没有地基，后面全是空中楼阁）。
  D2 主判据：逐样本比 **S2 打印的「开头」** 与 **库里交付正文的开头**（取前 24 字，两侧同一归一化）。
     相等 ⇒ 该样本 S2 量到了交付行。结论成立要求 **命中 0/8**。
  D3 分辨力对照（同一把尺必须能给出相反结论）：比 **S3 打印的「开头」** 与库里交付正文开头。
     S3 的开头前面可能挂着折叠条/提示条 ⇒ 判"库里正文的前 24 字出现在 S3 开头里"。
     要求 **命中 8/8**；不满 ⇒ RC=2（这把尺没分辨力，D2 的"零命中"什么都不是）。
  D4 形状自证：D2 用的"前 24 字相等"必须**能**把两段不同的文字判成不等——拿一条已知不等的真实对
     （s1 的 S2 开头 vs s1 的库内正文）当场跑一遍，判 False 才算夹具有效；判 True ⇒ RC=2。
  D5 地板：八个样本的 S2 长度必须**全部大于**同样本库内正文长度（若出现"更短"就说明我在讲的不是
     "另一行"而是别的机制）⇒ 不满足只报不判红，写进读数。

退出码：0＝D1–D4 全过 ⇒ "S2 量的不是交付行"成立（并据此修仪器）
       3＝D2 有命中 ⇒ 结论不成立，换假设（不许回头放宽 D3）
       2＝地基/日志/夹具任一项没连上 ⇒ 判读作废，两边都不许下结论
"""
import json
import pathlib
import re
import sys

PKG = pathlib.Path(__file__).resolve().parents[2]
LOGS = PKG / "输出" / "_logs"
TSX = PKG / "code" / "yanban" / "webui" / "src" / "pages" / "Companion.tsx"
N = 8
PRE = 24


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def read(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def s2_fields(text: str):
    """从一份逐样本日志里取 S2 那行的「正文长度」与「开头」。"""
    for ln in text.splitlines():
        if "S2 " in ln and "正文长度=" in ln:
            ln_len = int(re.search(r"正文长度=(\d+)", ln).group(1))
            head = norm(re.search(r'开头="([^"]*)', ln).group(1))
            return ln_len, head
    return None, None


def s3_head(text: str):
    for ln in text.splitlines():
        if "S3 形态接住" in ln:
            m = re.search(r'开头="([^"]*)', ln)
            return norm(m.group(1)) if m else None
    return None


def main() -> int:
    if not TSX.exists():
        print(f"D1 源码不在：{TSX} ⇒ RC=2")
        return 2
    src = read(TSX)
    i = src.find("justify-start")
    if i < 0:
        print("D1 源码里找不到 justify-start ⇒ RC=2")
        return 2
    line_no = src[:i].count("\n") + 1
    ctx = src[max(0, i - 320):i + 120]
    d1 = ("messages.map" in ctx and "justify-end" in ctx and 'm.role === "user"' in ctx)
    print(f"D1 语义地基：`.justify-start` 挂在按顺序渲染的 assistant 气泡上"
          f"（{TSX.name}:{line_no}）命中={d1}")
    if not d1:
        print("判读：地基没读到 ⇒ RC=2（不判仪器也不判产品）")
        return 2

    dvg = LOGS / "r238_delivered_vs_gate.log"
    if not dvg.exists():
        print(f"D2 取数文件不在：{dvg.name} ⇒ RC=2")
        return 2
    m = re.search(r"PROBE_JSON=(\[.*\])", read(dvg))
    if not m:
        print("判读：DVG 日志里没有 PROBE_JSON ⇒ RC=2")
        return 2
    db = {d["label"]: d for d in json.loads(m.group(1))}
    if len(db) != N:
        print(f"判读：DVG 里只有 {len(db)} 个样本，本批是 {N} ⇒ RC=2")
        return 2

    # D4 夹具有效性（先于读数）：已知不等的一对必须被判成不等
    a = norm(db["s1"]["head"])[:PRE]
    s1_len, s1_head = s2_fields(read(LOGS / "r238_s1_live.log"))
    if not s1_head:
        print("判读：s1 的 S2 字段没取到 ⇒ RC=2")
        return 2
    d4 = (a[:PRE] != s1_head[:PRE])
    print(f"D4 夹具：已知不等的一对判成不等={d4}｜库内={a[:20]}… vs S2={s1_head[:20]}…")
    if not d4:
        print("判读：比较器把不同的文字判成相等 ⇒ RC=2（尺子无效）")
        return 2

    hit2 = hit3 = 0
    rows = []
    for i in range(1, N + 1):
        lg = LOGS / f"r238_s{i}_live.log"
        if not lg.exists():
            print(f"判读：{lg.name} 不在 ⇒ RC=2")
            return 2
        t = read(lg)
        ln2, h2 = s2_fields(t)
        h3 = s3_head(t)
        body = norm(db[f"s{i}"]["head"])
        if ln2 is None or not h2 or not h3:
            print(f"判读：s{i} 的 S2/S3 字段没取全 ⇒ RC=2")
            return 2
        p2 = h2.startswith(body[:PRE])
        p3 = body[:PRE] in h3
        hit2 += p2
        hit3 += p3
        rows.append((f"s{i}", ln2, db[f"s{i}"]["n"], p2, p3, h2[:14], body[:14]))

    print("\n样本  S2屏面  库内正文  S2量到交付行  S3量到交付行  S2开头            库内开头")
    for r in rows:
        print(f"{r[0]:<5} {r[1]:<7} {r[2]:<8} {str(r[3]):<12} {str(r[4]):<13} {r[5]:<17} {r[6]}")

    longer = sum(1 for r in rows if r[1] > r[2])
    print(f"\nD5 地板：S2 长度 > 库内长度的样本数 = {longer}/{N}（只报不判红）")
    print(f"D2 主判据：S2 量到交付行 = {hit2}/{N}")
    print(f"D3 分辨力对照：S3 量到交付行 = {hit3}/{N}")

    if hit3 != N:
        print("判读：S3 那一侧没全命中 ⇒ 这把尺没分辨力，D2 的读数作废 ⇒ RC=2")
        return 2
    if hit2 != 0:
        print(f"判读：S2 有 {hit2}/{N} 例量到了交付行 ⇒ "
              f"「S2 系统性量错行」不成立，换假设 ⇒ RC=3")
        return 3
    print("判读：同一把尺在 S3 上 8/8 命中、在 S2 上 0/8 命中 ⇒ "
          "「S2 的气泡写完判据量的不是交付行」成立 ⇒ RC=0")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(f"判读不吃参数，收到 {sys.argv[1:]} ⇒ 先确认仪器版本，判读作废")
        sys.exit(2)
    sys.exit(main())
