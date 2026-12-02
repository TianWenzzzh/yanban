#!/usr/bin/env bash
# 给 Caddy 追加 mcp.47.114.38.125.sslip.io 站点块（BACKLOG B-003）。
# 只追加新站点块，不修改任何既有块（AIC 的 AIP mTLS 端点与 ros1 站一律不动）。
# 任一步失败自动还原备份并 reload 回去。
set -euo pipefail

CADDYFILE=/opt/caddy/Caddyfile
CONTAINER=caddy-https
SNIPPET=/opt/yanban-agentarts/Caddyfile.mcp.snippet
HOSTNAME_NEW=mcp.47.114.38.125.sslip.io
BAK="/opt/caddy/Caddyfile.bak-$(date -u +%Y%m%dT%H%M%SZ)"

die() { printf 'FATAL: %s\n' "$*" >&2; exit 2; }
restore() {
  printf '正在还原 %s 并 reload\n' "$BAK" >&2
  cp -a "$BAK" "$CADDYFILE"
  docker exec "$CONTAINER" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile </dev/null || true
}

[ -f "$CADDYFILE" ] || die "缺 $CADDYFILE"
[ -f "$SNIPPET" ] || die "缺 $SNIPPET（先把 Caddyfile.mcp.snippet 上传到 /opt/yanban-agentarts/）"
docker ps --format '{{.Names}}' | grep -qx "$CONTAINER" || die "Caddy 容器 $CONTAINER 没在跑"
curl -s -o /dev/null -w '%{http_code}' --max-time 10 http://127.0.0.1:8043/health | grep -q 200 \
  || die "8043 后端未就绪，先跑 01_deploy_container.sh"

# 记录改动前既有站点的基线，改完必须逐条一致
before_ros1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "https://ros1.47.114.38.125.sslip.io/" || echo FAIL)
before_aip=$(curl -sk -o /dev/null -w '%{http_code}' --max-time 20 "https://47.114.38.125.sslip.io/" || echo FAIL)
printf '改动前基线：ros1=%s aip=%s\n' "$before_ros1" "$before_aip"

if grep -q "$HOSTNAME_NEW" "$CADDYFILE"; then
  printf '已存在 %s 站点块，跳过\n' "$HOSTNAME_NEW"; exit 0
fi

cp -a "$CADDYFILE" "$BAK"
printf '备份 -> %s\n' "$BAK"
{ printf '\n'; cat "$SNIPPET"; } >> "$CADDYFILE"

printf 'validate... '
if ! docker exec "$CONTAINER" caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile </dev/null; then
  restore; die "caddy validate 失败，已还原"
fi
printf 'OK\nreload... '
if ! docker exec "$CONTAINER" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile </dev/null; then
  restore; die "caddy reload 失败，已还原"
fi
printf 'OK\n'

sleep 3
after_ros1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "https://ros1.47.114.38.125.sslip.io/" || echo FAIL)
after_aip=$(curl -sk -o /dev/null -w '%{http_code}' --max-time 20 "https://47.114.38.125.sslip.io/" || echo FAIL)
printf '改动后：ros1=%s aip=%s\n' "$after_ros1" "$after_aip"
if [ "$after_ros1" != "$before_ros1" ] || [ "$after_aip" != "$before_aip" ]; then
  restore; die "既有站点状态码发生变化，已还原（这是保护 AIC 生产入口的硬门）"
fi

printf '新站点探测：'
for i in $(seq 1 12); do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "https://$HOSTNAME_NEW/health" || echo 000)
  printf ' %s' "$code"
  [ "$code" = 200 ] && break
  sleep 5   # 首次要等 ACME 签证书
done
printf '\n'
if [ "$code" != 200 ]; then
  printf '证书可能还在签或 sslip.io 触发 LE 速率限制。查日志：\n'
  docker logs --tail 30 "$CONTAINER" 2>&1 | grep -iE "acme|obtain|certificate|error" | tail -12 || true
  printf '\n既有站点已确认未受影响，新站点未就绪不构成回滚条件（保持备份 %s 以便人工决定）。\n' "$BAK"
  exit 4
fi
printf 'CADDY_ROUTE_OK https://%s/mcp\n' "$HOSTNAME_NEW"
