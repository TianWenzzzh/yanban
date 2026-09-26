"""把官方附件 PDF 抽取为纯文本，便于逐条比对。"""

from __future__ import annotations

import sys
from pathlib import Path

from pypdf import PdfReader

SRC = Path(r"E:\AIC智能体迁移包\输出\官方附件")
DST = Path(r"E:\AIC智能体迁移包\输出\官方附件\抽取文本")
DST.mkdir(parents=True, exist_ok=True)


def extract(p: Path) -> str:
    reader = PdfReader(str(p))
    chunks = []
    for i, page in enumerate(reader.pages, 1):
        try:
            txt = page.extract_text() or ""
        except Exception as e:  # noqa: BLE001
            txt = f"[抽取失败 {type(e).__name__}: {e}]"
        chunks.append(f"\n===== 第 {i} 页 =====\n{txt}")
    return "".join(chunks)


def main() -> int:
    for pdf in sorted(SRC.glob("*.pdf")):
        text = extract(pdf)
        out = DST / (pdf.stem + ".txt")
        out.write_text(text, encoding="utf-8")
        printable = sum(1 for c in text if c.isprintable() and not c.isspace())
        cjk = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
        print(f"{pdf.name}: {len(text)} 字符，CJK {cjk}，可打印 {printable} -> {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
