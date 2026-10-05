"""只读巡检：线上容器里那份代码，和本地工作树到底差哪几个文件。

为什么要这么一支脚本：每次部署前我都要回答"线上跑的到底是哪个版本"，
过去几轮是手敲 `docker exec sha256sum` + 本地 `sha256sum` 逐文件比（轮 109 比过 report.py 与
dialogue_manager.py）。手比的问题是它只在"想起来比"的那一轮成立——
线上被别的会话重建过、或者本地多改了没部署，都发现不了。这支脚本把这件事变成一条命令。

**它不写任何东西**：只 `sha256sum` 读，不 cp、不重启、不部署。
比对范围**派生自 `sync_cloud.py` 真正打包的那份清单**（见 `packaged_py`），
而不是这里再手写一遍——`sources.py` 就曾被"打包里有、比对里没有"漏过去（轮 103 抓到过一次打包漏它）。
`webui/dist/` 只比 `index.html` 与文件数（构建产物，逐文件比要先约定谁负责重建）；
本地 dist 比 `webui/` 源码旧时改口成"先构建"，不把它算成线上漂移。

用法：PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/check_cloud_drift.py
      加 `--selfcheck` 只跑"打包清单 vs 比对清单"这条离线核对，不连服务器。
退出码：0=逐文件一致｜3=有漂移（列出差异文件）｜2=仪器不工作（连不上/容器里 /app 不存在/**清单对不上**）
"""
from __future__ import annotations

import hashlib
import os
import pathlib
import posixpath
import re
import sys

import paramiko

# 🔴 轮 304 之后"线上是哪台机"只有 data_snapshot_r302 一个权威（生产机＝新机）。
# 这里再写一遍 IP 就是第二份抄本——两台机都在跑时，抄本会指着已经退役的那台报"线上无漂移"。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_snapshot_r302 as ds  # noqa: E402

HOST, KEY = ds.endpoint()

CONTAINER = "yanban-leader-1"
ROOT = pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"
SYNC = pathlib.Path(__file__).resolve().parent / "sync_cloud.py"


def packaged_py() -> tuple[list[str], list[str]]:
    """读 `sync_cloud.py` 的打包语句，抽出「哪些单文件上线」和「哪些目录整包上线」。

    为什么去读另一支脚本而不是在这里再列一遍：两份清单一旦分叉，被漏掉那一份
    永远是"看起来全绿"的那个方向——线上跑的和你比对的根本不是同一批文件。
    """
    text = SYNC.read_text(encoding="utf-8")
    files, dirs = [], []
    for first, second in re.findall(
            r'tf\.add\(os\.path\.join\(LOCAL_ROOT,\s*"([^"]+)"(?:,\s*"([^"]+)")?', text):
        if second:      # tf.add(root, "webui", "dist") → 目录
            dirs.append(f"{first}/{second}")
        elif first.endswith(".py"):
            files.append(first)
        else:
            dirs.append(first)
    return files, dirs


def local_files() -> dict[str, str]:
    """本地要上线的那批 Python：路径用容器里的相对形式（/app/<相对>）。"""
    files, _ = packaged_py()
    out: dict[str, str] = {}
    for rel in [*files, *[str(p.relative_to(ROOT)).replace("\\", "/")
                  for p in (ROOT / "companion").rglob("*.py")]]:
        p = ROOT / rel
        if p.is_file():
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def check_manifest() -> tuple[int, str]:
    """离线核对：打包清单里的每个 .py 是否都进了比对集合；目录条目是否有明确归属。"""
    files, dirs = packaged_py()
    mine = local_files()
    missing = [f for f in files if f not in mine]
    if missing:
        return 2, (f"❌ sync 打包了 {missing} 但比对集合里没有——线上这一份永远不会被检查。"
                   f"（本地文件在不在？{ {m: (ROOT / m).is_file() for m in missing} }）")
    covered = [d for d in dirs if d == "companion"]
    other = [d for d in dirs if d not in covered and d != "webui/dist"]
    note = f"打包单文件 {len(files)} 个 + 目录 {sorted(set(covered) | {'webui/dist'})}，" \
           f"比对集合 {len(mine)} 个 .py"
    if other:
        return 2, f"❌ 上线目录 {other} 既不在 .py 比对里也不在已知白名单里：先决定它怎么核，别默认全绿"
    return 0, "✅ 打包清单与比对清单对得上：" + note



def _client() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        kw = {"timeout": 25}
        if KEY:
            kw.update(key_filename=KEY, allow_agent=False, look_for_keys=False)
        else:
            from run_blind_eval import password
            kw["password"] = password()
        c.connect(HOST, username="root", **kw)
    except Exception as exc:  # noqa: BLE001 — 连不上就是仪器不工作，别当成"没有漂移"
        print(f"❌ 连不上 {HOST}（{ds.target()}）：{exc}")
        sys.exit(2)
    return c


def remote_files() -> dict[str, str]:
    c = _client()
    cmd = (f"docker exec {CONTAINER} sh -c 'find /app -name \"*.py\" "
           f"-not -path \"*/__pycache__/*\" -exec sha256sum {{}} +'")
    _, out, err = c.exec_command(cmd, timeout=180)
    body = out.read().decode("utf-8", "replace")
    problem = err.read().decode("utf-8", "replace").strip()
    rc = out.channel.recv_exit_status()
    c.close()
    if rc != 0 or not body.strip():
        print(f"❌ 容器里取不到 sha256（rc={rc}）：{problem[-300:]}")
        sys.exit(2)
    found: dict[str, str] = {}
    for line in body.splitlines():
        parts = line.split(None, 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            continue
        digest, path = parts[0], parts[1].strip()
        if path.startswith("/app/"):
            found[posixpath.relpath(path, "/app")] = digest
    return found


def local_dist() -> tuple[dict[str, str], bool]:
    """本地构建产物：{容器内相对路径: sha256} + 「源码是否比 dist 新」（True=该重新构建）。"""
    dist = ROOT / "webui" / "dist"
    idx = dist / "index.html"
    if not idx.is_file():
        return {}, False
    mine = {str(p.relative_to(dist)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in dist.rglob("*") if p.is_file()}
    built = idx.stat().st_mtime
    src_newer = any(p.stat().st_mtime > built for p in (ROOT / "webui").rglob("*")
                    if p.is_file() and "node_modules" not in p.parts and "dist" not in p.parts)
    return mine, src_newer


def remote_dist() -> dict[str, str]:
    """容器里的 /app/webui/dist。注意：`docker cp .../dist/. .../dist/` 是**合并**，
    旧构建的哈希产物不会被删，所以线上文件数必然 ≥ 本地——判据只能是「本地每一份都在线上且同内容」，
    比文件数会把一次完全健康的部署读成漂移（本轮实测：本地 68 / 线上 1704，index.html 逐字节相同）。
    """
    c = _client()
    _, out, err = c.exec_command(
        f"docker exec {CONTAINER} sh -c "
        f"'cd /app/webui/dist && find . -type f -exec sha256sum {{}} +'", timeout=120)
    body = out.read().decode("utf-8", "replace")
    if not body.strip():
        print(f"  ⚠️ 取不到线上 dist：{err.read().decode('utf-8', 'replace')[:160]}")
    c.close()
    found: dict[str, str] = {}
    for line in body.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and len(parts[0]) == 64:
            found[parts[1].strip().removeprefix("./")] = parts[0]
    return found


def main() -> int:
    rc, why = check_manifest()
    print(why)
    if rc != 0:
        return rc
    if "--selfcheck" in sys.argv:
        print("（--selfcheck：只核对了两份清单，没连服务器）")
        return 0
    mine, theirs = local_files(), remote_files()
    if not theirs:
        print("❌ 容器 /app 下一个 .py 都没扫到 —— 容器名或对端结构变了，这次没有对照")
        return 2
    both = set(mine) & set(theirs)
    diff = sorted(k for k in both if mine[k] != theirs[k])
    # 只在容器里的通常是镜像里带上的脚手架（scripts/、tests 之外的入口），列出来但不算错
    only_local = sorted(set(mine) - set(theirs))
    only_remote = sorted(set(theirs) - set(mine))
    print(f"目标机 {ds.target()}｜容器 {CONTAINER}")
    print(f"本地待上线 {len(mine)} 个 .py｜容器现有 {len(theirs)} 个｜两边都有 {len(both)} 个")
    for k in diff:
        print(f"  ≠ {k}\n      本地 {mine[k][:12]}｜线上 {theirs[k][:12]}"
              f"　← 部署会把这一份换掉")
    for k in only_local:
        print(f"  + 只在本地（线上没有这个文件）：{k}")
    if only_remote:
        print(f"  · 只在容器 {len(only_remote)} 个（通常是镜像自带的脚手架，不算漂移）："
              + ", ".join(only_remote[:6]) + (" …" if len(only_remote) > 6 else ""))
    # 前端：本地每一份产物都要在线上且同内容（线上多出的旧哈希件是 docker cp 合并的正常结果，不算漂移）
    mine_dist, stale = local_dist()
    theirs_dist = remote_dist()
    missing = sorted(k for k in mine_dist if k not in theirs_dist)
    differ = sorted(k for k in mine_dist if k in theirs_dist and mine_dist[k] != theirs_dist[k])
    print(f"webui-dist：本地 {len(mine_dist)} 份｜线上 {len(theirs_dist)} 份"
          f"（线上多出的是历次构建留下的旧哈希件，index.html 只有一份，认当下这份）")
    if stale:
        print("  ⚠️ 本地 webui 源码比本地 dist 新 —— 先 `npm run build`，否则比的是旧产物")
    for k in missing[:5]:
        print(f"  + 本地有、线上没有：{k}")
    for k in differ[:5]:
        print(f"  ≠ 内容不同：{k}（本地 {mine_dist[k][:12]}｜线上 {theirs_dist[k][:12]}）")
    dist_ok = bool(mine_dist) and not missing and not differ
    if not dist_ok and mine_dist:
        print("  → 前端产物对不上：部署不会把本地这一份构建完整送上线")
    if not diff and not only_local and dist_ok:
        print("✅ 逐文件一致：线上跑的就是本地这份工作树（Python 逐文件 + 前端产物逐份核对）")
        return 0
    print(f"→ 漂移 {len(diff)} 个 .py 内容不同 + {len(only_local)} 个线上缺失"
          f" + 前端 {len(missing)} 缺 / {len(differ)} 不同。"
          "要么部署，要么把本地回退；不要带着未知差值读数。")
    return 3


if __name__ == "__main__":
    sys.exit(main())
