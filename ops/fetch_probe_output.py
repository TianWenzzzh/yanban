"""把云端容器里的探针边车取回本地，并回答「它到底跑完了没有」。

为什么需要这一步：`run_cloud_probe.py` 的本地抓取只是 SSH 管道的一份镜像——
本地进程被回收、连接被断、会话切换都会让它停住，而容器里的探针还在跑。
g90 的整份读数就是这么丢的（当时只留下「进程不在了」，判不出跑完还是中途死）。
探针自己会往容器内落一份边车（PROBE_TEE，默认 `/tmp/probe_out_<脚本名>.txt`），本脚本负责把它取回来。

退出码：0=取回且判定跑完；4=取回但只是部分（还在跑、中途死、或你没声明该有几条）；
2=仪器不工作（连不上、远端边车不存在、本地文件比远端更长——不覆盖已有记录、JSON 连解析都过不了）。

判"跑完"的两条路是分开的：文本边车认收尾行，**JSON 夹具认「能解析 + 条数对得上你声明的 N」**。
原来一条路走天下，取一份已经写完的 50 条夹具会被判成 RC=4（它末 3 行当然没有「=== 汇总」），
于是"取回来了"这件事只能靠肉眼看字节数。
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import time

# paramiko 与口令读取**故意不在模块级 import**：`verdict()` 是纯函数，
# 离线测试（test_fetch_verdict_offline.py）要能在没有 SSH 依赖的解释器上验它。
# 挂在模块级会让整条"离线核对"链直接 ImportError（pre_run_checks.py 第一次跑就抓到）。

CONTAINER = "yanban-leader-1"
# 各探针自己的收尾行前缀（逐个探针去源码里核对过，不是猜的）：
# 只在**末 3 行**里认，不全文认——正文里模型回复可能就带「结论：」，全文认会把半份读数判成跑完。
TAIL = ("=== 汇总", "结论：", "现场已存", "判读：")


def verdict(body: bytes, is_json: bool, want_rows: int | None) -> tuple[int, str]:
    """这份取回的内容算不算"跑完"。返回 (退出码, 说给人听的理由)。"""
    if not is_json:
        lines = [l.strip() for l in body.decode("utf-8", "replace").splitlines() if l.strip()]
        if any(l.startswith(p) for l in lines[-3:] for p in TAIL):
            return 0, f"末 3 行里见到收尾行（{'/'.join(TAIL)} 之一）→ 这份读数完整，可以进结论"
        return 4, "末 3 行没有收尾行 → 还在跑或中途死掉；这份只能当部分样本，不许印触发率结论"
    try:
        data = json.loads(body.decode("utf-8", "replace"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return 2, f"取回的 JSON 解析不过（{type(exc).__name__}）→ 判仪器不工作，别当部分样本用"
    rows = len(data) if isinstance(data, list) else -1
    if rows < 0:
        return 2, f"顶层不是列表而是 {type(data).__name__}，不像夹具"
    if want_rows is None:
        return 4, (f"能解析、{rows} 条，但你没声明该有几条（第二个参数给数字）"
                   " → 只说得出「可解析」，判不了完整")
    if rows == want_rows:
        return 0, f"JSON 可解析且条数 {rows} == 声明的 {want_rows} → 这份夹具完整，可以进结论"
    return 4, f"JSON 可解析但只有 {rows} 条，声明要 {want_rows} 条 → 部分样本，不许印结论"



def main() -> int:
    if len(sys.argv) < 2:
        print("用法：python 输出/scripts/fetch_probe_output.py <本地路径> [容器内边车路径] "
              "[夹具应有条数] [--force] [--allow-temp]")
        return 2
    dest = pathlib.Path(sys.argv[1]).resolve()
    positional = [a for a in sys.argv[2:] if not a.startswith("--")]
    remote = positional[0] if positional else ""
    # 容器里的路径必须是 POSIX 绝对路径。Git Bash 会把 `/tmp/x.json` 翻成 `C:\Users\...\Temp\x.json`
    # 再交给 python，于是"远端路径"变成一个本机都不存在的怪串（实测踩过，就在本轮）。
    if remote and not remote.startswith("/"):
        print(f"第二个参数看着不像容器内路径：{remote!r}\n"
              f"（Git Bash 会把 /tmp/... 翻译成本机 Temp。跑之前加环境变量 MSYS_NO_PATHCONV=1，"
              f"或者干脆不传这个参数让脚本自己列候选）")
        return 2
    nums = [a for a in positional[1:] if a.isdigit()]
    want_rows = int(nums[0]) if nums else None
    force = "--force" in sys.argv
    tmp_root = pathlib.Path(tempfile.gettempdir()).resolve()
    if dest != tmp_root and tmp_root in dest.parents and "--allow-temp" not in sys.argv:
        print(f"落点 {dest} 在本机临时目录（{tmp_root}）里。Git Bash 会把 /tmp/... 静默翻译成"
              f" Windows Temp，证据文件会就此消失在下一次清理里——要落进仓库就改成 Windows 绝对路径；"
              f"确实要落 Temp 就加 --allow-temp。")
        return 2
    import paramiko     # 真正的 SSH 依赖只在这里要
    from run_blind_eval import HOST, password

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=25)
    if not remote:
        # 边车按脚本名各存一份，所以容器里可能同时有好几份——取错一份比取不到更糟：
        # 那会把别的探针的读数当成这份的结论。只有唯一候选时才自动选。
        _, ls, _ = c.exec_command(f"docker exec {CONTAINER} sh -c 'ls -1 /tmp/probe_out*.txt 2>/dev/null'")
        names = ls.read().decode("utf-8", "replace").split()
        if len(names) != 1:
            c.close()
            print(f"容器里边的车候选 {len(names)} 份：{names}\n"
                  f"恰好 1 份时才敢自动选；多份请显式传第二个参数，0 份说明探针没带 PROBE_TEE 起")
            return 2
        remote = names[0]
    _, out, err = c.exec_command(
        f"docker exec {CONTAINER} sh -c "
        f"'stat -c \"%s %Y\" {remote} 2>/dev/null; echo ---; cat {remote}'", timeout=120)
    blob = out.read()
    ec = out.channel.recv_exit_status()
    c.close()
    head, _, body = blob.partition(b"---\n")
    if ec != 0 or not head.strip():
        print(f"[stderr] {err.read().decode('utf-8', 'replace')[:300]}", file=sys.stderr)
        print(f"容器里没有可读的边车 {remote}（RC={ec}）——别把它当成「探针没跑」，先确认探针启动时打了这行")
        return 2
    size, mtime = (int(x) for x in head.decode("utf-8", "replace").split()[:2])
    lines = [l.strip() for l in body.decode("utf-8", "replace").splitlines() if l.strip()]
    is_json = dest.suffix == ".json" or remote.endswith(".json")
    old = [l for l in dest.read_text(encoding="utf-8", errors="replace").splitlines()
           if l.strip()] if dest.is_file() else []
    if len(old) > len(lines) and not force:
        print(f"拒写：本地 {dest.name} 有 {len(old)} 行 > 远端 {len(lines)} 行。"
              f"要么取错了边车，要么本地那份更完整——确认后再加 --force")
        return 2
    dest.write_bytes(body)   # 二进制写：绕开 Windows 重定向退回 GBK 的老坑
    print(f"{remote} → {dest.name}：{len(lines)} 行 {size} 字节"
          f"｜距上次写入 {time.time() - mtime:.0f}s｜本地原有 {len(old)} 行")
    print(f"末行：{lines[-1][:110] if lines else '（空）'}")
    rc, why = verdict(body, is_json, want_rows)
    print(("✅ " if rc == 0 else "⚠️ " if rc == 4 else "❌ ") + why)
    return rc


if __name__ == "__main__":
    sys.exit(main())
