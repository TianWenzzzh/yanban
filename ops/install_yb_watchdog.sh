#!/bin/bash
# 安装/更新 yb_watchdog.sh（root cron 每 2 分钟跑一次；负责 yanban-amp-ship 等容器的自愈）。
#
# 单一真相：与本脚本同目录的 yb_watchdog.sh。两种用法：
#   A) 服务器上直接装：   bash install_yb_watchdog.sh [--self-test]
#   B) 本机一键（阿里云命令助手）：
#        bash install_yb_watchdog.sh --emit-remote > /tmp/i.sh
#        python ops/swas_exec.py --file /tmp/i.sh
#
# 语义：先备份线上现有件 → bash -n 语法检查 → 原子替换（install 到临时名再 mv）。
# --self-test：装完立刻删掉 yanban-amp-ship，跑一次 watchdog，验证 8 秒内自愈（会短暂断心跳）。
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
SRC="${SRC:-$HERE/yb_watchdog.sh}"
DST="${DST:-/usr/local/bin/yb_watchdog.sh}"
SELF_TEST=0
EMIT=0

for a in "$@"; do
  case "$a" in
    --self-test) SELF_TEST=1 ;;
    --emit-remote) EMIT=1 ;;
    --src=*) SRC="${a#--src=}" ;;
    --dst=*) DST="${a#--dst=}" ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "未知参数 $a" >&2; exit 2 ;;
  esac
done

[ -f "$SRC" ] || { echo "找不到源文件 $SRC" >&2; exit 2; }

if [ "$EMIT" = 1 ]; then
  B64=$(base64 -w0 < "$SRC")
  cat <<EMIT_EOF
set -e
echo '$B64' | base64 -d > /tmp/yb_watchdog.new
bash -n /tmp/yb_watchdog.new
if [ -f $DST ] && cmp -s /tmp/yb_watchdog.new $DST; then echo WATCHDOG_ALREADY_CURRENT; wc -l < $DST; exit 0; fi
[ -f $DST ] && cp -p $DST $DST.bak_\$(date +%Y%m%d%H%M%S)
install -m 755 /tmp/yb_watchdog.new /usr/local/bin/.yb_watchdog.new
mv -f /usr/local/bin/.yb_watchdog.new $DST
echo WATCHDOG_INSTALLED
wc -l < $DST
EMIT_EOF
  exit 0
fi

if [ -f "$DST" ] && cmp -s "$SRC" "$DST"; then
  echo WATCHDOG_ALREADY_CURRENT
else
  [ -f "$DST" ] && cp -p "$DST" "$DST.bak_$(date +%Y%m%d%H%M%S)"
  bash -n "$SRC"
  install -d "$(dirname "$DST")"
  install -m 755 "$SRC" "$(dirname "$DST")/.yb_watchdog.new"
  mv -f "$(dirname "$DST")/.yb_watchdog.new" "$DST"
  echo WATCHDOG_INSTALLED
fi
wc -l < "$DST"

if [ "$SELF_TEST" = 1 ]; then
  docker rm -f yanban-amp-ship >/dev/null 2>&1 || true
  bash "$DST"
  sleep 8
  if docker ps --filter name=yanban-amp-ship --format '{{.Names}}' | grep -q .; then
    echo SELF_TEST_PASS
  else
    echo SELF_TEST_FAIL
    exit 3
  fi
fi
