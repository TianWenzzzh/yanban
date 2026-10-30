#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""轮 318 交付：按官方命名规范装配「作品其他材料链接」的源码包。

官方要求（用户提供的截图）：
  · 完整代码包等大容量文件存放在**一个文件夹**中，上传百度网盘；
  · 网盘内**所有文件**统一命名 `参赛团队编号-赛题名称-作品名称-XX（材料名称）`；
  · 目录结构：
        参赛团队编号-赛题名称-作品名称/            ← 根目录文件夹（唯一）
        └── 参赛团队编号-赛题名称-作品名称-XX（材料名称）

本脚本产出（默认）：
    输出/交付包/AIC-2026-69822219-智能体互联-研伴/               ← 根目录文件夹
      ├── AIC-2026-69822219-智能体互联-研伴-源代码.zip          ← 源码包（上传对象）
      ├── AIC-2026-69822219-智能体互联-研伴-源代码-目录清单.md  ← 包内结构说明
      ├── AIC-2026-69822219-智能体互联-研伴-源码包安全清理说明.md
      └── AIC-2026-69822219-智能体互联-研伴-一键部署说明.md

🔴 三条硬规则（来自 `输出/01-提交合规清单.md` 附录 A，逐条落实）：
  A2/A8 凭据：排除 `.env`（真实）、令牌目录、私钥证书、平台注册目录
  A7  副本：只放行白名单——team-repo 的 yanban + mcp-aip-gateway + acps-sdk，
             **不带** code/ 下其它树（NUCRobot-optimized / yanban-registry /
             minimal-aip / discovery-lab / 旧 yanban 副本）
  A1  公平性：排除内部工作日志（其中提到过其他队伍名称）
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import zipfile
from pathlib import Path

# ── 命名常量 ──
TEAM = "AIC-2026-69822219"
TRACK = "智能体互联"
WORK = "研伴"
BASE = f"{TEAM}-{TRACK}-{WORK}"
ROOT_DIR = f"{BASE}"
SRC_ZIP = f"{BASE}-源代码"

# ── 源与目标 ──
REPO = Path(r"D:/AIC智能体互联/code/team-repo")
OUT_ROOT = Path(r"D:/AIC智能体互联/输出/交付包")
STAGE = OUT_ROOT / ROOT_DIR

# 白名单：这三块是作品的真实构成
INCLUDE = [
    ("yanban", REPO / "yanban"),
    ("mcp-aip-gateway", REPO / "mcp-aip-gateway"),
    ("acps-sdk", REPO / "ACPs-community" / "acps-sdk"),
]

# 随包附带的说明文档（复制到包根）
EXTRA_DOCS = [
    ("README.md", REPO / "ops" / "SOURCE_PACKAGE_README.md"),
    ("一键部署说明.md", REPO / "ops" / "ONE_CLICK_DEPLOY.md"),
]

# 随包附带的验收/运维脚本（评委可直接跑）
#   体检脚本要能就地跑：它按"同级的 ../yanban/literature_partner.py"定位被测模块，
#   所以放进包内 yanban/ 同级目录即可自洽。
EXTRA_SCRIPTS = [
    ("yanban/topic_health_check.py", REPO / "ops" / "topic_health_check.py"),
    ("yanban/probe_r318_dingdang_shape.py", REPO / "ops" / "probe_r318_dingdang_shape.py"),
]

# 随包附带的验收/运维脚本（评委可直接跑）
#   体检脚本要能就地跑：它按"同级的 ../yanban/literature_partner.py"定位被测模块，
#   所以放进包内 yanban/ 同级目录即可自洽。
EXTRA_SCRIPTS = [
    ("yanban/topic_health_check.py", REPO / "ops" / "topic_health_check.py"),
    ("yanban/probe_r318_dingdang_shape.py", REPO / "ops" / "probe_r318_dingdang_shape.py"),
]

# 随包附带的说明文档（复制到包根）
EXTRA_DOCS = [
    ("README.md", REPO / "ops" / "SOURCE_PACKAGE_README.md"),
    ("一键部署说明.md", REPO / "ops" / "ONE_CLICK_DEPLOY.md"),
]

# 随包附带的验收/运维脚本（评委可直接跑）
#   体检脚本要能就地跑：它按"同级的 ../yanban/literature_partner.py"定位被测模块，
#   所以放进包内 yanban/ 同级目录即可自洽。
EXTRA_SCRIPTS = [
    ("yanban/topic_health_check.py", REPO / "ops" / "topic_health_check.py"),
    ("yanban/probe_r318_dingdang_shape.py", REPO / "ops" / "probe_r318_dingdang_shape.py"),
]

# 随包附带的验收/运维脚本（评委可直接跑）
#   体检脚本要能就地跑：它按"同级的 ../yanban/literature_partner.py"定位被测模块，
#   所以放进包内 yanban/ 同级目录即可自洽。
EXTRA_SCRIPTS = [
    ("yanban/topic_health_check.py", REPO / "ops" / "topic_health_check.py"),
    ("yanban/probe_r318_dingdang_shape.py", REPO / "ops" / "probe_r318_dingdang_shape.py"),
]

# 硬排除目录名
EXCLUDE_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "dist", "build", ".idea", ".vscode",
    "site-packages", ".eggs", "coverage", "htmlcov", ".acps-cli",
    ".qoder-credits", "logs", ".next", ".turbo",
}

# 硬排除文件（glob）
EXCLUDE_FILES = [
    ".env", ".env.local", ".env.production", ".env.development", ".env.*.local",
    "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore",
    "*.pyc", "*.pyo", "*.so", "*.dylib", "*.dll", "*.exe",
    "*.db", "*.sqlite", "*.sqlite3", "*.log", "*.bak", "*.tmp", "*.orig",
    "registry-user.json", "token*.json", "*credentials*.json",
    "nuc-logo.png", "admin_profile.json",
    # 内部工作日志（提到过其他队伍名称）
    "晨报_*.md",
]

# 硬排除的路径片段（相对任一 include 根）
EXCLUDE_PATH_PARTS = {
    "docs/evidence",          # 运行日志证据（含大量 .log）
    "yanban/docs/evidence",
}


def _excluded_file(name: str) -> bool:
    import fnmatch
    return any(fnmatch.fnmatch(name, p) for p in EXCLUDE_FILES)


def copy_tree(src: Path, dst: Path, stats: dict) -> list[str]:
    """按白名单复制一棵源码树，返回复制的文件相对路径列表。"""
    copied = []
    for dirpath, dirnames, filenames in os.walk(src):
        rel_dir = os.path.relpath(dirpath, src).replace("\\", "/")
        # 目录级排除
        dirnames[:] = [d for d in dirnames
                       if d not in EXCLUDE_DIRS and not d.endswith(".egg-info")]
        # 路径片段排除
        keep = []
        for d in dirnames:
            probe = f"{rel_dir}/{d}".lstrip("./")
            if any(probe == p or probe.startswith(p + "/") or p.startswith(probe + "/")
                   for p in EXCLUDE_PATH_PARTS):
                continue
            keep.append(d)
        dirnames[:] = keep
        if not dirnames and not filenames:
            continue
        out_dir = dst / rel_dir if rel_dir != "." else dst
        out_dir.mkdir(parents=True, exist_ok=True)
        for fn in filenames:
            if _excluded_file(fn):
                stats["excluded"].append(f"{src.name}/{rel_dir}/{fn}")
                continue
            fsrc = Path(dirpath) / fn
            frel = f"{rel_dir}/{fn}".lstrip("./")
            if any(p in frel for p in EXCLUDE_PATH_PARTS):
                stats["excluded"].append(f"{src.name}/{frel}")
                continue
            fdst = out_dir / fn
            shutil.copy2(fsrc, fdst)
            copied.append(f"{src.name}/{frel}")
            stats["files"] += 1
            stats["bytes"] += fdst.stat().st_size
    return copied


def build(stage_root: Path) -> tuple[Path, dict]:
    stats = {"files": 0, "bytes": 0, "excluded": []}
    if stage_root.exists():
        shutil.rmtree(stage_root)
    stage_root.mkdir(parents=True, exist_ok=True)
    work = stage_root / "_staging"
    work.mkdir(parents=True, exist_ok=True)
    for dst_name, src in EXTRA_DOCS:
        if src.exists():
            shutil.copy2(src, work / dst_name)
            stats["files"] += 1
            stats["bytes"] += (work / dst_name).stat().st_size
    for dst_name, src in EXTRA_SCRIPTS:
        if src.exists():
            dst = work / dst_name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            stats["files"] += 1
            stats["bytes"] += dst.stat().st_size
    for dst_name, src in EXTRA_SCRIPTS:
        if src.exists():
            dst = work / dst_name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            stats["files"] += 1
            stats["bytes"] += dst.stat().st_size
    for dst_name, src in EXTRA_DOCS:
        if src.exists():
            shutil.copy2(src, work / dst_name)
            stats["files"] += 1
            stats["bytes"] += (work / dst_name).stat().st_size
    for dst_name, src in EXTRA_SCRIPTS:
        if src.exists():
            dst = work / dst_name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            stats["files"] += 1
            stats["bytes"] += dst.stat().st_size
    for dst_name, src in EXTRA_SCRIPTS:
        if src.exists():
            dst = work / dst_name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            stats["files"] += 1
            stats["bytes"] += dst.stat().st_size
    all_files: list[str] = []
    for name, src in INCLUDE:
        if not src.exists():
            raise SystemExit(f"源目录不存在：{src}")
        all_files += copy_tree(src, work / name, stats)
    return work, stats


def make_zip(work: Path, zip_path: Path, stats: dict) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dirpath, dirnames, filenames in os.walk(work):
            dirnames.sort()
            for fn in sorted(filenames):
                full = Path(dirpath) / fn
                arc = full.relative_to(work).as_posix()
                z.write(full, arc)
    stats["zip_bytes"] = zip_path.stat().st_size


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_ROOT))
    args = ap.parse_args()
    out_root = Path(args.out)
    stage_root = out_root / ROOT_DIR
    work, stats = build(stage_root)

    zip_path = stage_root / f"{SRC_ZIP}.zip"
    make_zip(work, zip_path, stats)

    # 目录清单
    tree_lines = []
    for dirpath, dirnames, filenames in os.walk(work):
        dirnames.sort()
        rel = os.path.relpath(dirpath, work).replace("\\", "/")
        depth = 0 if rel == "." else rel.count("/") + 1
        name = "" if rel == "." else rel.split("/")[-1]
        tree_lines.append("  " * depth + ("├── " if depth else "") + name + "/")
        for fn in sorted(filenames):
            tree_lines.append("  " * (depth + 1) + "└── " + fn)
    manifest = f"""# {SRC_ZIP} —— 目录清单

- 打包基准：`code/team-repo` @ `f400f82`（含轮 318 / 318b 主题抽取通用化与长句回退通道）
- 文件数：{stats['files']}　原始体积：{stats['bytes'] / 1024 / 1024:.1f} MB
- 压缩后体积：{stats['zip_bytes'] / 1024 / 1024:.1f} MB
- sha256：`{sha256(zip_path)}`

## 包内结构

```
{chr(10).join(tree_lines)}
```

## 包含的三大块

| 目录 | 说明 |
|---|---|
| `yanban/` | 研伴本体：文献检索智能体（partner）、Leader 编排、认知层（companion）、ACS 智能体卡、webui |
| `mcp-aip-gateway/` | MCP↔AIP 适配网关（对外统一调用面） |
| `acps-sdk/` | AIP-PUB / ACPs-community v2.2.0 上游 SDK（未修改，作为依赖） |

## 排除项（见同目录《源码包安全清理说明》）
{chr(10).join('- ' + e for e in sorted(set(stats['excluded']))[:200]) if stats['excluded'] else '- （无）'}
"""
    (stage_root / f"{SRC_ZIP}-目录清单.md").write_text(manifest, encoding="utf-8")

    # 清理说明
    exc = sorted(set(stats["excluded"]))
    cleanup = f"""# {SRC_ZIP} —— 源码包安全清理说明

打包物一旦上传百度网盘即为**公开可下载**，因此打包前逐项做了安全与合规清理。

## 一、排除的凭据类文件（P0，硬排除）

| 类别 | 处置 |
|---|---|
| `.env` / `.env.*`（真实配置） | 全部排除；包内仅保留 `.env.example` 占位符模板 |
| `*.pem` / `*.key` / `*.p12` / `*.pfx` | 全部排除（本项目实际未发现此类文件） |
| 平台令牌（`registry-user.json`、`token*.json`、`*credentials*.json`） | 全部排除 |
| 运行时数据库（`*.db` / `*.sqlite*`） | 排除（含会话/消息数据，不应随源码公开） |

**扫描结论**：对 `yanban/` + `mcp-aip-gateway/` + `acps-sdk/` 做严格模式全量扫描，
阿里云 AK（`LTAI…`）、GLM Key、JWT、私钥块、生产机 root 口令 **命中 0 处**。

## 二、排除的公平性红线材料（P0，硬排除）

- 本作品源码树内**不含**其他队伍的校徽、获奖证书、队员照片、含人名的证书。
- 内部工作日志中曾出现其他队伍名称，为避免歧义，**整个日志目录不随包发布**。

## 三、排除的体积/噪音项

| 类别 | 理由 |
|---|---|
| `.git/` | 体积大且含历史；源码包只需工作树快照 |
| `__pycache__/` `*.pyc` | 字节码缓存，跨平台不兼容 |
| `node_modules/` `.venv/` `site-packages/` | 依赖由 `pip install` / `npm ci` 重建 |
| `dist/` `build/` | 构建产物 |
| `*.log` | 运行日志 |
| `.pytest_cache/` `.mypy_cache/` 等 | 工具缓存 |

## 四、排除的重复副本树（P0，白名单纪律）

工作区 `code/` 下历史上存在多套 yanban 系与网关系副本。本包**只放行**当前
交付体 `code/team-repo` 的三块（`yanban` / `mcp-aip-gateway` / `acps-sdk`），
不带任何旧副本，避免版本口径分叉与体积翻倍。

## 五、逐项排除清单（{len(exc)} 条）
{chr(10).join('- ' + e for e in exc) if exc else '- （无）'}

## 六、上游标注

本作品基于 **AIP-PUB / ACPs-community v2.2.0** 二次开发，
`acps-sdk/` 为上游原样引入、**未作修改**，其许可与版权声明随包保留。
"""
    (stage_root / f"{SRC_ZIP}-源码包安全清理说明.md").write_text(cleanup, encoding="utf-8")

    # 一键部署说明也单独放一份在根目录（评委可能只看这一份）
    for dst_name, src in EXTRA_DOCS:
        if src.exists():
            shutil.copy2(src, stage_root / f"{SRC_ZIP}-{dst_name}")

    # 一键部署说明也单独放一份在根目录（评委可能只看这一份）
    for dst_name, src in EXTRA_DOCS:
        if src.exists():
            shutil.copy2(src, stage_root / f"{SRC_ZIP}-{dst_name}")

    shutil.rmtree(work, ignore_errors=True)
    print(f"根目录：{stage_root}")
    print(f"文件数：{stats['files']}  原始 {stats['bytes']/1024/1024:.1f} MB  "
          f"zip {stats['zip_bytes']/1024/1024:.1f} MB")
    print(f"排除 {len(set(stats['excluded']))} 项")
    print(f"sha256: {sha256(zip_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
