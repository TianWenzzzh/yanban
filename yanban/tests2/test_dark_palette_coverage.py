"""暗色主题的语义色覆盖普查（B-017）。

为什么要有这条门：暗色不是整页反相，而是「哪些类被 html.dark 显式接管」的清单。
清单式机制的失效方式是**新增一个类却忘了登记**——它不会在任何地方报错，
只会让暗色下出现深色字压在深色卡上（实测：`text-slate-900` 压在 `bg-white`→深色卡上，
对比度 1.22；`text-amber-800` 未登记，对比度 2.06）。

所以这里做三件事：
1. 普查源码里真正用到的语义色类（按属性分档，只挑暗色下会咬人的档）；
2. 与 index.css 里 `html.dark` 选择器实际接管的类对账；
3. 差集非空即红，并**要求普查本身非空**——空集会伪装成「全部已覆盖」。
"""
from __future__ import annotations

import re
from pathlib import Path

WEBUI = Path(__file__).resolve().parents[1] / "webui"
SRC = WEBUI / "src"
CSS = SRC / "index.css"

# 走 CSS 变量的色板（tailwind.config.js 里接到 --gray-*），暗色自动跟随
VARIABLE_DRIVEN = {"gray", "slate"}
SEMANTIC = {"amber", "blue", "cyan", "emerald", "fuchsia", "green", "indigo",
             "lime", "orange", "purple", "red", "rose", "teal", "violet", "yellow"}
# 暗色下会咬人的档位：深色文字 / 浅色底 / 浅边框
RISKY = {"text": lambda s: s >= 600, "bg": lambda s: s <= 200, "border": lambda s: s <= 300}
CLASS_RE = re.compile(r"\b(text|bg|border)-(amber|blue|cyan|emerald|fuchsia|green|indigo|"
                      r"lime|orange|purple|red|rose|teal|violet|yellow|gray|slate)-(\d{2,3})\b")


def used_classes() -> dict[str, int]:
    hits: dict[str, int] = {}
    for path in list(SRC.rglob("*.tsx")) + list(SRC.rglob("*.ts")):
        for prop, palette, shade in CLASS_RE.findall(path.read_text(encoding="utf-8")):
            if palette in VARIABLE_DRIVEN:
                continue
            if RISKY[prop](int(shade)):
                hits[f".{prop}-{palette}-{shade}"] = hits.get(f".{prop}-{palette}-{shade}", 0) + 1
    return hits


def dark_covered() -> set[str]:
    """index.css 中所有 `html.dark` 规则块选择器里出现的类令牌。"""
    covered: set[str] = set()
    selector: list[str] = []
    in_block = False
    for line in CSS.read_text(encoding="utf-8").splitlines():
        if in_block:
            if "}" in line:
                in_block = False
            continue
        selector.append(line)
        joined = " ".join(selector)
        if "{" in joined:
            head, _, _rest = joined.partition("{")
            if "html.dark" in head:
                covered.update(re.findall(r"\.[a-z]+-[a-z]+-\d{2,3}(?:/[0-9]{1,3})?", head))
            selector = []
    return covered


def test_census_is_not_empty() -> None:
    """普查为空 = 正则或路径坏了，不能读成「全都覆盖好了」。"""
    used = used_classes()
    assert len(used) >= 10, f"只普查到 {len(used)} 个语义色类，判据本身不可信：{sorted(used)}"


def test_every_risky_semantic_class_has_dark_override() -> None:
    used, covered = used_classes(), dark_covered()
    missing = sorted(set(used) - covered)
    detail = "\n".join(f"  {name} 用到 {used[name]} 次" for name in missing)
    assert not missing, f"暗色下这些语义色没有接管者（深色字压深色卡）：\n{detail}"
