#!/usr/bin/env bash
# ============================================================
# 研伴 · 云端一键部署脚本（腾讯云 Lighthouse / 任意 Ubuntu 22.04+）
# 用法（root 或 sudo）：
#   1. 把 yanban-cloud.tar.gz 上传到服务器（scp / 控制台上传）
#   2. bash bootstrap.sh /root/yanban-cloud.tar.gz
# 脚本做：装 Docker → 解包 → 引导填 Key → compose 构建 → 7 端点探活
# ============================================================
set -euo pipefail

PKG="${1:-}"
[ -n "$PKG" ] && [ -f "$PKG" ] || { echo "用法: bash bootstrap.sh <yanban-cloud.tar.gz 路径>"; exit 1; }

echo "══ [1/5] 安装 Docker（已装则跳过） ══"
if command -v docker > /dev/null 2>&1; then
  echo "  ✓ Docker 已存在: $(docker --version)"
else
  # 腾讯云内网镜像源安装（免外网依赖）
  curl -fsSL https://get.docker.com | bash -s docker --mirror Aliyun \
    || (apt-get update && apt-get install -y docker.io docker-compose-plugin)
  systemctl enable --now docker
  echo "  ✓ Docker 安装完成: $(docker --version)"
fi
docker compose version > /dev/null 2>&1 || { echo "  ❌ 缺 docker compose 插件"; exit 1; }

echo "══ [2/5] 解包到 /opt/yanban ══"
mkdir -p /opt/yanban
tar -xzf "$PKG" -C /opt/yanban
cd /opt/yanban
ls | head

echo "══ [3/5] 环境变量 ══"
if [ ! -f yanban/.env ] || grep -q "在此填入" yanban/.env 2>/dev/null; then
  cp yanban/.env.example yanban/.env
  echo "  ⚠ 请执行: nano /opt/yanban/yanban/.env  填入真实 GLM_API_KEY，然后重跑本脚本"
  exit 0
fi
echo "  ✓ .env 已配置"

echo "══ [4/5] 构建并启动 7 服务（首次 5-15 分钟） ══"
cd yanban
docker compose up -d --build

echo "══ [5/5] 健康探活 ══"
PORTS=(8021 8031 8032 8033 8034 8035 8041)
fail=0
for p in "${PORTS[@]}"; do
  ok=0
  for i in $(seq 1 90); do
    [ "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health 2>/dev/null)" = "200" ] && { ok=1; break; }
    sleep 2
  done
  [ "$ok" = "1" ] && echo "  ✓ $p" || { echo "  ✗ $p"; fail=1; }
done
[ "$fail" = "0" ] || { echo "排查: docker compose ps && docker compose logs --tail=50"; exit 1; }

IP=$(curl -s -m 5 ifconfig.me 2>/dev/null || echo "<服务器公网IP>")
echo ""
echo "═══════════════════════════════════════════════"
echo "  ✅ 部署完成"
echo "  本机工作台:  http://127.0.0.1:8041/"
echo "  公网入口:    http://$IP:8041/          （需防火墙放行 8041）"
echo "  文献Partner: http://$IP:8031/rpc        （需防火墙放行 8031，ACS 端点用这个）"
echo "  群组握手:    http://$IP:8031/group/rpc"
echo "  记得在腾讯云控制台 → 轻量应用服务器 → 防火墙 → 添加规则放行 TCP 8031 与 8041"
echo "═══════════════════════════════════════════════"
