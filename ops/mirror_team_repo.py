"""把 code/yanban 的已跟踪文件镜像到 code/team-repo/yanban（不含 .venv/dist 等未跟踪物）。

用法：python 输出/scripts/mirror_team_repo.py [--delete]
--delete 才移除源仓已不再跟踪的镜像文件；默认只报告，避免误删队友在该仓的改动。

`data/yanban.db` 是**已跟踪**的（原脚本 docstring 曾声称 data 不在镜像范围内，这句话是错的），
而它在源仓里每跑一次探针就多攒几十个探针项目 —— 镜像过去就等于把线上库的漂移推给队友。
所以它列在 SKIP 里：不拷，且拷完立刻把镜像仓里那份还原回 HEAD，还原不掉就 RC=2 报警。
"""
from __future__ import annotations

import argparse
import pathlib
import shutil
import subprocess
import sys

SRC = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"
DST_ROOT = pathlib.Path(__file__).resolve().parents[2] / "code" / "team-repo"
DST = DST_ROOT / "yanban"
# 不镜像的两类东西：
# ① `data/yanban.db`——被 git 跟踪、跑一次对话就脏（见文件头）；
# ② **#26 真人料池与由它派生的用例文件**——里面是别人写的原话，`meta.license` 明写
#    "只用于本地离线评测、不外发、不转载原话"。推到 GitHub（哪怕是私有仓）就是外发，
#    所以它们只留在本地 yanban 仓里；审计走每条自带的 bvid/rpid/url，不需要把原话搬出去。
# 🔴 ② 不能只列文件名：轮 155 就漏过一次——派生文件换了名字（`g162_ab_cases_first.json`）
#    而 SKIP 里只有 g154/g156/g158，于是 15 条真人原话被推到 GitHub（现只能删 tip，历史要另做清除）。
#    所以这里改成**规则**：池子/用例类命名一律不镜像，并在拷完后逐份扫内容（见 licensed_offenders）。
SKIP_EXACT = ("data/yanban.db",)
SKIP_PATTERNS = ("docs/evidence/*_pool.json", "docs/evidence/*_cases*.json")
# 真人原话的机械特征：每条自带 `rpid`（评论 ID）。派生用例文件没带 license 字段，
# 但一定带 rpid —— 所以拿它当判据，比拿"名字像不像"可靠。
LICENSED_MARKER = b'"rpid"'


def skipped_by_rule(rel: str) -> bool:
    import fnmatch
    return rel in SKIP_EXACT or any(fnmatch.fnmatch(rel, p) for p in SKIP_PATTERNS)


def licensed_offenders(root: pathlib.Path) -> list[str]:
    """扫出镜像目标树里带着真人原话的 json（相对路径）。"""
    out = []
    for f in sorted(root.rglob("*.json")):
        try:
            if LICENSED_MARKER in f.read_bytes():
                out.append(f.relative_to(root).as_posix())
        except OSError:
            continue
    return out


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(DST_ROOT), *args], capture_output=True)


def tracked(repo: pathlib.Path, prefix: str = "") -> list[str]:
    out = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"] + ([prefix] if prefix else []),
                         capture_output=True)
    if out.returncode:
        sys.exit(f"git ls-files 失败: {out.stderr.decode('utf-8', 'replace')}")
    return [p.decode("utf-8") for p in out.stdout.split(b"\0") if p]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--delete", action="store_true")
    args = ap.parse_args()

    files = tracked(SRC)
    same = copied = skipped = 0
    for rel in files:
        if skipped_by_rule(rel):
            skipped += 1
            continue
        s, d = SRC / rel, DST / rel
        if not s.exists():
            print(f"源缺失: {rel}")
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        if d.exists() and d.read_bytes() == s.read_bytes():
            same += 1
            continue
        shutil.copy2(s, d)
        copied += 1

    stale = [rel for rel in tracked(DST_ROOT, "yanban") if not (SRC / rel[len("yanban/"):]).exists()]
    for rel in stale:
        print(f"镜像多余: {rel}")
        if args.delete:
            (DST_ROOT / rel).unlink(missing_ok=True)

    rc = 0
    for rel in SKIP_EXACT:
        path = f"yanban/{rel}"
        dirty = git("status", "--porcelain", "--", path).stdout.decode("utf-8", "replace").strip()
        if not dirty:
            continue
        r = git("restore", "--staged", "--worktree", "--", path)
        still = git("status", "--porcelain", "--", path).stdout.decode("utf-8", "replace").strip()
        if r.returncode or still:
            print(f"❌ {path} 还原不掉（{r.stderr.decode('utf-8', 'replace').strip() or '还原后仍脏'}）"
                  f"⇒ 别提交，先看一眼 git status")
            rc = 2
        else:
            print(f"已把 {path} 还原回 HEAD（按规则跳过 {skipped} 个文件：{SKIP_EXACT + SKIP_PATTERNS}）")
    bad = licensed_offenders(DST)
    if bad:
        print(f"🔴 镜像树里发现 {len(bad)} 份带真人原话的 json（含 {LICENSED_MARKER.decode()} 键）："
              f"{bad}\n   ⇒ 这些**一律不许推**（源文件留在本地 yanban 仓，出处 bvid/rpid/url 才是审计面）。")
        rc = 2
    print(f"镜像 {len(files) - skipped} 个文件：新拷贝 {copied}，已相同 {same}，多余 {len(stale)}"
          + ("（已删）" if args.delete and stale else ""))
    return rc


def selfcheck() -> int:
    """双向自检：脏样必须被点名，干净样本必须不被误伤（否则这条判据是装饰）。"""
    import tempfile
    root = pathlib.Path(tempfile.mkdtemp(prefix="mirror_selfcheck_"))
    (root / "docs" / "evidence").mkdir(parents=True)
    dirty = root / "docs" / "evidence" / "g999_new_name_cases_x.json"
    dirty.write_bytes(b'{"meta": {"pool": "x"}, "cases": [{"rpid": "1", "turns": ["\xe5\x8e\x9f\xe8\xaf\x9d"]}]}')
    clean = root / "docs" / "evidence" / "g999_counts.json"
    clean.write_bytes(b'{"meta": {"n": 3}, "rows": [{"cards": 8}]}')
    got = licensed_offenders(root)
    ok_dirty = got == ["docs/evidence/g999_new_name_cases_x.json"]
    rule = skipped_by_rule("docs/evidence/gXXX_ab_cases_first.json") and not skipped_by_rule(
        "docs/evidence/g160_renumber_replay_online.txt")
    dirty.unlink()
    ok_clean = licensed_offenders(root) == []
    print(f"自检：脏样被点名={ok_dirty}｜干净样本未误伤={ok_clean}｜命名规则={rule}")
    return 0 if (ok_dirty and ok_clean and rule) else 2


if __name__ == "__main__":
    sys.exit(selfcheck() if "--selfcheck" in sys.argv else main())
