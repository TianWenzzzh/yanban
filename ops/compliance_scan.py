"""交付材料合规机械扫描（交叉验证用）。

扫描项：学校线索 / 凭据泄漏 / 内网地址 / 绝对化表述 / 证据错位 / 人名。
输出：命中清单，供人工判定。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"E:\AIC智能体迁移包")
TARGETS = [
    ROOT / "code" / "yanban",
    ROOT / "code" / "mcp-aip-gateway",
    ROOT / "code" / "team-repo",
    ROOT / "code" / "yanban-registry",
    ROOT / "docs",
]
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", "logs", ".workbuddy"}
EXTS = {".md", ".txt", ".html", ".json", ".toml", ".py", ".sh", ".yml", ".yaml"}

PATTERNS: list[tuple[str, str, str]] = [
    ("P0-学校线索", "校名关键词", r"(?<!北京邮电)大学|学院|校徽|LOGO|教务处|研究生院"),
    ("P0-学校线索", "教育域名邮箱", r"[\w.+-]+@[\w.-]*\.edu\.cn"),
    ("P0-学校线索", "指导教师表述", r"指导教师|指导老师|导师(?!模型)|指导教授"),
    ("P0-凭据", "疑似密钥赋值", r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|secret|password|passwd|macKey|private[_-]?key)\s*[:=]\s*[\"']?[A-Za-z0-9_\-\.]{16,}"),
    ("P0-凭据", "私钥块", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("P0-凭据", "Bearer/Token 字面量", r"(?i)bearer\s+[A-Za-z0-9_\-\.]{20,}"),
    ("P1-网络", "内网地址", r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"),
    ("P1-网络", "本机绝对路径", r"[A-Za-z]:\\\\(?:Users|code|AIC)|/home/\w+/|D:\\\\code"),
    ("P1-隐私", "手机号", r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    ("P1-隐私", "QQ/群号", r"(?<!\d)\d{9,11}(?!\d)"),
    ("P1-夸大", "绝对化表述", r"业界首创|全球领先|国内领先|行业第一|完全兼容|100%\s*(?:准确|正确|通过|成功)|绝对|最优解|零缺陷"),
    ("P2-证据错位", "自建台冒充平台", r"(?<!自建)工作台.{0,8}梧桐|梧桐.{0,6}工作台|研板工作台"),
    ("P2-证据错位", "本地日志当平台数据", r"平台后台访问数据|后台访问量|访问频次排行"),
    ("P2-人名", "真实姓名线索", r"石建全|天问|TianWen|TianWenzzzh|队长"),
]

HITS: list[dict] = []


def scan_file(p: Path) -> None:
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    lines = text.splitlines()
    for level, label, pat in PATTERNS:
        rx = re.compile(pat)
        for i, line in enumerate(lines, 1):
            m = rx.search(line)
            if not m:
                continue
            HITS.append({
                "level": level, "label": label,
                "file": str(p.relative_to(ROOT)),
                "line": i,
                "match": m.group(0)[:60],
                "context": line.strip()[:160],
            })


def main() -> int:
    for base in TARGETS:
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in EXTS:
                continue
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            if p.stat().st_size > 2_000_000:
                continue
            scan_file(p)

    by_level: dict[str, int] = {}
    by_label: dict[str, int] = {}
    for h in HITS:
        by_level[h["level"]] = by_level.get(h["level"], 0) + 1
        by_label[h["label"]] = by_label.get(h["label"], 0) + 1

    print(f"总命中 {len(HITS)} 处")
    print("按等级：", json.dumps(by_level, ensure_ascii=False))
    print("按类型：", json.dumps(by_label, ensure_ascii=False))
    print()

    for h in sorted(HITS, key=lambda x: (x["level"], x["label"], x["file"], x["line"])):
        if h["label"] in ("QQ/群号", "真实姓名线索", "学校线索".replace("线索", "")) and h["level"] != "P0":
            continue
        print(f"[{h['level']}] {h['label']:14} {h['file']}:{h['line']}  «{h['match']}»")
        print(f"          {h['context']}")

    out = ROOT / "输出" / "证据" / "compliance_scan_raw.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(HITS, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n原始命中已落盘：{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
