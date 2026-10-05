# -*- coding: utf-8 -*-
"""轮 304 S2：新机清理（🔴 只停不删）＋补 swap＋装 docker，为研伴腾出可跑的余量。

为什么是这三件（都来自 输出/_logs/r304_newbox_recon.log 的现读，不是猜）：
  · V2 现读：mysqld 411MB + java(/root/app.jar, a05.service) 200MB + nginx + 系统噪声
    ⇒ 1613MB 的机器上 available 只剩 685MB，而研伴整套实测约 0.6GiB（老机现读）——不放邻居就装不下。
  · V7 现读：`swapon --show` 零行 ⇒ **无 swap**。老机两次整机失联（01:0x 与 16:04）的机制就是
    "内存耗尽但没有 swap ⇒ 用户态 fork 不出来"，新机必须先把这层垫上。
  · V4 现读：`docker: command not found` ⇒ 没有容器运行时，`docker load` 的前提不成立。

四条自律（写死，别在下一轮被"顺手"突破）：
  1. **只 stop + disable，绝不 rm/删文件/改数据**；同学 `/root` 下有 app.jar、a05_full_dump.sql、app.env，
     一个字节都不动（勘察时也没 cat 过 app.env）。
  2. **不停 aliyun-service / aegis / cloudmonitor**：命令助手与控制台内存曲线都靠它们，
     停了就又是"通道外量不到"。
  3. 动手前把"原本在跑什么"落成清单（远端 /root/yanban_migration/RESTORE_neighbors.txt ＋ 本地日志），
     复原是**一条命令一个单元**，不靠记忆。
  4. 每一步都现读 before/after，判定行现数它比了几件。
退出码：0=三件都到位（邻居已停、swap 在用、docker 可用）｜1=判据不满足｜2=通道/工具坏了。
"""
import base64
import sys

sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
import paramiko

HOST = "47.95.252.83"
KEY = "E:/AIC智能体迁移包/输出/_scratch/keys/r304_newbox_ed25519"
NEIGHBORS = ["a05.service", "mysql.service", "nginx.service",
             "multipathd.service", "ModemManager.service", "tuned.service", "udisks2.service"]
SWAP_GB = 4


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(HOST, username="root", key_filename=KEY, timeout=30,
                  allow_agent=False, look_for_keys=False)
    except Exception as e:  # noqa: BLE001
        print("🔴 SSH 连不上 %r ⇒ PREP_RC=2" % (e,))
        return 2

    def r(cmd, to=300):
        _, o, er = c.exec_command("echo " + base64.b64encode(cmd.encode()).decode() + " | base64 -d | bash",
                                  timeout=to)
        txt = o.read().decode("utf-8", "replace").strip()
        e2 = er.read().decode("utf-8", "replace").strip()
        return txt + (("\n".join([""] + [x for x in e2.splitlines() if x.strip()][:4])) if e2 else ""), \
            o.channel.recv_exit_status()

    lst = " ".join(NEIGHBORS)
    print("== N0 停之前：邻居单元状态与内存")
    o, _ = r("systemctl is-active " + lst + " | paste -d' ' <(echo " + lst + ") - ; free -m | head -3")
    print(o)
    # N1 先把"原本在跑什么"存成复原清单（enabled 状态也记进去，disable 是可逆的，但清单要能逐条还原）
    o, rc = r("mkdir -p /root/yanban_migration && printf '%s\\n' "
              "\"# 复原：systemctl enable --now <unit>（本文件由轮 304 迁移脚本生成，只停未删）\" > /root/yanban_migration/RESTORE_neighbors.txt; "
              "for u in " + lst + "; do echo \"$u $(systemctl is-enabled $u 2>&1) $(systemctl is-active $u 2>&1)\" "
              ">> /root/yanban_migration/RESTORE_neighbors.txt; done; cat /root/yanban_migration/RESTORE_neighbors.txt")
    print("== N1 复原清单已落 /root/yanban_migration/RESTORE_neighbors.txt\n" + o)
    # N2 只 stop + disable；🔴 这里没有任何 rm
    o, rc = r("systemctl stop " + lst + " 2>&1 | tail -3; systemctl disable " + lst + " 2>&1 | tail -6; "
              "echo AFTER_STOP; free -m | head -3; ps -eo pid,rss,cmd --sort=-rss | head -6")
    print("== N2 stop+disable 后\n" + o)
    # N3 swap：没有才建（幂等）；写 fstab 用追加一行带标记，不重写文件
    o, rc = r("if [ \"$(swapon --show | wc -l)\" = \"0\" ]; then "
              "fallocate -l " + str(SWAP_GB) + "G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile "
              "&& echo SWAP_ON_NEW; else echo SWAP_ALREADY; fi; "
              # 🔴 fstab 的行内 `#` 注释不是合法语法（util-linux 只认行首注释），会把 fsck 那两列污染成
              #    带井号的串 ⇒ 标记行单独占一行，条目行保持干净。
              "grep -q 'yanban-r304' /etc/fstab || printf '%s\\n%s\\n' "
              "'# yanban-r304 migration swap（撤销：swapoff /swapfile、删这两行、rm /swapfile）' "
              "'/swapfile none swap sw,pri=1 0 0' >> /etc/fstab; "
              "swapon --show; free -m | head -3; tail -3 /etc/fstab")
    print("== N3 swap（%dG）\n%s" % (SWAP_GB, o))
    # N4 docker：Ubuntu 24.04 自带 docker.io 与 docker-compose-v2（`docker compose`），不外加仓库源
    o, rc = r("export DEBIAN_FRONTEND=noninteractive; apt-get update -qq 2>&1 | tail -2; "
              "apt-get install -y -qq docker.io docker-compose-v2 2>&1 | tail -6; "
              "systemctl enable --now docker 2>&1 | tail -2; "
              "echo DOCKER_VER=$(docker --version 2>&1); echo COMPOSE_VER=$(docker compose version 2>&1 | head -1); "
              "echo DOCKER_ACTIVE=$(systemctl is-active docker)", to=900)
    print("== N4 docker 安装\n" + o)
    n4 = o
    # N5 终读：内存/swap/端口面（确认我们没在监听面留东西，也确认邻居端口已释放）
    o, rc = r("free -m; swapon --show; echo PORTS=$(ss -lnt | tail -n +2 | wc -l); ss -lntp | head -14; "
              "df -h / | tail -1; docker info --format 'server={{.ServerVersion}} driver={{.Driver}}' 2>&1 | head -2")
    print("== N5 终读\n" + o)
    avail = None
    for ln in o.splitlines():
        if ln.startswith("Mem:"):
            f = ln.split()
            if len(f) >= 7:
                avail = int(f[6])
    ok_swap = "Swap:" in o and "/swapfile" in o
    # 🔴 判定行只能用它**声称要判的那份读数**：上一版在这里找 `DOCKER_ACTIVE=active`，
    #    可那串是 N4 打的、`o` 里只有 N5 ⇒ 明明装好了却判 False（一条假红）。
    #    docker 的"就绪"以 N5 现读的 `docker info` 为准（server 版本 + driver），
    #    N4 的安装输出只作旁证一起打印。
    ok_docker = ("server=" in o and "driver=overlayfs" in o)
    print("旁证｜N4 安装输出里的 DOCKER_ACTIVE 行=%s"
          % ([x for x in n4.splitlines() if x.startswith("DOCKER_ACTIVE=")] or ["(无)"])[0])
    print("判读｜available=%sMB（勘察时 685MB）｜swap 在用=%s｜docker 就绪=%s（判据=N5 的 docker info）⇒ PREP_RC=%d"
          % (avail, ok_swap, ok_docker, 0 if (avail and avail >= 1000 and ok_swap and ok_docker) else 1))
    c.close()
    return 0 if (avail and avail >= 1000 and ok_swap and ok_docker) else 1


if __name__ == "__main__":
    raise SystemExit(main())
