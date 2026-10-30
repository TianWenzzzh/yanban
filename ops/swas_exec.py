#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""用阿里云 SWAS OpenAPI（命令助手）在轻量应用服务器上执行命令。

为什么是这条路：
  - 服务器 22 端口只允许 publickey，本机密钥都被拒；
  - 阿里云 Workbench 网页会话会过期，且本机 Tabbit 通道时断时续；
  - 轻量应用服务器默认装了云助手（aliyun-client），**命令助手**就是走云助手通道，
    不需要 SSH、不需要公网 —— 只需要一个带 `swas-open:*` 权限的 AK。

用法：
  python swas_exec.py "hostname; whoami"                    # 直接跑一条
  python swas_exec.py --file D:\\Temp\\deploy.sh            # 跑一个脚本文件
  python swas_exec.py --deploy-r316                          # 部署轮 316 修复
  python swas_exec.py --verify                              # 从公网验收
"""
import base64
import gzip
import json
import os
import sys
import time
import urllib.parse

import httpx

AK = os.environ.get("YB_AK", "")
SK = os.environ.get("YB_SK", "")
INSTANCE = "3a2d5d487276417c9f35bc2b2f989e02"
REGION = "cn-beijing"
DOMAIN = "swas.cn-beijing.aliyuncs.com"
VERSION = "2020-06-01"


def _sign(method, params, secret):
    canon = []
    for k in sorted(params):
        v = params[k]
        if v is None:
            continue
        canon.append(f"{urllib.parse.quote(str(k), safe='~')}={urllib.parse.quote(str(v), safe='~')}")
    sts = f"{method}&{urllib.parse.quote('/', safe='')}&{urllib.parse.quote('&'.join(canon), safe='')}"
    h = __import__("hmac").new((secret + "&").encode(), sts.encode(), __import__("hashlib").sha1).digest()
    return base64.b64encode(h).decode()


def call(action, params=None, method="GET", body=None, timeout=45, retries=4):
    params = dict(params or {})
    params.update({
        "Action": action, "Version": VERSION, "Format": "JSON",
        "AccessKeyId": AK, "SignatureMethod": "HMAC-SHA1",
        "SignatureNonce": base64.b64encode(os.urandom(12)).decode(),
        "SignatureVersion": "1.0",
        "Timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "RegionId": REGION,
    })
    params["Signature"] = _sign(method, params, SK)
    url = f"https://{DOMAIN}/?" + urllib.parse.urlencode(params)
    headers = {"Accept": "application/json"}
    last = ""
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=timeout, proxy=None, trust_env=True) as c:
                if method == "POST":
                    r = c.post(url, headers=headers,
                               content=json.dumps(body) if body is not None else None)
                else:
                    r = c.get(url, headers=headers)
            if r.status_code >= 500:
                last = f"HTTP {r.status_code}"
                time.sleep(2 + attempt * 2)
                continue
            return r.status_code, r.text
        except Exception as e:
            # 出口代理偶发 502 —— 重试即可
            last = f"{type(e).__name__}: {str(e)[:120]}"
            time.sleep(2 + attempt * 2)
    return 599, f"重试 {retries} 次仍失败：{last}"


def run_command(script, timeout=180, poll=4):
    """在实例上跑脚本，返回 (stdout, status, exitcode)。"""
    # SWAS 的 RunCommand 必须带 Name（命令名），否则报 MissingName。
    s, t = call("RunCommand", {
        "RegionId": REGION, "InstanceId": INSTANCE, "Type": "RunShellScript",
        "Name": f"yb-{int(time.time()) % 100000}",
        "CommandContent": script, "Timeout": timeout, "WorkingDir": "/root",
    })
    if s != 200:
        raise RuntimeError(f"RunCommand 失败 HTTP {s}: {t[:400]}")
    d = json.loads(t)
    # SWAS 返回的是 InvokeId（不是 CommandId），用它去查执行结果。
    invoke_id = d.get("InvokeId") or d.get("CommandId")
    if not invoke_id:
        raise RuntimeError(f"没有拿到 InvokeId: {t[:300]}")
    deadline = time.time() + timeout + 40
    while time.time() < deadline:
        time.sleep(poll)
        s2, t2 = call("DescribeCommandInvocations", {
            "RegionId": REGION, "InvokeId": invoke_id,
        })
        if s2 != 200:
            time.sleep(poll)
            continue
        try:
            cInv = json.loads(t2).get("CommandInvocations") or []
        except Exception:
            continue
        if not cInv:
            continue
        # 结果在 CommandInvocations[].InvokeInstances[] 里（每台实例一条）
        inst = (cInv[0].get("InvokeInstances") or [{}])[0]
        status = inst.get("InvocationStatus")
        if status in ("Success", "Failed", "Timeout", "Stopped", "Cancelled"):
            out = inst.get("Output") or ""
            try:
                out = base64.b64decode(out).decode("utf-8", "replace")
            except Exception:
                pass
            return out, status, inst.get("ExitCode")
    raise TimeoutError("命令执行超时")


def main():
    if not AK or not SK:
        print("需要 YB_AK / YB_SK 环境变量", file=sys.stderr)
        return 1
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    if args[0] == "--file":
        script = open(args[1], encoding="utf-8").read()
    elif args[0] == "--deploy-r316":
        script = open(r"D:\AIC智能体互联\code\team-repo\ops\deploy_r316_topic_fix.sh",
                      encoding="utf-8").read()
    elif args[0] == "--verify":
        p = subprocess.run(
            [sys.executable, r"D:\AIC智能体互联\code\team-repo\ops\probe_r316_topic.py"],
            capture_output=True, text=True, timeout=400,
            env={**os.environ, "PYTHONPATH": r"D:\AIC智能体互联\code\ACPs-community\acps-sdk"})
        print(p.stdout or p.stderr)
        return 0
    else:
        script = args[0]
    out, status, code = run_command(script)
    print(f"--- status={status} exit={code} ---")
    print(out)
    return 0


if __name__ == "__main__":
    import subprocess
    sys.exit(main())
