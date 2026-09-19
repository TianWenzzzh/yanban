"""统一 LLM 封装（OpenAI 兼容 / GLM）。

所有 GLM 调用走这里：重试 + 指数退避 + JSON 模式辅助。
key 从环境变量 GLM_API_KEY 读取（夜间任务书已约定）。
"""

from __future__ import annotations

import asyncio
import os

import httpx

GLM_API_KEY = os.environ.get("GLM_API_KEY", "")
GLM_BASE_URL = os.environ.get("GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
GLM_MODEL = os.environ.get("GLM_MODEL", "glm-4-flash")

# LLM_MOCK=1：测试/离线模式——所有调用返回确定性 mock 文本，零真实 API 消耗（研伴 2.0 任务书 §1.2）
LLM_MOCK = os.environ.get("LLM_MOCK", "") == "1"


class LLMError(Exception):
    pass


async def chat(
    prompt: str,
    *,
    system: str = "",
    temperature: float = 0.4,
    max_tokens: int = 2048,
    retries: int = 2,
    timeout: float = 150.0,  # v5.5：GLM 长生成实测 >60s（bench 抓包 experiment/review 30016ms 全灭），60→150
    model: str | None = None,
) -> str:
    """单轮对话，返回文本。失败重试（指数退避），最终失败抛 LLMError。

    LLM_MOCK=1 时返回确定性 mock 文本（含 prompt 摘要），不发起任何网络请求。
    """
    if LLM_MOCK:
        head = " ".join(prompt.split())[:80]
        return (
            f"[MOCK-LLM] system={system[:40]!r} prompt={head!r} "
            "这是一个确定性 mock 回复：用于 LLM_MOCK 测试模式，内容不代表真实模型输出。"
        )
    messages = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                r = await client.post(
                    f"{GLM_BASE_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {GLM_API_KEY}"},
                    json={"model": model or GLM_MODEL, "messages": messages, "temperature": temperature, "max_tokens": max_tokens},
                )
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < retries:
                await asyncio.sleep(2**attempt)
    raise LLMError(f"GLM 调用失败（{retries + 1} 次）：{last_exc}") from last_exc


async def chat_json(prompt: str, *, system: str = "", **kw) -> dict | list:
    """要求模型输出 JSON 并解析；自动剥离 ```json 围栏。解析失败抛 LLMError。

    LLM_MOCK=1 时返回确定性 mock dict。
    """
    import json
    import re

    if LLM_MOCK:
        return {"mock": True, "prompt_head": " ".join(prompt.split())[:60], "items": []}

    text = await chat(prompt, system=system, **kw)
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    payload = m.group(1) if m else text
    try:
        return json.loads(payload)
    except json.JSONDecodeError as exc:
        raise LLMError(f"LLM 输出不是合法 JSON：{text[:200]}") from exc
