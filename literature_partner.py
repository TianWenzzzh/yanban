"""研伴·文献检索智能体 v1（真实能力版）。

与梧桐平台已提交 ACS（agent_id 01a06c73-9263-7171-a575-05b0dedbf68a）的两个技能一一对应：
- yanban.literature.search         → arXiv API 真实检索（中英文主题词，无需 API key）
- yanban.literature.review-framework → GLM 生成综述框架（OpenAI 兼容接口）

行为契约（与 ACS 描述一致）：
- 缺研究主题 → awaiting-input 提示补充
- 输入含"综述/框架/脉络/开题" → 综述框架技能；否则 → 检索技能
- 检索失败（网络等） → failed；生成失败 → failed
"""

from __future__ import annotations

import asyncio
import os
import re
import xml.etree.ElementTree as ET
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from acps_sdk.aip import (
    Product,
    TaskCommand,
    TaskResult,
    TaskState,
    TextDataItem,
)
from acps_sdk.aip.aip_rpc_server import (
    CommandHandlers,
    DefaultHandlers,
    TaskManager,
    add_aip_rpc_router,
)
from acps_sdk.amp import AccessBody, AccessEmitter, AccessParticipant, AccessRequest, AccessResponse, ErrorInfo, HeartbeatEmitter
from fastapi import FastAPI

# 占位 AIC（梧桐审核通过后替换为平台分配的正式 AIC）
PARTNER_AIC = "1.2.156.3088.1.BUPT.BNN2UD.FCVKF6.LNA1Y9.19KN"
PARTNER_NAME = "yanban-literature"

GLM_API_KEY = os.environ.get("GLM_API_KEY", "")
GLM_BASE_URL = os.environ.get("GLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
GLM_MODEL = os.environ.get("GLM_MODEL", "glm-4-flash")

AMP_LOG_DIR = Path(os.environ.get("AMP_LOG_DIR", "./logs"))
AMP_LOG_DIR.mkdir(parents=True, exist_ok=True)
heartbeat = HeartbeatEmitter(AMP_LOG_DIR / f"amp_heartbeat_{PARTNER_NAME}.jsonl", aic=PARTNER_AIC)
access_emitter = AccessEmitter(AMP_LOG_DIR / f"amp_access_{PARTNER_NAME}.jsonl", aic=PARTNER_AIC)

ATOMIC = "{http://www.w3.org/2005/Atom}"
REVIEW_KEYWORDS = ("综述", "框架", "脉络", "开题", "研究空白", "相关工作")
GREETINGS = ("你好", "您好", "hello", "hi", "在吗", "谢谢", "再见", "是什么", "介绍一下你")


def _input_text(command: TaskCommand) -> str:
    for item in command.dataItems or []:
        if isinstance(item, TextDataItem):
            return item.text
    return ""


def _extract_topic(text: str) -> str:
    """从自然语言输入提取研究主题（去指令词，保留核心）。"""
    t = re.sub(r"帮我|请|检索|查找|搜索|调研|梳理|整理|一下|关于|方向的|文献|论文|综述|框架|开题|报告|近?五?三?年|\d+\s*篇", "", text)
    return re.sub(r"\s+", " ", t).strip()


async def _arxiv_search(topic: str, limit: int) -> str:
    """调 arXiv API 真实检索，返回结构化文献清单（Markdown）。"""
    query = " AND ".join(f"all:{w}" for w in topic.split() if w)
    url = "https://export.arxiv.org/api/query"
    params = {"search_query": query or f"all:{topic}", "start": 0, "max_results": min(limit, 20), "sortBy": "relevance"}
    last_exc = None
    root = None
    for attempt in range(3):  # arXiv 限流/抖动退避：429/5xx/超时 均指数退避重试
        try:
            async with httpx.AsyncClient(timeout=45) as client:
                r = await client.get(url, params=params)
            if r.status_code == 200:
                root = ET.fromstring(r.text)
                break
            if r.status_code == 429 or r.status_code >= 500:
                last_exc = RuntimeError(f"arXiv HTTP {r.status_code}")
                await asyncio.sleep(10 * (attempt + 1))
                continue
            r.raise_for_status()
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            await asyncio.sleep(10 * (attempt + 1))
            continue
    else:
        raise RuntimeError(
            f"arXiv 访问受限或超时（{type(last_exc).__name__ if last_exc else 'unknown'}），已自动重试 2 次仍失败。"
            "请约 1 分钟后重试。"
        ) from last_exc
    if root is None:
        raise RuntimeError("arXiv 响应异常")
    lines = [f"主题「{topic}」arXiv 检索结果：", ""]
    n = 0
    for entry in root.findall(f"{ATOMIC}entry"):
        title = re.sub(r"\s+", " ", (entry.findtext(f"{ATOMIC}title") or "").strip())
        authors = [a.findtext(f"{ATOMIC}name") for a in entry.findall(f"{ATOMIC}author")][:3]
        published = (entry.findtext(f"{ATOMIC}published") or "")[:10]
        link = entry.findtext(f"{ATOMIC}id") or ""
        summary = re.sub(r"\s+", " ", (entry.findtext(f"{ATOMIC}summary") or "").strip())[:150]
        n += 1
        lines.append(f"{n}. **{title}**")
        lines.append(f"   作者：{', '.join(filter(None, authors))} ｜ {published} ｜ {link}")
        lines.append(f"   摘要：{summary}…")
    if n == 0:
        return f"主题「{topic}」在 arXiv 未检索到结果，建议更换关键词（如英文术语）。"
    return "\n".join(lines)


async def _glm_review(topic: str, purpose: str) -> str:
    """调 GLM 生成综述框架（Markdown 提纲）。"""
    prompt = (
        f"你是科研综述顾问。针对研究主题「{topic}」，用途「{purpose or '学位论文相关工作章节'}」，"
        "生成一份结构化综述框架（Markdown）：包含 1) 研究脉络分期 2) 主要技术路线对比（表格）"
        "3) 代表性工作分组 4) 研究空白与未来方向。每个部分给出要点与建议引用的检索关键词。控制在 600 字内。"
    )
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            f"{GLM_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {GLM_API_KEY}"},
            json={"model": GLM_MODEL, "messages": [{"role": "user", "content": prompt}], "max_tokens": 1024},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


hb_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global hb_task
    hb_task = asyncio.create_task(heartbeat.run_periodic(15), name="amp-heartbeat")
    yield
    hb_task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await hb_task


app = FastAPI(title="研伴·文献检索智能体", lifespan=lifespan)


def _with_sender(task: TaskResult) -> TaskResult:
    task.senderId = PARTNER_AIC
    return task


async def on_start(command: TaskCommand, task: TaskResult | None) -> TaskResult:
    if task:
        return _with_sender(task)

    raw = _input_text(command)
    topic = _extract_topic(raw)
    is_review = any(k in raw for k in REVIEW_KEYWORDS)

    lowered = raw.strip().lower()
    is_greeting = (len(raw.strip()) <= 8 and lowered.rstrip("!！.?？") in {g for g in GREETINGS}) or any(
        lowered.startswith(g) for g in GREETINGS
    )
    if len(topic) < 2 or is_greeting:
        return _with_sender(TaskManager.create_task(
            command,
            initial_state=TaskState.AwaitingInput,
            data_items=[TextDataItem(text="请补充研究主题。示例：'检索多智能体协作方向的文献' 或 '帮我整理RAG综述框架'。")],
        ))

    task = TaskManager.create_task(command, initial_state=TaskState.Working)
    try:
        if is_review:
            content = await _glm_review(topic, purpose=raw[:30])
            skill = "yanban.literature.review-framework"
        else:
            m = re.search(r"(\d+)\s*篇", raw)
            content = await _arxiv_search(topic, limit=int(m.group(1)) if m else 10)
            skill = "yanban.literature.search"
    except Exception as exc:  # noqa: BLE001
        return _with_sender(TaskManager.update_task_status(
            task.taskId, TaskState.Failed, data_items=[TextDataItem(text=f"能力调用失败：{exc}")],
        ))

    TaskManager.set_products(
        task.taskId,
        [Product(id=f"{skill}-{task.taskId[:8]}", name=skill, dataItems=[TextDataItem(text=content)])],
    )
    updated = TaskManager.update_task_status(task.taskId, TaskState.AwaitingCompletion)
    return _with_sender(updated)


async def on_continue(command: TaskCommand, task: TaskResult) -> TaskResult:
    TaskManager.add_command_to_history(task.taskId, command)
    raw = _input_text(command)
    topic = _extract_topic(raw)
    if len(topic) < 2:
        return _with_sender(task)
    # 复用 on_start 的执行逻辑（continue 视为补充后的重试）
    result = await on_start(command, None)
    if result.status.state == TaskState.AwaitingCompletion:
        TaskManager.set_products(task.taskId, (result.products or []))
        updated = TaskManager.update_task_status(task.taskId, TaskState.AwaitingCompletion)
        return _with_sender(updated)
    # 保留原 taskId，同步失败/拒绝态
    return _with_sender(TaskManager.update_task_status(task.taskId, result.status.state, data_items=result.status.dataItems))


handlers = CommandHandlers(
    on_start=on_start,
    on_continue=on_continue,
    on_get=DefaultHandlers.get,
    on_cancel=DefaultHandlers.cancel,
    on_complete=DefaultHandlers.complete,
)

# 本地开发态关闭身份绑定；接入梧桐（mTLS 证书就绪）后开启
from identity_mode import identity_binding_enabled as _identity_binding  # noqa: E402
add_aip_rpc_router(app, "/rpc", handlers, identity_binding_enabled=_identity_binding())


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "agent": PARTNER_NAME, "aic": PARTNER_AIC, "glm": bool(GLM_API_KEY)}
