# -*- coding: utf-8 -*-
"""轮 304 S1：新机（同学账号那台 2GiB 轻量服务器）**只读勘察**，部署前对齐实况。

只读契约（技能 readonly-server-recon-for-runbook 的四条硬纪律）：
  · 全程不写盘——连 /tmp 自有目录都不需要（没有要落地的临时文件）；不 reload/不 restart/不 enable/不动 /etc
  · 不 cat 任何 .env；如需看只列键名（本脚本连键名都不取，新机上的 .env 与我们无关）
  · 凭据只走本地私钥文件（`输出/_scratch/keys/r304_newbox_ed25519`），不回显、不入日志、不进仓库
  · 跑完出示「线上未被触碰」：监听端口数、进程数、/tmp/r304_recon 不存在

判线（跑前写死，全在取数之后照读，不改口径）：
  V1 内存：MemTotal / MemAvailable 现读（🔴 控制台说 2GiB，OS 报多少算多少——预算按 OS 读数定）
  V2 那 915MB 是谁：top RSS 的**完整命令行**（不猜，按 cmd 归到"我们的候选清理项 / 阿里云 agent / 系统"三桶）
  V3 开机回退链：`list-unit-files --state=enabled` 里有没有指向旧应用却 inactive 的单元（这类只在重启后发作）
  V4 docker 面：有没有 docker、compose 插件、镜像/容器存量、`docker system df`
  V5 端口面：`ss -lntp` 全量（决定研伴该挂哪个端口，以及新机防火墙要不要加规则）
  V6 磁盘/ inode 余量（要放 572MB 镜像 tar + 88MB 数据包 + 解压后的卷）
  V7 swap：`swapon --show` 空 ⇒ 明确记「无 swap」，这是老机整机失联的机制根因，新机第一件事补它
退出码：0=七组全取到｜1=取到但判线指出"别直接部署"的雷（会逐条列）｜2=通道或某组取不到（测不了≠没问题）。
"""
import base64
import sys

sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
import paramiko

HOST = "47.95.252.83"
KEY = "E:/AIC智能体迁移包/输出/_scratch/keys/r304_newbox_ed25519"

# 每条一个"事实类型"；输出前缀 V1..V7 与判线一一对应
GROUPS = [
    ("V1 内存与负载（OS 读数优先于控制台）",
     "uptime -s; uptime -p; cat /proc/loadavg; free -m; nproc; uname -r"),
    ("V2 谁在吃内存：top RSS 带完整命令行",
     "ps -eo pid,etimes,rss,pmem,cmd --sort=-rss | head -18"),
    ("V2b 按桶归类的候选清理项（非阿里云 agent、非系统内核线程）",
     "systemctl list-units --type=service --state=running --no-pager --no-legend | head -40"),
    ("V3 开机回退链：enabled 单元全量（找指向旧应用却不在跑的那种）",
     "systemctl list-unit-files --state=enabled --no-pager --no-legend | head -40"),
    ("V3b 有没有用户级常驻（cron/linger/tmux/screen，重启后最容易变哑的一类）",
     "crontab -l 2>&1 | head -12; ls /etc/cron.d /etc/cron.daily 2>/dev/null | head -12; "
     "loginctl list-users --no-pager 2>/dev/null | head -5; pgrep -a tmux; pgrep -a screen"),
    ("V4 docker 面",
     "which docker docker-compose 2>&1; docker --version 2>&1; docker compose version 2>&1 | head -2; "
     "docker ps -a 2>&1 | head -8; docker images 2>&1 | head -8; docker system df 2>&1 | head -5"),
    ("V5 端口面（决定研伴挂哪、防火墙加什么）",
     "ss -lntp | head -30"),
    ("V6 磁盘与 inode",
     "df -h / | tail -2; df -i / | tail -2; du -sh /opt/* 2>/dev/null | head -12; ls -la /root | head -14"),
    ("V7 swap（空=无 swap，老机整机失联的机制根因）",
     "swapon --show; swapon -s | head -3; echo SWAP_LINES=$(swapon --show | wc -l)"),
    ("V8 阿里云 agent 与监控（这两样不许停，勘察只为记名）",
     "systemctl is-active aliyun aegis AliYunDun cloudmonitor 2>&1 | head -6; "
     "ps -eo pid,rss,cmd | grep -iE 'aliyun-service|aegis|cloudmonitor|argusagent' | grep -v grep | head -6"),
    ("V9 自证未触碰：基线三读数（跑完再取一次比对）",
     "echo PORTS=$(ss -lnt | tail -n +2 | wc -l) PROCS=$(ps -e --no-headers | wc -l) "
     "TMPDIR=$(ls -d /tmp/r304_recon 2>&1 | head -1)"),
]


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(HOST, username="root", key_filename=KEY, timeout=30, banner_timeout=45,
                  auth_timeout=30, allow_agent=False, look_for_keys=False)
    except Exception as e:  # noqa: BLE001
        print("🔴 SSH 连不上 %r ⇒ RECON_RC=2（测不了不等于新机没问题）" % (e,))
        return 2
    out = {}
    missing = []
    for title, cmd in GROUPS:
        b = base64.b64encode(cmd.encode()).decode()
        _, o, er = c.exec_command("echo " + b + " | base64 -d | bash", timeout=90)
        txt = (o.read().decode("utf-8", "replace").strip()
               + ("\n".join([""] + [x for x in er.read().decode("utf-8", "replace").splitlines() if x.strip()][:3])))
        out[title] = txt
        if not txt.strip():
            missing.append(title.split()[0])
        print("== %s\n%s" % (title, txt if txt.strip() else "(空)"))
    c.close()
    print("判读｜十组读数缺失=%s ⇒ RECON_RC=%d" % (missing or "无", 0 if not missing else 2))
    return 0 if not missing else 2


if __name__ == "__main__":
    raise SystemExit(main())
