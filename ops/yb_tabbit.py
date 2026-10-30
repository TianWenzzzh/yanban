#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tabbit 浏览器控制封装（轮 317）。

用途：在 WorkBuddy 会话里驱动用户已经打开的 Tabbit 浏览器标签页，
避免每次手写 tabbit-cli 的调用样板。

🔴 本机环境的两个坑（都已处理，勿删）：
1. Tabbit 的运行时服务由 Browser 应用拉起时，会把 TEMP/TMP/LOCALAPPDATA 一起剥掉；
   Node 于是把 os.tmpdir() 落到 C:\\WINDOWS\\temp（当前用户不可写），
   Playwright 建 artifacts 目录时 mkdtemp 报 EPERM ⇒ 整条浏览器通道不可用。
   → 必须给子进程显式指一个**可写且纯 ASCII** 的临时目录（用 D:\\Temp 避开中文用户名）。
2. Git Bash → cmd 传 TEMP 时中文用户名会变乱码（路径失效 → 仍回退到 C:\\WINDOWS\\temp）。
   → 一律用 Python subprocess 直传，并让 TEMP 为 ASCII 路径。

用法：
  python yb_tabbit.py tabs                       列出所有标签页
  python yb_tabbit.py state                      列出标签页 + 各自可见文本摘要
  python yb_tabbit.py claim <tabId>              接管标签页（后续 nodejs 需带同一 --tab）
  python yb_tabbit.py run <script.js> [--tab ID] 在标签页里执行 JS 并打印返回值
  python yb_tabbit.py finish                     结束任务（保留标签页）

JS 约定：脚本最后一行 `return {...}` 的返回值会被打印出来（JSON）。
"""
import argparse
import json
import os
import subprocess
import sys
import time

LAUNCHER = os.path.join(
    os.environ.get("LOCALAPPDATA", r"C:\Users\天问\AppData\Local"),
    "Tabbit", "LocalAgent", "bin", "tabbit-cli.exe")
# 纯 ASCII、可写、且路径里没有中文 —— 见文件头说明
TEMP_DIR = r"D:\Temp"
# 浏览器里开着阿里云控制台的那个实例
DEFAULT_INSTANCE = "5C509527EDDC1385"


def make_env(instance=None):
    env = dict(os.environ)
    env["TEMP"] = TEMP_DIR
    env["TMP"] = TEMP_DIR
    if instance:
        env["TABBIT_PLAYWRIGHT_INSTANCE"] = instance
    return env


def call(args, env, stdin_path=None, timeout=180):
    cmd = [LAUNCHER] + args
    fin = open(stdin_path, "rb") if stdin_path else open(os.devnull, "rb")
    try:
        p = subprocess.run(cmd, stdin=fin, capture_output=True, text=True,
                           env=env, timeout=timeout)
    finally:
        fin.close()
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()


def parse_payload(out):
    """CLI 输出最后一行是 JSON 收据；取其中的 result.value。"""
    lines = [l for l in out.splitlines() if l.strip()]
    for line in reversed(lines):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if isinstance(d, dict):
            val = (d.get("result") or {}).get("value")
            if val is not None:
                return val
            return d
    return {"_raw": out[:4000]}


def cmd_tabs(env, args):
    rc, out, err = call(["tabs", "--task", args.task,
                         "--state", args.state, "--limit", "200"], env)
    if not out:
        print(err or f"(rc={rc})")
        return
    data = json.loads(out)
    print(f"共 {data.get('total')} 个标签页（state={args.state}）")
    for t in data.get("tabs", []):
        grp = t.get("group")
        grp = grp.get("title", "") if isinstance(grp, dict) else ""
        print(f"  {t['tabId']}  [{grp[:24]}] {t['title'][:34]:36s} {t['url'][:76]}")


def cmd_state(env, args):
    """对每个标签页取一次可见文本摘要 —— 找哪一页还有效用。"""
    task = args.task
    rc, out, err = call(["tabs", "--task", task, "--limit", "200"], env)
    data = json.loads(out)
    targets = [t for t in data.get("tabs", [])
               if not args.filter or args.filter in t["url"]]
    for t in targets:
        script = (
            "const t = await page.evaluate(() => document.body.innerText);"
            "return {url: page.url(), len: t.length,"
            " text: t.slice(0, 400).replace(/\\s+/g, ' ')};")
        path = os.path.join(TEMP_DIR, "yb_state_probe.js")
        with open(path, "w", encoding="utf-8") as f:
            f.write(script)
        rc2, out2, err2 = call(
            ["nodejs", "--task", task, "--request-id",
             f"st{t['tabId']}", "--tab", str(t["tabId"]), "--timeout-ms", "60000"],
            env, stdin_path=path, timeout=120)
        try:
            v = parse_payload(out2)
        except Exception:
            v = {"_raw": (out2 or err2)[:200]}
        print(f"  {t['tabId']}  {t['title'][:26]:28s} len={v.get('len')}  "
              f"{str(v.get('text',''))[:120]}")


def cmd_run(env, args):
    path = args.arg
    req = f"r{int(time.time()*1000) % 1000000}"
    # 同一标签页被别的 task 持有会报 TAB_OWNERSHIP_CONFLICT。
    # 这里每次用一个全新的 task 名 + 复用同一标签，避免用户手工释放。
    task = args.task
    cmd = ["nodejs", "--task", task, "--request-id", req, "--timeout-ms", "120000"]
    if args.tab:
        cmd += ["--tab", str(args.tab)]
    rc, out, err = call(cmd, env, stdin_path=path, timeout=200)
    if not out:
        print(json.dumps({"_rc": rc, "_stderr": err[:2000]}, ensure_ascii=False, indent=1))
        return
    print(json.dumps(parse_payload(out), ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["tabs", "state", "claim", "run", "finish"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--tab", default=None)
    # 固定 task 名：同一 task 才能复用自己已持有的标签页；换 task 名反而会撞 TAB_OWNERSHIP_CONFLICT
    ap.add_argument("--task", default="yb-w")
    ap.add_argument("--instance", default=DEFAULT_INSTANCE)
    ap.add_argument("--state", default="available")
    ap.add_argument("--filter", default=None)
    args = ap.parse_args()
    env = make_env(args.instance)

    if args.cmd == "tabs":
        cmd_tabs(env, args)
    elif args.cmd == "state":
        cmd_state(env, args)
    elif args.cmd == "claim":
        task = args.task
        rc, out, err = call(["claim", "--task", task, "--tab", args.arg], env)
        print(out or err)
    elif args.cmd == "run":
        cmd_run(env, args)
    elif args.cmd == "finish":
        rc, out, err = call(["finish", "--task", args.task], env)
        print(out or err)


if __name__ == "__main__":
    main()
