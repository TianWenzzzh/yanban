#!/usr/bin/env bash
# 在 47.114.38.125 上起 AgentArts MCP 容器（BACKLOG B-003）。
# 完全加法：新容器 + 新目录，不碰 AIC 七服务栈、不碰镜像、不装依赖、不 build。
# 幂等性：同名容器已存在时直接退出 3，不覆盖。
set -euo pipefail

BASE=/opt/yanban-agentarts
IMAGE=yanban-leader:latest
NAME=yanban-agentarts-mcp

say() { printf '[%s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }
die() { printf 'FATAL: %s\n' "$*" >&2; exit 2; }

# ---------- 前置检查（任一不满足就不动手） ----------
[ "$(id -u)" = 0 ] || die "需要 root"
[ -d "$BASE/core" ] || die "$BASE/core 不存在：先把当前核心树上传到这里"
[ -f "$BASE/core/agentarts/mcp_server.py" ] || die "$BASE/core/agentarts/mcp_server.py 缺失"
[ -f "$BASE/core/companion/literature/engine.py" ] || die "核心树不完整（缺 companion/literature/engine.py）"
[ -f "$BASE/mcp.env" ] || die "$BASE/mcp.env 不存在：cp mcp.env.template 过去并填 TOKEN"
[ "$(stat -c %a "$BASE/mcp.env")" = 600 ] || die "mcp.env 权限必须 600，当前 $(stat -c %a "$BASE/mcp.env")"
grep -q '^AGENTARTS_MCP_TOKEN=.\{16,\}' "$BASE/mcp.env" || die "AGENTARTS_MCP_TOKEN 为空或过短"
docker image inspect "$IMAGE" >/dev/null 2>&1 || die "本地无镜像 $IMAGE（该机 dockerhub 不可达，不能 pull）"
if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
  say "容器 $NAME 已存在，先跑 99_rollback.sh 再重来"; exit 3
fi
ss -ltn 2>/dev/null | grep -q ':8043 ' && die "8043 已被占用"

# ---------- 挂载前硬核对：当前核心树必须补齐镜像快照缺的 engine.normalize_hit ----------
say "核对挂载代码与镜像依赖的兼容性（离线、无网络）"
cat > "$BASE/precheck.py" <<'PY'
import inspect, sys
from companion.literature import engine, evidence
for n in ("normalize_hit", "dedup_papers", "topic_tokens", "filter_relevant"):
    assert hasattr(engine, n), f"engine.{n}"
assert hasattr(evidence, "grounding_report")
assert "bilingual" in inspect.signature(evidence.grounding_report).parameters
from companion.literature.providers.crossref_arxiv import ArxivProvider, CrossrefProvider
from companion.literature.providers.openalex import OpenAlexProvider
from companion.literature.providers.semantic_scholar import SemanticScholarProvider
for c in (ArxivProvider, CrossrefProvider, OpenAlexProvider, SemanticScholarProvider):
    assert hasattr(c, "safe_search") and c().name
from mcp.server.mcpserver import MCPServer
s = MCPServer(name="probe")
for a in ("tool", "custom_route", "streamable_http_app"):
    assert hasattr(s, a), a
for k in ("streamable_http_path", "json_response", "stateless_http", "host"):
    assert k in inspect.signature(s.streamable_http_app).parameters, k
import agentarts.mcp_server as m
assert m.DEFAULT_PATH == "/mcp"
print("PRECHECK_OK", "py", sys.version.split()[0])
PY
docker run --rm --pull never --network none --no-healthcheck \
  -v "$BASE/core:/app:ro" -v "$BASE/precheck.py:/tmp/precheck.py:ro" \
  --workdir /app --entrypoint python "$IMAGE" /tmp/precheck.py </dev/null \
  | tee "$BASE/precheck.out"
grep -q PRECHECK_OK "$BASE/precheck.out" || die "兼容性核对未通过，见 $BASE/precheck.out"

# ---------- 起容器 ----------
say "启动 $NAME"
docker run -d \
  --name "$NAME" \
  --restart unless-stopped \
  --pull never \
  --no-healthcheck \
  -p 127.0.0.1:8043:8043 \
  -v "$BASE/core:/app:ro" \
  --env-file "$BASE/mcp.env" \
  --memory 320m --memory-swap 384m --cpus 0.5 \
  --workdir /app \
  --entrypoint python \
  --label track=hw-agentarts \
  --label purpose=mcp-tools \
  "$IMAGE" -m agentarts.mcp_server </dev/null

# ---------- 等健康 ----------
code=000
for _ in $(seq 1 40); do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8043/health || true)
  [ "$code" = 200 ] && break
  sleep 1
done
[ "$code" = 200 ] || { docker logs --tail 40 "$NAME"; die "健康检查未通过（最后状态码 $code）"; }

say "health=200"
# 无 token 必须 401（证明 Bearer 中间件真的挂上了，不是假绿）
noauth=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 \
  -X POST http://127.0.0.1:8043/mcp -H 'Content-Type: application/json' -d '{}' || true)
[ "$noauth" = 401 ] || { docker logs --tail 40 "$NAME"; die "无 token 请求返回 $noauth，期望 401 —— 鉴权没生效"; }
say "no-token=401（鉴权生效）"

say "容器状态："
docker ps --filter "name=$NAME" --format '{{.Names}}|{{.Status}}|{{.Ports}}'
say "AIC 七服务回归："
for p in 8021 8032 8033 8034 8035 8041; do
  printf '  %s -> %s\n' "$p" "$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$p/health" || echo FAIL)"
done
printf '  18031(literature) -> %s\n' "$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 http://127.0.0.1:18031/health || echo FAIL)"
say "DEPLOY_CONTAINER_OK"
