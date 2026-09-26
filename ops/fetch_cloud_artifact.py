"""从容器里取一份**线上真产物**到本地（看图用，不改任何东西）。

为什么要有它：轮 134 的 precision 标签只在本地合成夹具上看过图，而历轮「测试全绿、看图才见」的
缺陷（`['crossref']` 泄漏、ISO 时间戳把行撑断）全都出在线上真数据上 ⇒ 得有一台把真实产物捞回来的工具，
而不是每轮手搓一次 docker exec。
只读：容器里 curl 自己的端点 + SFTP 取字节，不写库、不建项目、不打印凭据。
用法：PYTHONUTF8=1 uv run --no-project --python 3.12 --with paramiko fetch_cloud_artifact.py <pid> <本地落盘路径>
退出码：0=取到且非空｜2=端点没给东西（不静默落一份空文件骗人看图）
"""
from __future__ import annotations

import pathlib
import re
import sys

import paramiko

from run_blind_eval import HOST, password

CONTAINER = "yanban-leader-1"


def main() -> int:
    if len(sys.argv) != 3:
        print("用法：fetch_cloud_artifact.py <project_id> <本地落盘路径>")
        return 2
    pid, out = sys.argv[1], pathlib.Path(sys.argv[2])
    # pid 会被拼进远端 shell 命令 ⇒ 只放过十六进制 id，别拿用户输入当命令写
    if not re.fullmatch(r"[0-9a-f]{6,40}", pid):
        print(f"判读：project_id 形状不对（{pid[:24]!r}）⇒ 拒绝拼进远端命令（RC=2）")
        return 2
    remote = f"/tmp/g_fetch_{pid}.html"
    url = f"http://127.0.0.1:8041/companion/artifact/{pid}"
    # 两条路：① 宿主机 curl（端口 8041 是发布出来的）→ SFTP 取回；
    # ② 容器里没有 curl（轮 134 实测），且容器 /tmp 与宿主 /tmp 不是同一份 ⇒ 用容器自带的
    #    python 抓自己，再 base64 走 stdout 带回，不依赖任何挂载。
    import base64
    host_cmd = f"curl -s -o {remote} -w '%(http_code) %(size_download)' {url}"
    box_cmd = ("docker exec " + CONTAINER + " sh -c 'python -c \"import urllib.request,base64;"
               f"print(base64.b64encode(urllib.request.urlopen(\\\"{url}\\\").read()).decode())\"'")
    cli = paramiko.SSHClient()
    cli.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    cli.connect(HOST, username="root", password=password(), timeout=30)
    out.parent.mkdir(parents=True, exist_ok=True)
    got = 0
    try:
        _, so, se = cli.exec_command(host_cmd, timeout=90)
        meta = so.read().decode("utf-8", "replace").strip()
        err = se.read().decode("utf-8", "replace").strip()
        print(f"宿主机 curl：{meta or '（无输出）'}" + (f"｜stderr {err[:120]}" if err else ""))
        digits = re.findall(r"\d+", meta.split()[-1] if meta else "")
        if digits and int(digits[-1]) > 1000:
            sftp = cli.open_sftp()
            sftp.get(remote, str(out))
            sftp.close()
            got = out.stat().st_size
        else:
            _, so2, se2 = cli.exec_command(box_cmd, timeout=90)
            b64 = so2.read().decode("utf-8", "replace").strip()
            err2 = se2.read().decode("utf-8", "replace").strip()
            raw = base64.b64decode(b64) if b64 else b""
            print(f"容器内 python+base64：拿到 {len(raw)} 字节"
                  + (f"｜stderr {err2[:120]}" if err2 else ""))
            if len(raw) > 1000:
                out.write_bytes(raw)
                got = len(raw)
    finally:
        cli.close()
    if not got:
        print("判读：端点没给出正文 ⇒ 不落盘、不出图（RC=2），别拿空文件当「看过了」")
        return 2
    print(f"已落盘 {out}｜{got} 字节")
    return 0


if __name__ == "__main__":
    sys.exit(main())
