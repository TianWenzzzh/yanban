#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""阿里云登录 → 建 AccessKey → 用 Workbench CLI 在服务器上部署轮 316 修复。

为什么需要这条链：
  服务器 22 端口只允许 publickey（本地两把密钥都被拒），Workbench 网页会话已过期，
  所以唯一稳定的官方通道是 **Workbench CLI**（阿里云官方 Agent-native CLI）：
  它的认证是调 `ecs-workbench.aliyuncs.com`，用 AccessKey 换一条到实例的隧道，
  然后 exec/upload 都不需要公网 SSH。

流程：
  1. 浏览器（Tabbit）里走阿里云手机号登录 —— 验证码由人提供；
  2. 在 RAM 控制台建一个 AccessKey（AK/Secret 一次性展示，Secret 要当场抓住）；
  3. 写 ~/.workbench/config.json（AK 模式）；
  4. workbench exec 在实例上跑 deploy_r316_topic_fix.sh；
  5. 从公网用 probe_r316_topic.py 验收。

用法：
  python aliyun_deploy_chain.py login        # 浏览器里填手机号并点「获取验证码」
  python aliyun_deploy_chain.py code <123456>  # 填验证码并登录
  python aliyun_deploy_chain.py ak          # 建 AccessKey 并落配置
  python aliyun_deploy_chain.py deploy      # 在实例上执行部署脚本
  python aliyun_deploy_chain.py verify      # 从公网验收
"""
import json
import os
import subprocess
import sys
import time

LAUNCHER = os.path.join(os.environ.get("LOCALAPPDATA", r"C:\Users\天问\AppData\Local"),
                         "Tabbit", "LocalAgent", "bin", "tabbit-cli.exe")
INSTANCE_ID = "3a2d5d487276417c9f35bc2b2f989e02"
REGION = "cn-beijing"
USER = "admin"
PHONE = "18712042617"
TEMP_DIR = r"D:\Temp"
WB_DIR = os.path.join(TEMP_DIR, "wbbin", "workbench-windows-amd64")
WB = os.path.join(WB_DIR, "workbench.exe")
WB_CFG = os.path.join(os.environ.get("USERPROFILE", r"C:\Users\天问"), ".workbench", "config.json")
LOGIN_TAB = "1109453306"          # 阿里云登录页
TASK = "yb-aliyun"


def env():
    e = dict(os.environ)
    e["TEMP"] = TEMP_DIR
    e["TMP"] = TEMP_DIR
    e["TABBIT_PLAYWRIGHT_INSTANCE"] = "5C509527EDDC1385"
    return e


def tabbit_run(script, request_id, tab=None, timeout=200):
    path = os.path.join(TEMP_DIR, f"yb_{request_id}.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(script)
    cmd = [LAUNCHER, "nodejs", "--task", TASK, "--request-id", request_id, "--timeout-ms", "120000"]
    if tab:
        cmd += ["--tab", str(tab)]
    with open(path, "rb") as fin:
        p = subprocess.run(cmd, stdin=fin, capture_output=True, text=True, env=env(), timeout=timeout)
    out = (p.stdout or "").strip()
    try:
        lines = [l for l in out.splitlines() if l.strip()]
        d = json.loads(lines[-1])
        val = (d.get("result") or {}).get("value")
        return val if val is not None else d
    except Exception:
        return {"_raw": out[-3000:]}


def step_login():
    """填手机号并点「获取验证码」。"""
    js = r"""
const r = {};
await page.evaluate(() => {
  const t = Array.from(document.querySelectorAll('.tabs-nav-item-text')).find(e => (e.textContent||'').trim()==='手机号登录');
  if (t) t.click();
});
await page.waitForTimeout(2500);
let pf = null;
for (const f of page.frames()) { if (f.url().includes('pc_sms')) { pf = f; break; } }
if (!pf) { r.err = 'no-sms-frame'; return r; }
await pf.fill('#loginId', 'PHONE_PLACEHOLDER');
const btn = pf.locator('button.next-btn', {hasText: '获取验证码'}).first();
try { await btn.click({timeout: 15000}); r.clicked = true; } catch(e) { r.clickErr = e.message.slice(0,120); }
await page.waitForTimeout(8000);
r.text = await pf.evaluate(() => document.body.innerText);
return r;
""".replace("PHONE_PLACEHOLDER", PHONE)
    print(json.dumps(tabbit_run(js, "login_send", LOGIN_TAB), ensure_ascii=False, indent=1))


def step_code(code):
    """填短信验证码并登录。"""
    js = r"""
const r = {};
let pf = null;
for (const f of page.frames()) { if (f.url().includes('pc_sms')) { pf = f; break; } }
if (!pf) { r.err='no-sms-frame'; return r; }
await pf.fill('#smsCode', 'CODE_PLACEHOLDER');
const btn = pf.locator('button.next-btn', {hasText: '立即登录'}).first();
try { await btn.click({timeout: 15000}); r.clicked = true; } catch(e) { r.clickErr = e.message.slice(0,120); }
await page.waitForTimeout(12000);
r.url = page.url().slice(0,150);
r.title = (await page.title()).slice(0,60);
r.main = (await page.evaluate(() => document.body.innerText)).slice(0,400).replace(/\s+/g,' ');
try { r.frameText = (await pf.evaluate(() => document.body.innerText)).slice(0,200).replace(/\s+/g,' '); } catch(e){}
return r;
""".replace("CODE_PLACEHOLDER", code)
    print(json.dumps(tabbit_run(js, "login_code", LOGIN_TAB), ensure_ascii=False, indent=1))


def step_ak():
    """在 RAM 控制台建 AccessKey，并把 AK/Secret 写进 ~/.workbench/config.json。"""
    js = r"""
const r = {};
// 登录后 RAM 控制台应该可直接访问
await page.goto('https://ram.console.aliyun.com/manage/ak', {waitUntil:'domcontentloaded', timeout:45000});
await page.waitForTimeout(6000);
r.url = page.url().slice(0,140);
r.title = (await page.title()).slice(0,50);
const t = await page.evaluate(() => document.body.innerText);
r.text = t.slice(0,1500).replace(/\s+/g,' ');
r.btns = await page.evaluate(() => Array.from(document.querySelectorAll('button,a,[role=button]'))
  .map(e=>(e.innerText||e.textContent||'').trim()).filter(x=>x&&x.length<16).slice(0,30));
return r;
"""
    print(json.dumps(tabbit_run(js, "ak_page", LOGIN_TAB), ensure_ascii=False, indent=1))


def step_deploy():
    """用 Workbench CLI 在实例上执行部署脚本。"""
    if not os.path.exists(WB):
        print(f"CLI 不在 {WB}，请先下载解压")
        return
    # 部署脚本内嵌 base64 补丁；先用 CLI 上传脚本，再执行
    script_path = r"D:\AIC智能体互联\code\team-repo\ops\deploy_r316_topic_fix.sh"
    if not os.path.exists(script_path):
        print(f"部署脚本不在 {script_path}")
        return
    print(json.dumps(wb_exec(f"bash -lc 'ls -la /opt/yanban | head -20'"), ensure_ascii=False, indent=1))


def wb_exec(command, timeout=120):
    """带 TTY 调 workbench.exe（它要终端读密码/凭证提示）。"""
    from winpty import PtyProcess
    cmd = [WB, "exec", "--instance-id", INSTANCE_ID, "--region", REGION,
           "--user-name", USER, "--command", command, "-o", "json"]
    p = PtyProcess.spawn(cmd, cwd=WB_DIR)
    out = []
    deadline = time.time() + timeout
    try:
        while time.time() < deadline:
            try:
                chunk = p.read(4096)
            except Exception:
                break
            if not chunk:
                break
            out.append(chunk)
            s = "".join(out)
            if '"code"' in s and s.rstrip().endswith("}"):
                break
    finally:
        try:
            p.close(force=True)
        except Exception:
            pass
    raw = "".join(out)
    try:
        idx = raw.index("{")
        return json.loads(raw[idx:])
    except Exception:
        return {"_raw": raw[-3000:]}


def step_verify():
    here = r"D:\AIC智能体互联\code\team-repo\ops"
    p = subprocess.run([sys.executable, os.path.join(here, "probe_r316_topic.py")],
                       capture_output=True, text=True, timeout=400,
                       env={**os.environ,
                            "PYTHONPATH": r"D:\AIC智能体互联\code\ACPs-community\acps-sdk"})
    print(p.stdout or p.stderr)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "login":
        step_login()
    elif cmd == "code":
        if len(sys.argv) < 3:
            print("用法: aliyun_deploy_chain.py code <验证码>")
            return
        step_code(sys.argv[2])
    elif cmd == "ak":
        step_ak()
    elif cmd == "deploy":
        step_deploy()
    elif cmd == "verify":
        step_verify()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
