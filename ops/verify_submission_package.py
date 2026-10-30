#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""轮 318 交付：源码包**产物侧**终检（独立于打包脚本，从成品反向验）。

为什么要单独一个脚本：打包脚本自己说"成功"不算数。这个脚本
  1. 只看产物目录与 zip，不碰源树；
  2. 按官方命名/目录规范逐条比对；
  3. 对 zip 内容做敏感信息复扫（防止打包脚本的排除规则有漏）；
  4. **解压到临时目录实跑**，验证包不是"看起来完整"的死包；
  5. 输出可贴进验收记录的 sha256 与逐项结论。

用法：python verify_submission_package.py [产物根目录]
退出码：0 = 全部通过；1 = 有未通过项。
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TEAM = "AIC-2026-69822219"
TRACK = "智能体互联"
WORK = "研伴"
BASE = f"{TEAM}-{TRACK}-{WORK}"
ROOT_DIR = f"{BASE}"
SRC_NAME = f"{BASE}-源代码"

DEFAULT_ROOT = Path(r"D:/AIC智能体互联/输出/交付包")

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_ROOT
    stage = root / ROOT_DIR

    # ── 1. 目录与命名 ──
    check("根目录文件夹命名", stage.is_dir(), f"{ROOT_DIR}/")
    if not stage.is_dir():
        _report()
        return 1
    files = sorted(p.name for p in stage.iterdir() if p.is_file())
    dirs = sorted(p.name for p in stage.iterdir() if p.is_dir())
    check("根目录下只有一个文件夹", len(dirs) == 0,
          f"实际文件夹：{dirs}" if dirs else "（无子文件夹，符合『根目录文件夹』内直接放文件）")

    zip_path = stage / f"{SRC_NAME}.zip"
    check("源码包文件存在", zip_path.exists(), f"{SRC_NAME}.zip")
    if not zip_path.exists():
        _report()
        return 1

    # 所有文件必须符合 `团队编号-赛题名称-作品名称-XX（材料名称）`
    bad_names = [f for f in files if not f.startswith(BASE + "-")]
    check("所有文件名前缀符合规范", not bad_names, f"违例：{bad_names}" if bad_names else "全部符合")
    check("存在 -源代码 命名的文件",
          any(f.startswith(SRC_NAME) for f in files), f"{SRC_NAME}.zip")

    # ── 2. zip 结构 ──
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        bad = z.testzip()
        check("zip 完整性（CRC 全通）", bad is None, f"损坏项：{bad}" if bad else "无损坏")
        tops = sorted({n.split("/")[0] for n in names if n})
        for t in ("yanban", "mcp-aip-gateway", "acps-sdk"):
            check(f"含三大块 {t}/", t in tops, "")
        for must in ("yanban/acs/acs-literature.json", "yanban/docker-compose.yml",
                     "yanban/Dockerfile.partner", "yanban/README.md", "yanban/LICENSE",
                     "yanban/topic_health_check.py", "README.md", "一键部署说明.md",
                     "acps-sdk/LICENSE", "mcp-aip-gateway/LICENSE"):
            check(f"含关键文件 {must}", any(n == must or n.startswith(must + "/") for n in names), "")

        # ── 3. 敏感信息复扫（产物侧） ──
        forbidden = {
            r"(^|/)\.env$": "真实 .env",
            r"(^|/)\.env\.(local|production|development)$": "真实 .env.*",
            r"\.pem$": "私钥/证书",
            r"\.key$": "私钥",
            r"\.p12$|\.pfx$": "密钥库",
            r"\.db$|\.sqlite3?$": "运行时数据库",
            r"\.log$": "运行日志",
            r"__pycache__": "字节码缓存",
            r"node_modules": "依赖目录",
            r"(^|/)\.git/": "git 历史",
            r"registry-user\.json": "平台令牌",
            r"晨报_": "内部工作日志",
            r"nuc-logo|admin_profile": "他队材料",
        }
        for pat, label in forbidden.items():
            hits = [n for n in names if re.search(pat, n)]
            check(f"排除 {label}", not hits, f"残留：{hits[:3]}" if hits else "")

        # 凭据内容扫描
        secret_pats = [
            ("阿里云AK", re.compile(rb"\bLTAI[A-Za-z0-9]{12,}\b")),
            # 只认**真实**私钥块：PEM 头后必须跟 base64 负载。
            # 文档字符串里的格式说明（`-----BEGIN PRIVATE KEY-----\n...`）不算。
            ("私钥块", re.compile(
                rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----\s*"
                rb"[A-Za-z0-9+/=]{100,}")),
            ("JWT", re.compile(rb"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
        ]
        leaked = []
        for n in names:
            if n.endswith("/"):
                continue
            try:
                data = z.read(n)
            except Exception:
                continue
            if len(data) > 3_000_000:
                continue
            for label, pat in secret_pats:
                if pat.search(data):
                    leaked.append(f"{n}({label})")
                    break
        check("zip 内无凭据内容", not leaked, f"发现：{leaked[:5]}" if leaked else "扫描 0 命中")

        # 保留 .env.example（合规）
        check("保留 .env.example 模板",
              any(n.endswith(".env.example") for n in names), "")

    # ── 4. 解压实跑（证明包不是死包） ──
    tmp = Path(tempfile.mkdtemp(prefix="pkgverify_"))
    try:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(tmp)
        yanban = tmp / "yanban"
        sdk = tmp / "acps-sdk"
        # 语法
        py = sys.executable
        r = subprocess.run([py, "-m", "py_compile", str(yanban / "literature_partner.py"),
                            str(yanban / "leader.py")],
                           capture_output=True, text=True, timeout=180)
        check("解压后核心模块语法通过", r.returncode == 0, r.stderr[-200:] if r.returncode else "")
        # 体检
        env = dict(os.environ, PYTHONPATH=str(sdk))
        r = subprocess.run([py, "topic_health_check.py"], cwd=str(yanban),
                           capture_output=True, text=True, timeout=300, env=env)
        ok = "PASS 33/33" in r.stdout
        check("解压后就地跑体检 33/33", ok,
              (r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr[-200:]))
        # 主题抽取抽查
        r = subprocess.run(
            [py, "-c",
             "import asyncio,sys;sys.path.insert(0,'.');import literature_partner as lp;"
             "print(asyncio.run(lp._extract_topic('帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展')))"],
            cwd=str(yanban), capture_output=True, text=True, timeout=180,
            env=dict(os.environ, PYTHONPATH=str(sdk)))
        check("长句回退通道在包内生效", "联邦学习" in r.stdout, r.stdout.strip() or r.stderr[-150:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ── 5. 体积与哈希 ──
    size_mb = zip_path.stat().st_size / 1024 / 1024
    check("体积在网盘可接受范围（<100MB）", size_mb < 100, f"{size_mb:.2f} MB")
    digest = sha256(zip_path)
    check("可产出 sha256 校验值", bool(digest), digest)

    _report()
    print(f"\nzip sha256 = {digest}")
    print(f"zip 大小   = {size_mb:.2f} MB")
    return 0 if all(ok for _, ok, _ in results) else 1


def _report() -> None:
    print("=" * 78)
    passed = sum(1 for _, ok, _ in results if ok)
    for name, ok, detail in results:
        mark = "✅" if ok else "❌"
        line = f"{mark} {name}"
        if detail and not ok:
            line += f"  —— {detail}"
        elif detail and ok and name.startswith(("排除", "体积", "所有文件")):
            line += f"  （{detail}）"
        print(line)
    print("-" * 78)
    print(f"通过 {passed}/{len(results)}")
    if passed != len(results):
        print("❌ 存在未通过项 —— 不可提交")


if __name__ == "__main__":
    sys.exit(main())
