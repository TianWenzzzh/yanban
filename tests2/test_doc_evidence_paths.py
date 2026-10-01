"""`docs/RUNTIME_STATE.md` 点名的每个证据文件，必须真的在盘上。

为什么开这条闸门：那份文档是本仓指名的权威行所在，里面每轮都写着「读数见 输出/_logs/xxx.log」
「图见 docs/screenshots/yyy.png」。但**文件名是最容易写错、也最容易凭空写对不起来的东西**——
2026-09 那次我差点把三个根本不存在的探针文件名写进结论，靠落盘前 `ls` 才发现。
人写的证据路径没有机器对账过，就等于「说做了」没有「验了」。

判据形状：只认反引号之外也能成立的 `输出/…` 与 `docs/…` 路径串，且必须带扩展名；
采集数地板（FLOOR）先量后置，防「提取器坏掉 ⇒ 一条都不提 ⇒ 恒绿」。
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]          # code/yanban
PKG = ROOT.parents[1]                                        # 迁移包根（输出/ 在那一层）
DOC = ROOT / "docs" / "RUNTIME_STATE.md"

PATH_RE = re.compile(r"(?:输出|docs)/[\w./\-一-鿿]+\.(?:py|mjs|log|png|jsonl|md)")
FLOOR = 60


def evidence_paths(text: str) -> list[str]:
    return sorted(set(PATH_RE.findall(text)))


def resolve(p: str) -> pathlib.Path:
    return (PKG if p.startswith("输出/") else ROOT) / p


def missing_paths(text: str) -> list[str]:
    return [p for p in evidence_paths(text) if not resolve(p).exists()]


def test_doc_is_read_and_yields_a_real_population():
    """先证明仪器连上了被测物：文档读得到、提取出的条数过地板。
    没有这条，提取器坏掉（返回空表）会让下面那条恒绿。"""
    text = DOC.read_text(encoding="utf-8")
    found = evidence_paths(text)
    assert len(found) >= FLOOR, f"只提取到 {len(found)} 条证据路径（地板 {FLOOR}）⇒ 提取器或文档格式变了，先修仪器"


def test_every_evidence_path_named_in_the_doc_exists():
    text = DOC.read_text(encoding="utf-8")
    miss = missing_paths(text)
    assert not miss, "文档点了不存在的证据文件（这就是'说做了没验了'）：" + "、".join(miss)


def test_checker_would_fire_on_a_renamed_path_and_stays_quiet_on_good_ones():
    """负向 + 正向对照放同一条：只喂合成文本，不碰真文档。
    没有它，`missing_paths` 可能恒返回 []（上一条也就跟着恒真）。"""
    good = evidence_paths(DOC.read_text(encoding="utf-8"))[0]
    assert missing_paths(f"读数见 {good}") == [], "真存在的路径被判成缺失 ⇒ 解析/根目录错了，不是文档的错"
    d = pathlib.PurePosixPath(good)
    bogus = f"{d.parent}/r000_这条本来不存在.{d.suffix.lstrip('.')}"
    assert missing_paths(f"读数见 {bogus}") == [bogus], "改个名都没抓到 ⇒ 这条闸门是装饰"
