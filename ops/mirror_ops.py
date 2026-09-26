"""把 `输出/scripts/` 里的**工务脚本**镜像进 `code/team-repo/ops/`（GitHub 私有仓里的版本化位置）。

为什么单独要一个位置：这些脚本是"怎么部署、怎么测量、怎么镜像"的现役工具，
过去只活在这块盘上；`yanban/tools/snapshots/` 冻的是**产出读数的仪器字节**，不是这套工务。
盘坏即失，而且别人接手时拿不到起跑命令。

🔴 这里进的是**工具**，不进**数据**与**口令**：
  · 数据文件（`*.json` / `*.txt` / `*.log`）一律不镜像 —— 真人原话（`meta.license`：只许本地离线评测）
    与线上读数现场都长在这种文件里，它们的外发判据是内容（带 `rpid`/`bvid` 键），名单靠不住
    （轮 155 就是换个文件名把硬编码 SKIP 穿透过一次）。
  · 口令/密钥按内容拒收，且**拒收时绝不回显匹配到的值**（只印规则名 + 该文件 sha 前缀 + 字节偏移）。
判据（跑前写死，`--selftest` 会逐条证明它们会红）：
  G1 明文口令：与 `password()` 同源取到的部署口令原文出现在任何待拷文件里 ⇒ 拒绝该文件。
  G2 形状：`password|passwd|pwd|secret|token|api[_-]?key` 后跟 8 位以上字面量、
     `sk-…`、`ghp_…`、`Authorization: Bearer …`、`-----BEGIN … PRIVATE KEY-----` ⇒ 拒绝。
  G3 体量：单文件 > 200 KB ⇒ 拒绝（工务脚本不该有这个量级，多半是把数据塞进来了）。
  G4 只收 `.py .mjs .ps1 .md`；`__pycache__` 与上面三类数据扩展名不碰。
  G5 拷完**再独立扫一遍目标树**（不复用上一步的判定结果），扫出任何 G1/G2/G3 命中 ⇒ RC=2。
  G6 拒收只有写进 `DECLARED_EXCLUDE` 且**带原因**才允许放行（照本仓"声明式漂移白名单"的做法）；
     未声明的拒收 ⇒ RC=2；声明过期（判据已不再拦它）⇒ RC=2，不许留成装饰。
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import re
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / "输出" / "scripts"
DST = ROOT / "code" / "team-repo" / "ops"
TASK_DIR = ROOT / "输出"
INCLUDE = {".py", ".mjs", ".ps1", ".md"}
MAX_BYTES = 200 * 1024
# 在本目录**就地撰写**、不由镜像产生的文件：`--delete` 不许把它们当"源里已不存在"清掉
KEEP_IN_OPS = {"README.md"}
# 🔴 声明式排除（照本仓"声明式漂移白名单"的老规矩）：判据拒收的文件不许靠加白名单静默放行，
#    必须**带原因**登记在这里，且每次运行都印出来；没有原因的条目等于没写。
DECLARED_EXCLUDE = {
    "group_loop_test.py": "第 45 行有硬编码口令字面量（未脱敏），不进版本位置；"
                          "要收它得先把那行改成读 DEPLOY_PW",
}
SECRET_RE = re.compile(
    rb"(?i)(password|passwd|pwd|secret|token|api[_-]?key)\s*[:=]\s*[\"'`][A-Za-z0-9+/.\-_]{8,}"
    rb"|sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}"
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    # 头部赋值有四种写法：`Authorization: Bearer x`、`"Authorization": "Bearer x"`、
    # `headers["Authorization"] = "Bearer x"` —— 只认第一种的话，字典/JSON 写法会静默漏过
    # （`--selfcheck` 的 g2_bearer 用例首跑就是因为它没被点名而红）。
    rb"|[Aa]uthorization[\"']?\s*(?:[:=]|\]\s*=)\s*[\"']?Bearer\s+[A-Za-z0-9.\-_]{12,}")


def deploy_secret() -> bytes:
    """与 `sync_cloud.password()` 同源：环境变量优先，否则就地从任务书读。**只用于比对，绝不打印。**"""
    pw = os.environ.get("DEPLOY_PW", "")
    if pw:
        return pw.encode()
    for name in sorted(os.listdir(TASK_DIR)):
        if "任务书" in name and name.endswith(".md"):
            t = (TASK_DIR / name).read_text(encoding="utf-8", errors="replace")
            tick = chr(96)
            m = re.search(r"root 密码 " + tick + r"([^" + tick + r"]+)" + tick, t)
            if m:
                return m.group(1).rstrip(chr(96)).rstrip("*").encode()
    return b""


def reasons(data: bytes, secret: bytes) -> list[str]:
    out = []
    if secret and secret in data:
        out.append(f"G1 含部署口令原文（偏移 {data.find(secret)}，值不回显）")
    m = SECRET_RE.search(data)
    if m:
        out.append(f"G2 凭据形状命中：{secret_shape_tag(m.group(0), m.group(1))}"
                   f"（偏移 {m.start()}，值不回显）")
    if len(data) > MAX_BYTES:
        out.append(f"G3 体量 {len(data)} 字节 > {MAX_BYTES}")
    return out


def secret_shape_tag(frag: bytes, key) -> str:
    """把命中说成**类别**，绝不回显值（连前缀都不印——截断的令牌前缀照样能拼回可用凭据）。"""
    low = frag.lower()
    if b"private key" in low:
        return "私钥块"
    if low.startswith(b"sk-"):
        return "sk- 型令牌"
    if low.startswith(b"ghp_"):
        return "ghp_ 型令牌"
    if b"bearer" in low:
        return "Bearer 令牌"
    return f"赋值型凭据（键名 {key.decode('utf-8', 'replace')}）" if key else "凭据形状"


def scan_tree(root: pathlib.Path, secret: bytes) -> list[str]:
    bad = []
    if not root.is_dir():
        return bad
    for f in sorted(root.rglob("*")):
        if not f.is_file():
            continue
        r = reasons(f.read_bytes(), secret)
        if r:
            bad.append(f"{f.relative_to(root).as_posix()}：" + "；".join(r))
    return bad


def candidates() -> list[pathlib.Path]:
    return sorted(p for p in SRC.iterdir() if p.is_file() and p.suffix.lower() in INCLUDE)


def selfcheck() -> int:
    """双向：脏样必须被点名，干净样本不许误伤；点名时不许把口令原值印出来。"""
    secret = deploy_secret()
    root = pathlib.Path(tempfile.mkdtemp(prefix="mirror_ops_sc_"))
    plants = {
        # 🔴 脏样**不能在本文件里写成完整凭据字面量**，否则判据会认出自己的源码为脏
        #    （首跑就因为它把 mirror_ops.py 自己拒收了）。运行时拼出来，源码里就不存在可用凭据。
        "g1_secret.py": b'PW = "' + (secret or b"<none-locally>") + b'"',
        "g2_shape.py": b'API = "sk-' + b"a" * 16 + b'"',
        "g2_bearer.py": b'H = {"Authorization": "Bearer ' + b"x" * 12 + b'"}',
        "g2_pkey.py": b"K = b'-----BEGIN " + b"RSA " + b"PRIVATE KEY-----'\n",
        "g3_big.md": b"# big\n" + b"x" * (MAX_BYTES + 10),
        "clean_tool.py": b'import os\nPW = os.environ["DEPLOY_PW"]\n',
        "clean_doc.md": b"# usage\npython sync_cloud.py\n",
    }
    for name, data in plants.items():
        (root / name).write_bytes(data)
    hits = {l.split("：")[0]: l for l in scan_tree(root, secret)}
    if secret:
        want_bad = {"g1_secret.py", "g2_shape.py", "g2_bearer.py", "g2_pkey.py", "g3_big.md"}
    else:
        want_bad = {"g2_shape.py", "g2_bearer.py", "g2_pkey.py", "g3_big.md"}
    clean = {"clean_tool.py", "clean_doc.md"}
    got_bad = set(hits) - clean
    ok_names = got_bad == want_bad
    ok_clean = not (clean & set(hits))
    leaked = bool(secret and secret.decode() in "\n".join(hits.values()))
    # 反向自检：判据本体不许被自己的形状判成脏（真把源码判成凭据，就会每次都拒收自己）
    self_clean = not reasons((SRC / "mirror_ops.py").read_bytes(), secret)
    ext_rule = ".json" not in {p.suffix.lower() for p in candidates()}
    print(f"自检：脏样点名={ok_names}（{sorted(got_bad)}）｜干净样本未误伤={ok_clean}"
          f"｜判读行里不含口令原值={not leaked}｜判据本体不被自己误伤={self_clean}"
          f"｜数据扩展名不在收录集={ext_rule}")
    shutil.rmtree(root, ignore_errors=True)
    return 0 if (ok_names and ok_clean and not leaked and self_clean and ext_rule) else 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--delete", action="store_true", help="删掉源里已不存在的旧副本")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    secret = deploy_secret()
    if not secret:
        print("⚠️ 取不到部署口令（无 DEPLOY_PW、任务书也没读到）⇒ G1 这轮比不了，只跑 G2/G3")
    DST.mkdir(parents=True, exist_ok=True)
    copied = same = rejected = 0
    rejected_list: list[str] = []
    undeclared: list[str] = []
    for src in candidates():
        data = src.read_bytes()
        r = reasons(data, secret)
        if r:
            rejected += 1
            declared = DECLARED_EXCLUDE.get(src.name, "")
            tag = f"｜已声明排除：{declared}" if declared else "｜🔴 未声明 ⇒ 必须脱敏或让它留在盘外"
            rejected_list.append(f"  🔴 {src.name}：" + "；".join(r)
                                 + f"（sha {hashlib.sha256(data).hexdigest()[:12]}）" + tag)
            if not declared:
                undeclared.append(src.name)
            continue
        d = DST / src.name
        if d.exists() and d.read_bytes() == data:
            same += 1
            continue
        if not a.dry_run:
            shutil.copy2(src, d)
        copied += 1
    stale_decl = [n for n in DECLARED_EXCLUDE
                  if n in {p.name for p in candidates()}
                  and not reasons((SRC / n).read_bytes(), secret)]
    for n in stale_decl:
        print(f"⚠️ 排除声明过期：{n} 现在过不了任何一条判据 ⇒ 该把它的声明删掉了")
    # `AUTHORED` 是在 ops/ 里**就地撰写**的文档（不在源目录），所以它们不参与"多余"判定；
    # 同时必须存在 —— 少一份就红，防止哪天 --delete 或误删把它带走。
    AUTHORED = {"README.md"}
    missing_auth = sorted(n for n in AUTHORED if not (DST / n).is_file())
    for n in missing_auth:
        print(f"🔴 ops/{n} 不在（就地撰写的说明文件丢了）⇒ 别同步，先补回来")
    stale = [p for p in DST.iterdir() if p.is_file() and p.name not in AUTHORED
             and not (SRC / p.name).exists()] \
        if DST.is_dir() else []
    for p in stale:
        print(f"ops 里多余：{p.name}")
        if a.delete and not a.dry_run:
            p.unlink()
    for line in rejected_list:
        print(line)
    print(f"收录集 {len(candidates())} 个（扩展名限 {sorted(INCLUDE)}）："
          f"新拷 {copied}、已相同 {same}、**拒收 {rejected}**、多余 {len(stale)}"
          + ("（已删）" if a.delete and stale else "") + ("｜dry-run 未落盘" if a.dry_run else ""))
    if rejected:
        print(f"判读：拒收 {rejected} 个，其中未声明 {len(undeclared)} 个"
              + (f"（{undeclared}）⇒ 必须先脱敏或承认它不属于工务（RC=2）" if undeclared
                 else "（全部已声明排除，见上面逐行原因）（RC=0 继续）"))
        if undeclared:
            return 2
    if missing_auth:
        print("判读：就地撰写的说明文件缺失 ⇒ 本目录的可读性断了，这次同步不算成（RC=2）")
        return 2
    if stale_decl:
        print(f"判读：排除声明过期 {stale_decl} ⇒ 判据已经不拦它了，声明该删；不许留着当装饰（RC=2）")
        return 2
    post = scan_tree(DST, secret) if not a.dry_run else []
    if post:
        print("判读：G5 目标树复扫仍有命中（说明上面漏判）：\n  " + "\n  ".join(post) + "（RC=2）")
        return 2
    print(f"判读：ops/ 已同步且 G5 目标树复扫零命中（RC=0）"
          if not a.dry_run else "判读：dry-run 完成（RC=0）")
    return 0


if __name__ == "__main__":
    sys.exit(selfcheck() if "--selfcheck" in sys.argv else main())
