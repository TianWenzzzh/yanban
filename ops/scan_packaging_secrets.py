#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""轮 318 交付：源码包打包前的**敏感信息与公平性红线扫描**（只读）。

为什么先扫：打包物一旦上传百度网盘就是**公开可下载**的，
密钥/令牌/私钥/校徽一旦漏进去，撤销成本远高于现在的几分钟。

扫三类：
  A. 凭据：.env / AK-SK / token / 私钥 / 口令
  B. 公平性红线：校名/校徽/获奖证书/队员照片/真实姓名（其他队伍的东西）
  C. 机器特定路径与运行时噪音：应排除但不该算作泄露

用法：
    python scan_packaging_secrets.py <打包根目录> [<另一个目录> ...]
退出码：0 = 未发现必须排除的敏感项；1 = 发现（清单已打印）。
"""
from __future__ import annotations

import os
import re
import sys

# ── 必须排除的目录名/文件名 ──
EXCLUDE_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "dist", "build", ".idea", ".vscode",
    "site-packages", ".eggs", "*.egg-info", "coverage", "htmlcov",
    ".acps-cli", ".qoder-credits", "logs",
}
EXCLUDE_FILE_PATTERNS = [
    ".env", ".env.local", ".env.production", ".env.development",
    "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore",
    "*.pyc", "*.pyo", "*.so", "*.dylib", "*.dll", "*.exe",
    "*.db", "*.sqlite", "*.sqlite3", "*.log", "*.bak", "*.tmp",
    "registry-user.json", "token*.json", "*credentials*.json",
    "nuc-logo.png", "admin_profile.json",
]

# ── 凭据内容特征 ──
SECRET_PATTERNS = [
    ("阿里云 AK", re.compile(r"\bLTAI[A-Za-z0-9]{12,}\b")),
    ("阿里云 SK", re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]{30}(?![A-Za-z0-9])")),
    ("GLM/Zhipu Key", re.compile(r"\b[0-9a-f]{8}\.[0-9a-f]{4}\.[0-9a-f]{4}\.[0-9a-f]{4}\.[0-9a-f]{4}\.[0-9a-f]{12}\b")),
    ("Supabase anon", re.compile(r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\b")),
    ("JWT token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("私钥块", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("口令赋值", re.compile(r"(?i)\b(password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|secret[_-]?key)\s*[=:]\s*['\"]?[^\s'\"]{8,}")),
    ("生产机口令", re.compile(r"(?i)\bDEPLOY_PASSWORD\s*=\s*\S+")),
]
# 这些赋值在示例文件里是合规的（占位符）
SAFE_CONTEXT = re.compile(
    r"(?i)(example|placeholder|your[_-]?|xxx|<[^>]+>|changeme|dummy|sample|test[_-]?key|填|示例|占位)")

# ── 公平性红线（别的队伍的东西）──
FAIRNESS_PATTERNS = [
    ("校名", re.compile(r"(?i)\b(NUCR|北方工业|北工|NUC|NUCRobot)\b")),
    ("证书/获奖", re.compile(r"(?i)(获奖证书|一等奖|二等奖|三等奖|优秀奖|competition award|certificate)")),
]
FAIRNESS_FILES = ["nuc-logo.png", "admin_profile.json", "证书", "获奖"]

TEXT_EXT = {".py", ".md", ".txt", ".json", ".yml", ".yaml", ".toml", ".sh",
            ".js", ".ts", ".html", ".css", ".ini", ".cfg", ".env", ".example",
            ".sql", ".xml", ".conf"}


def should_skip_dir(name: str) -> bool:
    return name in EXCLUDE_DIRS or name.endswith(".egg-info")


def should_skip_file(name: str) -> bool:
    import fnmatch
    for pat in EXCLUDE_FILE_PATTERNS:
        if fnmatch.fnmatch(name, pat):
            return True
    return False


def scan(root: str) -> tuple[list, list, dict]:
    findings = []
    fairness = []
    stats = {"files": 0, "bytes": 0, "dirs": 0}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not should_skip_dir(d)]
        stats["dirs"] += 1
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            rel = os.path.relpath(fp, root)
            try:
                size = os.path.getsize(fp)
            except OSError:
                continue
            stats["files"] += 1
            stats["bytes"] += size
            base = os.path.basename(fn)
            for kw in FAIRNESS_FILES:
                if kw in base or kw in rel:
                    fairness.append((rel, f"文件名含公平性关键词「{kw}」"))
            if should_skip_file(base):
                findings.append((rel, "文件名命中排除模式（凭据/运行时/二进制）"))
                continue
            if os.path.splitext(base)[1].lower() not in TEXT_EXT:
                continue
            try:
                with open(fp, "r", encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError:
                continue
            for label, pat in SECRET_PATTERNS:
                for m in pat.finditer(text):
                    seg = text[max(0, m.start() - 40): m.end() + 10]
                    if SAFE_CONTEXT.search(seg):
                        continue
                    line = text.count("\n", 0, m.start()) + 1
                    findings.append((f"{rel}:{line}", f"{label} 命中 → {m.group(0)[:48]!r}"))
                    break
            for label, pat in FAIRNESS_PATTERNS:
                for m in pat.finditer(text):
                    line = text.count("\n", 0, m.start()) + 1
                    fairness.append((f"{rel}:{line}", f"{label} 命中 → {m.group(0)[:40]!r}"))
                    break
    return findings, fairness, stats


def main() -> int:
    roots = sys.argv[1:] or ["."]
    total_f = total_fair = 0
    for root in roots:
        f, fair, st = scan(root)
        print(f"\n=== {root} ===")
        print(f"  扫描文件 {st['files']} 个 / {st['bytes']/1024/1024:.1f} MB / {st['dirs']} 目录")
        print(f"  凭据类命中 {len(f)}，公平性命中 {len(fair)}")
        for r, why in f[:60]:
            print(f"    [凭据] {r}  {why}")
        for r, why in fair[:40]:
            print(f"    [公平] {r}  {why}")
        total_f += len(f)
        total_fair += len(fair)
    print("\n=== 结论 ===")
    if total_f:
        print(f"🔴 发现 {total_f} 处凭据类命中 —— 必须排除或脱敏后才能打包")
    else:
        print("✅ 未发现凭据类命中")
    if total_fair:
        print(f"🔴 发现 {total_fair} 处公平性命中 —— 必须确认是否涉及其他队伍材料")
    else:
        print("✅ 未发现公平性命中")
    return 1 if (total_f or total_fair) else 0


if __name__ == "__main__":
    sys.exit(main())
