"""AgentArts MCP 服务端到端验证探针（BACKLOG B-003 验收门）。

用法：
    AGENTARTS_MCP_TOKEN=xxx uv run python agentarts/deploy/verify_mcp_probe.py [BASE_URL]
    默认 BASE_URL = http://127.0.0.1:8043

设计原则：
- token 只从环境变量读，绝不进 argv / 日志 / stdout。
- 每条门都打印实测读数；任一门失败 → 非零退出码 + 末尾列出失败项。
- 含一条负控（gate 8）：故意喂一个不存在的引用编号，工具必须判出问题。
  负控不红说明"尺子没有分辨力"，此时即使正向门全过也判 FAIL。
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8043").rstrip("/")
TOKEN = os.environ.get("AGENTARTS_MCP_TOKEN", "").strip()
MCP_URL = f"{BASE}/mcp"
HEALTH_URL = f"{BASE}/health"
TIMEOUT = 180.0

failures: list[str] = []


def gate(no: int, label: str, ok: bool, detail: str = "") -> bool:
    print(f"{'PASS' if ok else 'FAIL'} gate{no} {label}" + (f" | {detail}" if detail else ""), flush=True)
    if not ok:
        failures.append(f"gate{no} {label}")
    return ok


async def main() -> int:
    if not TOKEN:
        print("FATAL: 环境变量 AGENTARTS_MCP_TOKEN 为空，无法做鉴权门", flush=True)
        return 2

    # ---------- gate 1: health 免鉴权 ----------
    async with httpx.AsyncClient(timeout=30.0) as c:
        r = await c.get(HEALTH_URL)
        body = r.text[:200]
        gate(1, "GET /health 免鉴权 200", r.status_code == 200 and "ok" in body, f"{r.status_code} {body}")

        # ---------- gate 2/3: 无 token / 错 token 必须 401 ----------
        r2 = await c.post(MCP_URL, json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
                          headers={"Accept": "application/json, text/event-stream"})
        gate(2, "POST /mcp 无 token → 401", r2.status_code == 401, f"实测 {r2.status_code}")

        r3 = await c.post(MCP_URL, json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
                          headers={"Accept": "application/json, text/event-stream",
                                   "Authorization": "Bearer definitely-not-the-token"})
        gate(3, "POST /mcp 错 token → 401", r3.status_code == 401, f"实测 {r3.status_code}")

    # ---------- gate 4-8: 真 MCP 协议握手与工具调用 ----------
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client

    auth = httpx.AsyncClient(headers={"Authorization": f"Bearer {TOKEN}"}, timeout=TIMEOUT)
    try:
        async with streamable_http_client(MCP_URL, http_client=auth) as streams:
            read_stream, write_stream = streams[0], streams[1]
            async with ClientSession(read_stream, write_stream) as session:
                init = await session.initialize()
                si = getattr(init, "server_info", None)
                name = getattr(si, "name", "?")
                ver = getattr(si, "version", "?")
                proto = getattr(init, "protocol_version", "?")
                gate(4, "initialize 握手成功且 serverInfo 正确",
                     name == "yanban-evidence-tools", f"name={name} version={ver} protocol={proto}")

                tools = await session.list_tools()
                names = sorted(t.name for t in tools.tools)
                gate(5, "tools/list 恰好两个工具",
                     names == ["ground_claims", "search_literature"], f"实测 {names}")

                # ---------- gate 6: 真实文献检索 ----------
                query = os.environ.get("PROBE_QUERY", "multi-agent LLM collaboration")
                res = await session.call_tool("search_literature", {"query": query, "limit": 5})
                payload = _structured(res)
                papers = (payload or {}).get("papers", [])
                count = (payload or {}).get("count")
                ok6 = bool(papers) and count == len(papers) and count >= 1
                gate(6, f"search_literature('{query}') 返回真实论文", ok6,
                     f"count={count}")
                for i, p in enumerate(papers[:5], 1):
                    print(f"     [{i}] {p.get('year')} | {(p.get('title') or '')[:78]} | "
                          f"doi={p.get('doi') or '-'} | id={p.get('id') or '-'} | oa={p.get('open_access')}",
                          flush=True)

                if not papers:
                    gate(7, "ground_claims（依赖 gate6 的 papers）", False, "无论文可核对，跳过")
                    gate(8, "负控：编造引用必须被判出", False, "无论文可核对，跳过")
                    return _finish()

                # ---------- gate 7: 用真实论文的第一篇构造一个"确实有依据"的句子 ----------
                p0 = papers[0]
                title0 = (p0.get("title") or "").strip()
                grounded_text = f"已有研究提出了 {title0} 这一工作 [1]。"
                res7 = await session.call_tool("ground_claims",
                                               {"text": grounded_text, "papers": papers, "bilingual": False})
                g7 = _structured(res7) or {}
                cov = g7.get("coverage")
                gate(7, "ground_claims 对真实引用的核对返回可读台账",
                     g7.get("cited_sentences", 0) >= 1 and cov is not None,
                     f"cited={g7.get('cited_sentences')} grounded={g7.get('grounded')} "
                     f"coverage={cov} true_gap={g7.get('true_gap')} misnumbered={g7.get('misnumbered')}")

                # ---------- gate 8: 负控 —— 引用一个不存在的编号 ----------
                bad_text = "该领域已有大量实证证明本方法在所有基准上都优于人类专家 [99]。"
                res8 = await session.call_tool("ground_claims",
                                               {"text": bad_text, "papers": papers, "bilingual": False})
                g8 = _structured(res8) or {}
                flagged = (g8.get("misnumbered", 0) + g8.get("true_gap", 0)) >= 1
                gate(8, "负控：编造的 [99] 引用必须被判为无依据/编号错误", flagged,
                     f"cited={g8.get('cited_sentences')} grounded={g8.get('grounded')} "
                     f"misnumbered={g8.get('misnumbered')} true_gap={g8.get('true_gap')} "
                     f"coverage={g8.get('coverage')}")
    finally:
        await auth.aclose()

    return _finish()


def _structured(res) -> dict | None:
    sc = getattr(res, "structured_content", None)
    if isinstance(sc, dict):
        return sc
    for item in getattr(res, "content", []) or []:
        text = getattr(item, "text", None)
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                continue
    return None


def _finish() -> int:
    print("", flush=True)
    if failures:
        print(f"VERIFY_FAIL {len(failures)} 项: {failures}", flush=True)
        return 1
    print("VERIFY_ALL_OK", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
