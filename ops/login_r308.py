r"""轮 308：只做一件事——把你**自己**的梧桐账号登进 acps-cli（口令由 CLI 隐藏提示输入，不经过我）。

为什么要有这支脚本（而不是我给你一条带口令的命令）：
`acps-cli auth login` 的凭据解析（`acps_cli/registry/commands.py:96-111`）在不带
`--username/--password` 时会 `click.prompt("Username")` ＋ `click.prompt("Password", hide_input=True)`。
所以这条路：口令不进命令行参数（不落 ps）、不进你的 shell 历史、也不进我的上下文。
控制台那条登录页还要**验证码**（`https://wt.ioa.pub/registry/` 实测：账号＋密码＋验证码），
那是设计上要人做的事，我同样不替。

用法（在你自己的终端里跑，跑完回来告我一声就行）：
    PYTHONUTF8=1 <python> 输出/scripts/login_r308.py

剩下的（定位在册记录、对齐 version、`agent save` 更新、`agent submit`、公开 discovery 复验）
由 `register_r308.py` 接手——它有一道**不许新建**的护栏。

判据（跑前写死）：
  L1 先只读问一次平台（`agent check --acs-file` 用的那条链）确认现在确实是死态：
     若已经能读到状态 ⇒ 说明 token 是活的，这台直接判"无需登录"（RC=0，别白登一次）。
  L2 起跑 `auth login`（继承 TTY，你在提示里输入账号与口令）。
  L3 登完再只读问一次：拿到状态摘要 ⇒ LOGIN_R308_RC=0；仍是 401 ⇒ RC=3（口令错或账号不对，
     别重试到锁号，直接告我）。
这台不写任何远端状态，也不碰 token 文件内容（只看它存不存在、什么时候变的）。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
CLI = os.path.join(PKG, "code", "ACPs-community", "acps-cli", ".venv", "Scripts", "acps-cli.exe")
CONFIG = os.path.join(PKG, "code", "yanban-registry", "acps-cli.toml")
ACS_PROBE = os.path.join(PKG, "code", "yanban-registry", "acs-rereg-A-05BB.json")
TOKEN = os.path.join(PKG, "code", "yanban-registry", ".acps-cli", "tokens", "registry-user.json")


def out(s=""):
    print(s, flush=True)


def _utf8_stdout():
    """🔴 cmd 默认代码页 936：打印 🔴/✅ 这类字符会让 stdout 当场 UnicodeEncodeError 崩掉
    （本项目在别处踩过）。这里统一 reconfigure 成 UTF-8 且 errors=replace——
    配合 .bat 里的 `chcp 65001` 就正常显示，忘了 chcp 也只是个别字符变 '?'，不会崩。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001 — 换不了环境（如被重定向）就认了
            pass


def cli(*args, capture=True, timeout=120):
    cmd = [CLI, "--config", CONFIG, *args]
    if capture:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, cwd=os.path.dirname(CONFIG))
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    p = subprocess.run(cmd, cwd=os.path.dirname(CONFIG), timeout=timeout)
    return p.returncode, ""


def main() -> int:
    _utf8_stdout()
    if not os.path.exists(CLI):
        out("R0|🔴 没找到 CLI %s ⇒ LOGIN_R308_RC=2（仪器没连上被测物，不是线上坏）" % CLI)
        return 2
    out("L0｜CLI=%s" % os.path.basename(CLI))
    if os.path.exists(TOKEN):
        out("L0｜本地 token 文件存在（mtime=%s，内容不读不打印）"
            % time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(TOKEN))))

    rc, txt = cli("agent", "check", "--acs-file", ACS_PROBE, "--json")
    if rc == 0 and txt.strip():
        out("L1｜现在就能读到平台状态 ⇒ token 是活的，**不需要登录**（别白登一次）")
        out("    直接跑：PYTHONUTF8=1 %s 输出/scripts/register_r308.py" % sys.executable)
        out("判读｜✅ 无需登录 ⇒ LOGIN_R308_RC=0")
        return 0
    out("L1｜只读问一次的结果：%s" % txt.strip().splitlines()[-1][:160] if txt.strip() else "L1｜（无输出）")

    out("L2｜下面会出现 Username / Password 两个提示（口令是隐藏输入），请你自己在终端里填：")
    rc2, _ = cli("auth", "login", "--json", capture=False, timeout=900)
    out("L2｜auth login 退出码=%s" % rc2)
    if rc2 != 0:
        out("判读｜🔴 登录没成（退出码 %s）。两种成因分开看：" % rc2)
        out("     ① 上面出现过 `Username: Aborted!` ⇒ 这里不是交互终端（被重定向/非 TTY），")
        out("        请**双击 `E:\\AIC智能体迁移包\\输出\\scripts\\login_wutong.bat`** 或在自己的 cmd 窗口里跑它；")
        out("     ② 提示 `Invalid username or password` 之类 ⇒ 账号不对，**别连着重试到锁号**，把那一行发我。")
        out("     ⇒ LOGIN_R308_RC=3")
        return 3

    rc3, txt3 = cli("agent", "check", "--acs-file", ACS_PROBE, "--json")
    if rc3 == 0 and txt3.strip():
        out("L3｜登录后只读复问成功（回执 %d 字节，内容里只提身份与状态，不落 token）" % len(txt3))
        out("判读｜✅ token 已可用 ⇒ LOGIN_R308_RC=0；接下来跑 register_r308.py（有「不许新建」护栏）")
        return 0
    out("L3｜登录后仍读不到状态：%s" % (txt3.strip()[:160] or "（空）"))
    out("判读｜🔴 登录写了 token 但服务端还是不认 ⇒ LOGIN_R308_RC=3（账号/权限问题，不是网络）")
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
