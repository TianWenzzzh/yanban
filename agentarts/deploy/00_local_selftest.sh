#!/usr/bin/env bash
# 本机自证：先证明 verify_mcp_probe.py 这把尺子真的会开火，再拿去验生产。
# 顺序是刻意的 —— 仪器没自证过就用，等于没验。
#
# 🔴 本机 Git Bash 坑（2026-12-01 实测）：MSYS 会把 `/mcp` 这类环境变量值做 POSIX→Windows
#    路径转换，导致 mcp_server.py 收到 "D:/GitHub/Git/mcp"，starlette Route 断言
#    "Routed paths must start with '/'" 直接崩。必须设 MSYS_NO_PATHCONV=1。
#    Linux 服务器上不存在这个问题，deploy 脚本不受影响。
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 2   # -> code/yanban

export MSYS_NO_PATHCONV=1
export PYTHONUTF8=1
export PYTHONDONTWRITEBYTECODE=1
unset NO_PROXY || true                 # 本机 NO_PROXY 值非法，会让 httpx 在构造期就抛 InvalidURL

PORT="${PORT:-8143}"                   # 避开常用端口，多个 AI 会话共用本机
TOKEN="selftest-local-only-not-a-secret"
LOG="/tmp/yb_mcp_selftest_${PORT}.log"

export AGENTARTS_MCP_HOST=127.0.0.1
export AGENTARTS_MCP_PORT="$PORT"
export AGENTARTS_MCP_PATH=/mcp
export AGENTARTS_MCP_TOKEN="$TOKEN"

echo "=== 起本机 MCP（端口 $PORT，一次性 token）==="
uv run python -m agentarts.mcp_server > "$LOG" 2>&1 &
SRV=$!

code=000
for _ in $(seq 1 45); do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 "http://127.0.0.1:$PORT/health" 2>/dev/null || true)
  [ "$code" = 200 ] && break
  kill -0 "$SRV" 2>/dev/null || break
  sleep 1
done
echo "health=$code pid=$SRV"
if [ "$code" != 200 ]; then
  echo "--- 服务日志（末 25 行）---"; tail -25 "$LOG"
  kill "$SRV" 2>/dev/null; wait "$SRV" 2>/dev/null
  echo "SELFTEST_ABORT: 服务没起来"
  exit 2
fi

echo
echo "=== 跑探针（正向 8 门 + 负控）==="
AGENTARTS_MCP_TOKEN="$TOKEN" uv run python agentarts/deploy/verify_mcp_probe.py "http://127.0.0.1:$PORT"
rc=$?

echo
echo "=== 收尾 ==="
kill "$SRV" 2>/dev/null
wait "$SRV" 2>/dev/null
echo "PROBE_RC=$rc"
echo "服务日志留在 $LOG"
exit $rc
