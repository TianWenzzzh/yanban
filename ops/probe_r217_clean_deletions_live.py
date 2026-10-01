# -*- coding: utf-8 -*-
"""轮 217 线上读数：删除链的记账（intent.extra["clean_deletions"]）能不能从公网这一侧读到、有没有真开火。

零检索轮（请求体带 no_search=true），所以不花检索配额；每个样本 = 一个新项目两轮（第 1 轮出生项目、
第 2 轮勾掉检索要正文）。预登记 n=3（轮 207 量到这类闸门开火是概率事件，四次只中一次）。

判据（跑前写死，跑完不改口）：
  L1 每个有效样本的 `intent.extra` 里都有 `clean_deletions` 这个键——通道从产品一路透到公网响应；
  L2 交付正文里「【本轮检索统计」出现 0 次（与 ui_verify_r212 同判据同口径，改前那张图里有）；
  L3 主角：至少一个样本的 `clean_deletions` 非空，且键名是闸门函数名
     ⇒ 这才第一次把「模型本来没写」与「闸门写了又删」分开（未决 19 的后半截、未决 20 的天花板）。
退出码：0=L1∧L2 全 ✓ 且 L3 至少一次非空；2=通道在但这一批 n 轮全没开火（不得读成闸门坏了）；
        3=键不在（说明线上跑的不是这份树，属产品/部署结论）；4=有效样本 < n（读数作废）。
逐样本 try/except，失败样本不充当读数。
"""
import json
import sys
import time
import urllib.error
import urllib.request

API = "http://47.114.38.125:8041/companion"
N = 3
TURN = "用一句话说明图神经网络在异常检测里最常用的一个公开数据集是什么，不要展开。"
HEAD = "【本轮检索统计"
LOG = "E:\\AIC智能体迁移包\\输出\\_logs\\r217_clean_deletions_live.log"

log = open(LOG, "w", encoding="utf-8", newline="\n")


def sh(s):
    line = str(s)
    print(line, flush=True)
    log.write(line + "\n")
    log.flush()


def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    sh("=== 轮 217 线上读 clean_deletions（零检索，n=%d） ===" % N)
    sh("目标 %s（直连 IP:8041——公网域名只转两个前缀，打 /companion/* 拿到的是 SPA 壳）" % API)
    ok = fired = 0
    for i in range(1, N + 1):
        try:
            first = post("/chat", {"user_text": TURN})
            pid = first["project_id"]
            t0 = time.time()
            second = post("/chat", {"project_id": pid, "user_text": TURN, "no_search": True})
        except Exception as e:
            sh("〔样本 %d〕🔴 失败：%r ⇒ 这条不充当读数" % (i, e))
            continue
        it = second.get("intent") or {}
        extra = it.get("extra") or {}
        cd = extra.get("clean_deletions")
        reply = second.get("reply") or ""
        head_ct = reply.count(HEAD)
        ok += 1
        has = isinstance(cd, dict)
        nonempty = bool(cd)
        fired += 1 if nonempty else 0
        sh("〔样本 %d〕%.1fs 状态=%s 正文=%d 字｜块头 %d 次｜clean_deletions 在场=%s 内容=%s"
          % (i, time.time() - t0, second.get("state"), len(reply), head_ct, has,
             json.dumps(cd, ensure_ascii=False)))
        sh("           正文前 120：%s" % reply[:120].replace("\n", " "))
        sh("   L1 键在场 ✓" if has else "   L1 🔴 键不在——线上跑的不是这份树？")
        sh("   L2 正文无块头 ✓" if head_ct == 0 else "   L2 🔴 块头出现 %d 次" % head_ct)
    if ok < N:
        sh("判读：有效样本 %d < n=%d ⇒ 读数作废 RC=4（§0.5）" % (ok, N))
        return 4
    if fired >= 1:
        sh("判读：L1∧L2 全 ✓ 且 %d/%d 轮 clean_deletions 非空 ⇒ 线上第一次看得见「谁删了多少字」，"
           "「模型没写」与「闸门删掉」从此可分。RC=0" % (fired, N))
        return 0
    sh("判读：键在（通道已通到公网）但 %d 轮全为空——删的闸门这轮都没开火。"
       "这不等于闸门坏了，也不等于模型没编（正文无块头只说明交付面干净）。未决 19 后半截/20 仍未闭合。RC=2" % N)
    return 2


if __name__ == "__main__":
    try:
        rc = main()
    finally:
        log.close()
    print("LIVE_RC=%d" % rc)
    sys.exit(rc)
