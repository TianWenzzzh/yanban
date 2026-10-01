"""`docs/*.md` 里点名的每个证据文件，必须真的在盘上。

为什么开这条闸门：那些文档每轮都写着「读数见 输出/_logs/xxx.log」「图见 docs/screenshots/yyy.png」。
但**文件名是最容易写错、也最容易凭空写对不起来的东西**——2026-09 那次我差点把三个根本不存在的探针
文件名写进结论，靠落盘前 `ls` 才发现。人写的证据路径没有机器对账过，就等于「说做了」没有「验了」。

判据形状：
- 只认带扩展名的 `输出/…`、`docs/…`、`code/…` 路径串。`docs/` 一律指本仓（`code/yanban/docs`），
  引用别的仓的证据必须写全 `code/<仓>/…`。轮 196 实测：两条引用邻居仓 docs 的句子按本仓解析报了"缺"，
  落盘一查文件真在 `code/mcp-aip-gateway/docs/` 下，mtime 与 git status 都和文档写的一致——
  是仪器漏了语法，不是文档说谎；补齐语法 + 把那两句写成仓限定路径，两头都保住。
- 地板先量后置（见下面的实测值）：文档份数、总提取条数、以及证据链主要住着的几份各一条，
  分别防「glob 坏掉」「提取器坏掉」「某一份悄悄没被读」这三种假绿。
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]          # code/yanban
PKG = ROOT.parents[1]                                        # 迁移包根（输出/、code/<其它仓>/ 在那一层）
DOCS = ROOT / "docs"

PATH_RE = re.compile(r"(?:输出|docs|code)/[\w./\-一-鿿]+\.(?:py|mjs|log|png|jsonl|md)")

# 轮 196 实测种群：docs/*.md 共 23 份、合计 215 条；
# RUNTIME_STATE 90｜ITERATION_LOG 54｜UNDERMIND_BORROW 51｜YANBAN2_V2_UPGRADE_REPORT 7｜YANBAN_2_FINAL_REPORT 4
DOC_FLOOR = 20
TOTAL_FLOOR = 180
FLOORS = {
    "RUNTIME_STATE.md": 60,
    "ITERATION_LOG.md": 35,
    "UNDERMIND_BORROW.md": 35,
    "YANBAN2_V2_UPGRADE_REPORT.md": 5,
    "YANBAN_2_FINAL_REPORT.md": 3,
}


def doc_texts() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(DOCS.glob("*.md"))}


def evidence_paths(text: str) -> list[str]:
    return sorted(set(PATH_RE.findall(text)))


def resolve(p: str) -> pathlib.Path:
    return (ROOT / p) if p.startswith("docs/") else (PKG / p)


def missing_paths(text: str) -> list[str]:
    return [p for p in evidence_paths(text) if not resolve(p).exists()]


def test_docs_are_read_and_yield_a_real_population():
    """先证明仪器连上了被测物：读得到 23 份、总量过地板、地板点名的每一份都过自己的地板。
    没有这条，glob 或提取器坏掉会让下面那条恒绿。"""
    texts = doc_texts()
    assert len(texts) >= DOC_FLOOR, f"只读到 {len(texts)} 份 docs/*.md（地板 {DOC_FLOOR}）⇒ 目录或 glob 变了，先修仪器"
    absent = sorted(set(FLOORS) - set(texts))
    assert not absent, f"地板点名的文档不在盘上了：{absent}"
    total = sum(len(evidence_paths(t)) for t in texts.values())
    assert total >= TOTAL_FLOOR, f"全部文档只提取到 {total} 条证据路径（地板 {TOTAL_FLOOR}）⇒ 提取器或文档格式变了，先修仪器"
    for name, floor in sorted(FLOORS.items()):
        got = len(evidence_paths(texts[name]))
        assert got >= floor, f"{name} 只提取到 {got} 条（地板 {floor}）⇒ 这一份没真被读到"


def test_every_evidence_path_named_in_the_docs_exists():
    bad = {n: missing_paths(t) for n, t in doc_texts().items()}
    bad = {n: m for n, m in bad.items() if m}
    assert not bad, "文档点了不存在的证据文件（这就是'说做了没验了'）：" + "；".join(
        f"{n} → {'、'.join(m)}" for n, m in sorted(bad.items()))


def test_checker_would_fire_on_a_renamed_path_and_stays_quiet_on_good_ones():
    """负向 + 正向对照放同一条：只喂合成文本，不碰真文档。
    没有它，`missing_paths` 可能恒返回 []（上一条也就跟着恒真）。"""
    good = next(p for t in doc_texts().values() for p in evidence_paths(t) if p.startswith("输出/"))
    assert missing_paths(f"读数见 {good}") == [], "真存在的路径被判成缺失 ⇒ 解析/根目录错了，不是文档的错"
    d = pathlib.PurePosixPath(good)
    bogus = f"{d.parent}/r000_这条本来不存在.{d.suffix.lstrip('.')}"
    assert missing_paths(f"读数见 {bogus}") == [bogus], "改个名都没抓到 ⇒ 这条闸门是装饰"


def test_cross_repo_path_resolves_against_the_named_repo_and_still_bites():
    """`code/<仓>/…` 按迁移包根解析：存在就放过，改个名就咬。
    没有这条，扩进语法的 `code/` 前缀可能实际一条都提不到，而存在性判据跟着假绿。"""
    good = next((p for t in doc_texts().values() for p in evidence_paths(t) if p.startswith("code/")), None)
    assert good is not None, "没有任何一份文档写跨仓 `code/…` 证据路径 ⇒ 语法又漂了，先确认这条判据还连得上东西"
    assert resolve(good).exists(), f"{good} 解析不到盘上（根目录拼错了？）"
    assert missing_paths(f"读数见 {good}") == []
    d = pathlib.PurePosixPath(good)
    bogus = f"{d.parent}/r000_这条本来不存在.{d.suffix.lstrip('.')}"
    assert missing_paths(f"读数见 {bogus}") == [bogus], "跨仓路径改个名没抓到 ⇒ 那一支语法是装饰"
