#!/bin/bash
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# yanban-amp-ship：平台心跳上报器（在 compose 之外，被清理后要能自己回来）
# 重建时必须换一份新位点文件：老位点会把停机期间积压的心跳按“当前时间”回灌平台
if ! docker ps --filter name=yanban-amp-ship --filter status=running --format "{{.Names}}" | grep -q .; then
logger -t yb-watchdog "yanban-amp-ship not running -> recreate"
docker rm -f yanban-amp-ship >/dev/null 2>&1
rm -f /root/yanban_amp_ship/amp_ship_state_wd.json
docker run -d --name yanban-amp-ship --restart unless-stopped --network yanban_default \
  --entrypoint python3 -e AMP_STATE=/ship/amp_ship_state_wd.json \
  -v yanban_shared-logs:/logs:ro -v /root/yanban_amp_ship:/ship \
  yanban-literature:latest /ship/amp_ship_r308c.py >/dev/null 2>&1
docker ps --filter name=yanban-amp-ship --format "{{.Names}}" | grep -q . || logger -t yb-watchdog "yanban-amp-ship recreate FAILED"
fi
for c in $(docker ps -a --filter status=exited --filter name=yanban- --format "{{.Names}}"); do
logger -t yb-watchdog "$c was stopped -> start"
docker start "$c" >/dev/null 2>&1
done
if ! docker ps -a --filter name=yanban-aip-tls --format "{{.Names}}" | grep -q .; then
logger -t yb-watchdog "yanban-aip-tls missing -> recreate"
NET=$(docker inspect yanban-literature-1 --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' | awk '{print $1}')
[ -n "$NET" ] && docker run -d --name yanban-aip-tls --restart unless-stopped --network "$NET" -p 8443:8443 -v /root/yanban_tls_r308/certs:/certs:ro -v /root/yanban_tls_r308/proxy.py:/proxy.py:ro --entrypoint python3 yanban-literature:latest /proxy.py >/dev/null 2>&1
fi
check() {
p=$1; s=$2
c=$(docker ps --format "{{.Names}} {{.Ports}}" | grep -E ":$p[-/]" | head -1 | cut -d" " -f1)
[ -z "$c" ] && return 0
if [ "$s" = "https" ]; then
curl -fsSk -m 15 "$s://127.0.0.1:$p/health" >/dev/null 2>&1
else
curl -fsS -m 15 "$s://127.0.0.1:$p/health" >/dev/null 2>&1
fi || { logger -t yb-watchdog "$c (:$p) unhealthy -> restart"; docker restart "$c" >/dev/null 2>&1; }
}
for p in 8021 8031 8032 8033 8034 8035 8041; do check $p http; done
check 8443 https
exit 0
