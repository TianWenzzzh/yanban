#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""安全验证 → 拿到 AK/Secret → 写配置 → 用 Workbench CLI 部署 → 公网验收。

这是 aliyun_deploy_chain.py 的第二段（第一段是登录）。单独放出来是因为
「抓 AK/Secret」这一步很脆：Secret 只在弹窗里出现一次，必须当场抓住。
"""
import json
import os
import re
import subprocess
import sys
import time

LAUNCHER = os.path.join(os.environ.get("LOCALAPPDATA", r"C:\Users\天问\AppData\Local"),
                         "Tabbit", "LocalAgent", "bin", "tabbit-cli.exe")
INSTANCE_ID = "3a2d5d487276417c9f35bc2b2f989e02"
REGION = "cn-beijing"
USER = "admin"
TEMP_DIR = r"D:\Temp"
WB_DIR = os.path.join(TEMP_DIR, "wbbin", "workbench-windows-amd64")
WB = os.path.join(WB_DIR, "workbench.exe")
WB_CFG = os.path.join(os.environ.get("USERPROFILE", r"C:\Users\天问"), ".workbench", "config.json")
TASK = "yb-w"   # 与 yb_tabbit.py 用同一个 task 名，才能复用同一批标签页
TAB = "1109453306"


def env():
    e = dict(os.environ)
    e["TEMP"] = TEMP_DIR
    e["TMP"] = TEMP_DIR
    e["TABBIT_PLAYWRIGHT_INSTANCE"] = "5C509527EDDC1385"
    return e


def run_js(script, rid, tab=TAB, timeout=240):
    path = os.path.join(TEMP_DIR, f"yb_{rid}.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(script)
    cmd = [LAUNCHER, "nodejs", "--task", TASK, "--request-id", rid, "--timeout-ms", "150000"]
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


def step_verify_code(code):
    """把安全验证的验证码填进去并立即验证。"""
    js = r"""
const r = {code: 'CODE_PLACEHOLDER'};
let vf = null;
for (const f of page.frames()) { if (f.url().includes('identity_verify_tpl')) { vf = f; break; } }
if (!vf) { r.err = 'no-verify-frame'; return r; }
const inp = vf.locator('input[placeholder="输入验证码"]').first();
try { await inp.fill(r.code, {timeout: 12000}); r.filled = true; } catch(e) { r.fillErr = e.message.slice(0,90); }
const btn = vf.locator('button', {hasText:'立即验证'}).first();
try { await btn.click({timeout: 12000}); r.clicked = true; } catch(e) { r.clickErr = e.message.slice(0,90); }
await page.waitForTimeout(11000);
// 验证后应出现 AK/Secret 弹窗
const t = await page.evaluate(() => document.body.innerText);
r.akId = (t.match(/LTAI[A-Za-z0-9]+/)||[])[0] || null;
r.text = t.slice(0,900).replace(/\s+/g,' ');
await page.screenshot({path:'D:\\Temp\\yb-ak-after-verify.png'});
return r;
""".replace("CODE_PLACEHOLDER", code)
    return run_js(js, "verify_code")


def step_grab_ak():
    """从「保存结果」弹窗里把 AK ID 与 Secret 抓出来。"""
    js = r"""
const r = {};
// 弹窗里通常有 input 装着可复制的 AK/Secret
const vals = await page.evaluate(() => {
  const out = [];
  document.querySelectorAll('input,textarea').forEach(e => {
    const v = e.value || '';
    if (v && v.length >= 20 && v.length <= 60 && /^[A-Za-z0-9]+$/.test(v)) out.push(v);
  });
  // 也从 DOM 文本里捞
  const t = document.body.innerText;
  const ak = (t.match(/LTAI[A-Za-z0-9]+/)||[])[0] || null;
  const sec = (t.match(/AccessKey\s*Secret[：:\s]*\n?\s*([A-Za-z0-9]{30})/)||[])[1] || null;
  return {inputs: out, ak, sec, hasModal: /保存结果|AccessKey Secret/.test(t)};
});
r.vals = vals;
await page.screenshot({path:'D:\\Temp\\yb-ak-grab.png'});
return r;
"""
    return run_js(js, "grab_ak")


def write_cfg(ak, secret):
    os.makedirs(os.path.dirname(WB_CFG), exist_ok=True)
    cfg = {
        "current": "default",
        "profiles": {
            "default": {
                "mode": "AK",
                "access_key_id": ak,
                "access_key_secret": secret,
            }
        },
    }
    with open(WB_CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    try:
        os.chmod(WB_CFG, 0o600)
    except Exception:
        pass
    return WB_CFG


def wb_exec(command, timeout=180):
    """带 TTY 调 workbench.exe（它要终端）。"""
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
            if '"code"' in s:
                try:
                    p.wait(3000)
                except Exception:
                    pass
                break
    finally:
        try:
            p.close(force=True)
        except Exception:
            pass
    raw = "".join(out)
    try:
        return json.loads(raw[raw.index("{"):])
    except Exception:
        return {"_raw": raw[-3000:]}


def wb_upload(local, remote, timeout=240):
    from winpty import PtyProcess
    cmd = [WB, "upload", local, remote, "--instance-id", INSTANCE_ID, "--region", REGION,
           "--user-name", USER, "-f", "-o", "json"]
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
            if '"code"' in "".join(out):
                try:
                    p.wait(3000)
                except Exception:
                    pass
                break
    finally:
        try:
            p.close(force=True)
        except Exception:
            pass
    raw = "".join(out)
    try:
        return json.loads(raw[raw.index("{"):])
    except Exception:
        return {"_raw": raw[-3000:]}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "verify":
        print(json.dumps(step_verify_code(sys.argv[2]), ensure_ascii=False, indent=1))
    elif cmd == "grab":
        print(json.dumps(step_grab_ak(), ensure_ascii=False, indent=1))
    elif cmd == "exec":
        print(json.dumps(wb_exec(sys.argv[2]), ensure_ascii=False, indent=1))
    elif cmd == "upload":
        print(json.dumps(wb_upload(sys.argv[2], sys.argv[3]), ensure_ascii=False, indent=1))
    elif cmd == "verify-public":
        p = subprocess.run(
            [sys.executable, r"D:\AIC智能体互联\code\team-repo\ops\probe_r316_topic.py"],
            capture_output=True, text=True, timeout=400,
            env={**os.environ, "PYTHONPATH": r"D:\AIC智能体互联\code\ACPs-community\acps-sdk"})
        print(p.stdout or p.stderr)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
