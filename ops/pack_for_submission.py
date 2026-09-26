#!/usr/bin/env python3
"""参赛网盘安全打包工具（白名单复制式，绝不删除/改动源文件）。

用途：把 AIC 参赛源码安全整理成可上传百度网盘的目录，默认剔除全部 P0/P1 风险物
     （公平性红线物、真实密钥、凭据、运行时噪音），并产出可审计的 packspec.json。

设计原则：
  * 源目录**只读**：一切产物写入目标目录，源树零改动。
  * 白名单放行：只有显式列入 INCLUDE 的顶层目录会进入交付包。
  * 排除理由可追溯：每条排除规则映射到 QA 审计报告的问题编号。

用法：
  python pack_for_submission.py                       # 默认 dry-run，只出报告
  python pack_for_submission.py --apply               # 真正复制到输出目录
  python pack_for_submission.py --team-no AIC2026-00001 --work-name 研伴
  python pack_for_submission.py --include-git         # 连 .git 一起打包（体积↑，可佐证演进）
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------- 配置

WORKSPACE = Path(__file__).resolve().parent.parent.parent  # .../AIC智能体迁移包
CODE = WORKSPACE / "code"
OUT_ROOT = WORKSPACE / "输出" / "打包"

#: 官方命名规范：参赛团队编号-赛题名称-作品名称
TRACK_NAME_DEFAULT = "智能体互联"

#: 源码包白名单（QA A-07 / PM A7：只放行这两个仓，其余全部排除）
INCLUDE_TOP_DIRS = ("yanban", "mcp-aip-gateway")

#: 排除的目录名（任意层级命中即整棵剪掉）
EXCLUDE_DIR_NAMES = {
    ".venv",           # 虚拟环境，跨平台不可复用（QA D-02）
    "__pycache__",     # 字节码缓存
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",    # 179MB（QA D-02）
    ".gradle",
    ".idea",
    ".vscode",
    "secrets",         # 平台凭据输出目录（QA B-03 / PM A8）
    "tokens",          # 平台令牌（QA B-03）
    ".acps-cli",       # 平台 CLI 凭据存储（QA B-03 / PM A8）
}

#: 排除的目录（相对 code/ 的路径，整目录剔除，理由各不相同）
EXCLUDE_DIR_PATHS = {
    "yanban/logs",                 # 运行时 AMP/服务日志，含本机信息（QA D-02）
    "yanban/webui/node_modules",
    "mcp-aip-gateway/logs",
}

#: 排除的文件名（精确匹配；.env.example 不受影响）
EXCLUDE_FILE_NAMES = {
    ".env",                # 真实密钥（QA B-01 / B-02：4 处实测存在）
    ".DS_Store",
    "Thumbs.db",
    "desktop.ini",
    "*.pyc",               # 用 fnmatch 处理
    "*.pyo",
    "*.pem",               # 私钥/证书（QA B-03）
    "*.key",
    "*.crt",
    "*.cer",
    "*.p12",
    "*.pfx",
    "*.token",
    "*_token.json",        # registry-user.json 等（QA B-03）
    "credentials*.json",
    "*.log",               # 运行日志（含本机路径/端口，QA B-05）
    "_req.json",           # 本地调试残留
    "_task.json",
    "dev.log",
}

#: 显式排除的文件（相对 code/ 路径 + 理由），用于清单可读性
EXCLUDE_FILE_PATHS = {
    "NIGHT-RUN-PROMPT.md": "含梧桐账号口令（QA B-04 / PM A7）",
    "submit.json": "本地调试请求残留",
    "disc.json": "本地调试请求残留",
    "PROGRESS-20260905.md": "内部冲刺记录，非对外材料（QA B-05）",
    "ACPs-community-issues-draft.md": "Issue 草稿属内部工作文档，提交以 GitHub 实际 Issue 为准（QA E-02）",
}

#: 允许保留的例外（在上述规则之上放行）
KEEP_EXCEPTIONS = {
    ".env.example",   # 一键部署必需的配置模板（QA 建议）
    "dist",           # leader 容器静态托管 webui/dist 需要（code/.dockerignore 同款注释）
}

#: .git 是否随包（默认不带；开源发布时建议带，git 全历史密钥扫描已零命中）
INCLUDE_GIT_DEFAULT = False


# ---------------------------------------------------------------- 实现


@dataclass
class Stats:
    scanned: int = 0
    kept: int = 0
    excluded: int = 0
    src_bytes: int = 0
    dst_bytes: int = 0
    by_rule: dict[str, dict] = field(default_factory=dict)

    def note(self, rule: str, reason: str, path: Path, size: int) -> None:
        entry = self.by_rule.setdefault(rule, {"reason": reason, "count": 0, "bytes": 0, "samples": []})
        entry["count"] += 1
        entry["bytes"] += size
        if len(entry["samples"]) < 5:
            entry["samples"].append(str(path))


def _match(name: str, patterns: set[str]) -> bool:
    import fnmatch

    return any(fnmatch.fnmatch(name, p) for p in patterns)


def is_excluded(rel: Path, name: str, is_dir: bool) -> tuple[bool, str, str]:
    """返回 (是否排除, 规则名, 理由)。rel 为相对 code/ 的路径。"""
    # 目录规则
    if is_dir:
        if name in EXCLUDE_DIR_NAMES:
            return True, f"dir-name:{name}", "运行时噪音或凭据目录（QA B-03/D-02）"
        rp = rel.as_posix()
        if rp in EXCLUDE_DIR_PATHS:
            return True, f"dir-path:{rp}", "运行时日志或噪音目录（QA D-02）"
        if name == ".git" and not INCLUDE_GIT:
            return True, "dir-name:.git", "默认不随包；开源发布可加 --include-git（历史已扫零密钥）"
        return False, "", ""

    # 文件规则
    if name == ".env":
        return True, "file:.env", "真实密钥（QA B-01/B-02，实测 4 处）"
    if name in KEEP_EXCEPTIONS or _match(name, KEEP_EXCEPTIONS):
        return False, "", ""
    if rel.as_posix() in EXCLUDE_FILE_PATHS:
        return True, f"file-path:{rel.as_posix()}", EXCLUDE_FILE_PATHS[rel.as_posix()]
    if _match(name, EXCLUDE_FILE_NAMES):
        return True, f"file-pattern:{name}", "密钥/证书/日志/调试残留（QA B-01/B-03/D-02）"
    return False, "", ""


def main() -> int:
    global INCLUDE_GIT

    ap = argparse.ArgumentParser(description="AIC 参赛网盘安全打包（白名单复制式）")
    ap.add_argument("--apply", action="store_true", help="真正复制（默认 dry-run 只出报告）")
    ap.add_argument("--team-no", default="{团队编号}", help="参赛团队编号（报名系统获取）")
    ap.add_argument("--track-name", default=TRACK_NAME_DEFAULT)
    ap.add_argument("--work-name", default="{作品名称}", help="作品名称（定稿后填；含「：」会自动转「-」）")
    ap.add_argument("--include-git", action="store_true", help="连 .git 一起打包（默认否）")
    ap.add_argument("--out", default=None, help="自定义输出根目录")
    args = ap.parse_args()
    INCLUDE_GIT = args.include_git

    work_name = args.work_name.replace("：", "-").replace(":", "-")
    base = f"{args.team_no}-{args.track_name}-{work_name}"
    dest_root = Path(args.out) if args.out else OUT_ROOT
    dest = dest_root / base

    print(f"模式：{'APPLY（复制）' if args.apply else 'DRY-RUN（只报告）'}")
    print(f"源：{CODE}")
    print(f"目标：{dest}\n")

    st = Stats()
    plan: list[tuple[Path, Path]] = []

    for top in INCLUDE_TOP_DIRS:
        src_top = CODE / top
        if not src_top.is_dir():
            print(f"⚠️  白名单目录不存在：{src_top}")
            continue

        # os.walk + 剪枝：目录被排除时整棵子树不再进入（rglob 无法做到）
        for root, dirs, files in os.walk(src_top):
            root_path = Path(root)
            rel_root_from_code = root_path.relative_to(CODE)

            # 1) 剪掉被排除的子目录
            kept_dirs = []
            for d in sorted(dirs):
                rel_d = rel_root_from_code / d
                hit, rule, reason = is_excluded(rel_d, d, True)
                if hit:
                    st.scanned += 1
                    st.excluded += 1
                    st.note(rule, reason, rel_d, 0)
                else:
                    kept_dirs.append(d)
            dirs[:] = kept_dirs

            # 2) 处理当前目录下的文件
            for f in sorted(files):
                p = root_path / f
                rel_from_code = p.relative_to(CODE)
                rel_in_pkg = p.relative_to(src_top)
                target = dest / top / rel_in_pkg
                st.scanned += 1

                size = p.stat().st_size
                st.src_bytes += size
                hit, rule, reason = is_excluded(rel_from_code, f, False)
                if hit:
                    st.excluded += 1
                    st.note(rule, reason, rel_from_code, size)
                    continue
                st.kept += 1
                st.dst_bytes += size
                plan.append((p, target))

    # ---- 汇总
    mb = lambda n: f"{n / 1024 / 1024:.1f} MB"  # noqa: E731
    print("═" * 72)
    print(f"扫描文件/目录：{st.scanned}")
    print(f"  放行：{st.kept}  ({mb(st.dst_bytes)})")
    print(f"  排除：{st.excluded}")
    print(f"  源体积（仅文件）：{mb(st.src_bytes)}")
    print(f"  包内体积（预估）：{mb(st.dst_bytes)}")
    print("\n排除明细（按规则聚合）：")
    for rule, info in sorted(st.by_rule.items(), key=lambda kv: -kv[1]["count"]):
        print(f"  [{info['count']:>5}] {mb(info['bytes']):>10}  {rule}")
        print(f"           理由：{info['reason']}")
        for s in info["samples"]:
            print(f"             · {s}")

    # ---- packspec.json
    packspec = {
        "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "mode": "apply" if args.apply else "dry-run",
        "source": str(CODE),
        "destination": str(dest),
        "whitelist_top_dirs": list(INCLUDE_TOP_DIRS),
        "naming": {
            "team_no": args.team_no,
            "track_name": args.track_name,
            "work_name": work_name,
            "base": base,
            "official_rule": "参赛团队编号-赛题名称-作品名称-XX（材料名称）",
        },
        "totals": {
            "scanned": st.scanned,
            "kept": st.kept,
            "excluded": st.excluded,
            "src_bytes": st.src_bytes,
            "dst_bytes": st.dst_bytes,
        },
        "exclusion_rules": st.by_rule,
        "provenance_notes": {
            "git_history_secret_scan": "code/yanban 与 code/mcp-aip-gateway 全历史密钥扫描零命中（QA A-10）→ 开源发布无需 rewrite history",
            "upstream_dependency": "基于 AIP-PUB/ACPs-community v2.2.0 二次开发（QA E-02；须在 README/技术方案显式标注）",
            "dist_kept_reason": "leader 容器静态托管 webui/dist 需要它，缺则一键部署加分项不可复现（code/.dockerignore 同款注释）",
            "env_example_kept": ".env.example 保留（一键部署配置模板）；真实 .env 全部剔除",
        },
        "reuse_vs_selfdev_reminder": "交付材料必须区分「原生代码复用模块」与「自主开发创新模块」（附件2 三.2；QA E-01）",
    }
    packspec_path = WORKSPACE / "输出" / "证据" / "packspec.json"
    packspec_path.parent.mkdir(parents=True, exist_ok=True)
    packspec_path.write_text(json.dumps(packspec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ packspec 已写入：{packspec_path}")

    # ---- 执行复制
    if args.apply:
        print("\n开始复制…")
        copied = 0
        for src, dst in plan:
            if src.is_dir():
                dst.mkdir(parents=True, exist_ok=True)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
        print(f"✅ 已复制 {copied} 个文件到 {dest}")

        # 打包后安全复检：目标目录内不允许再出现任何真实 .env / 密钥
        leaks = []
        for p in dest.rglob("*"):
            if p.is_file() and (p.name == ".env" or p.suffix in {".pem", ".key", ".crt"}):
                leaks.append(str(p))
        if leaks:
            print("❌ 打包后复检发现疑似密钥文件：")
            for x in leaks:
                print(f"   {x}")
            return 2
        print("✅ 打包后复检通过：无 .env / .pem / .key / .crt")
    else:
        print("\n（dry-run，未写盘。加 --apply 执行复制。）")

    return 0


if __name__ == "__main__":
    sys.exit(main())
