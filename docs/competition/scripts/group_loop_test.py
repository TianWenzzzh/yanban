"""群组模式全链路联调（本地 RabbitMQ 模拟平台群组）。

流程：GroupLeaderMqClient 创建群组 → invite_partner（POST /group/rpc 下发 MQ 凭据）
      → Partner join_group 加入群组队列 → Leader 广播 Start 任务
      → Partner 真实执行多源检索并 submit_for_completion → Leader 收到结果。

前置：本地 5673 端口有 RabbitMQ（guest/guest）；Partner 已在 127.0.0.1:8036 运行。
"""

from __future__ import annotations

import asyncio
import sys

from acps_sdk.aip import ACSObject, GroupLeaderMqClient, TaskState
from acps_sdk.aip.aip_base_model import TaskCommandType

PARTNER_RPC = "http://127.0.0.1:8036/group/rpc"
PARTNER_AIC = "1.2.156.3088.1.BUPT.BNN2UD.FCVKF6.LNA1Y9.19KN"

results: list = []


async def handle_message(message) -> None:
    sender = getattr(message, "senderId", "?")
    state = getattr(getattr(message, "status", None), "state", None)
    print(f"  [Leader 收到] {type(message).__name__} sender={sender} state={state}")
    results.append((sender, state))
    if state == TaskState.AwaitingCompletion:
        products = getattr(message, "products", None) or []
        for p in products:
            for di in getattr(p, "dataItems", None) or []:
                text = getattr(di, "text", "")
                print(f"  [产物] {getattr(p, 'name', '')} {len(text)} 字 | 开头: {text[:80]!r}")


async def main() -> int:
    leader = GroupLeaderMqClient(
        leader_aic="1.2.156.3088.1.1.LDR001.LDR001.1.0002",  # partners.toml 中 Leader 的 AIC（本地联调）
        rabbitmq_host="localhost",
        rabbitmq_port=5673,
        # 模拟平台 mq-auth 的按智能体凭据：MQ 用户名 = Partner 的 AIC
        # （RabbitMQ 校验连接 user_id == 认证用户，SDK 以 AIC 作 user_id，故凭据必须与 AIC 同名）
        rabbitmq_user="1.2.156.3088.1.1.LDR001.LDR001.1.0002",  # Leader 自己的 AIC（MQ 侧已授 impersonator 标签）
        rabbitmq_password="leaderpass",
    )
    await leader.connect()
    print("✅ Leader 已连接 MQ")

    leader.set_message_handler(handle_message)

    group_id = await leader.create_group()
    print(f"✅ 群组已创建: {group_id}")

    await leader.start_consuming()

    info = await leader.invite_partner(
        partner_acs=ACSObject(aic=PARTNER_AIC),
        partner_rpc_url=PARTNER_RPC,
    )
    print(f"✅ Partner 已受邀入组: queue={getattr(info, 'queue_name', getattr(info, 'queueName', '?'))}")

    task_id = "task-group-loop-001"
    session_id = "session-group-loop-001"
    await leader.send_task_command(
        TaskCommandType.Start,
        task_id=task_id,
        session_id=session_id,
        text_content="帮我检索 multi-agent collaboration 方向的文献 3 篇",
        mentions=[PARTNER_AIC],
    )
    print("✅ 已广播 Start 任务，等待 Partner 执行（真实多源检索）…")

    for _ in range(60):
        await asyncio.sleep(2)
        if any(s == TaskState.AwaitingCompletion for _, s in results):
            print("\n✅✅ 群组全链路闭环成功：Start → 受理 → 真实执行 → AwaitingCompletion")
            await leader.send_task_command(TaskCommandType.Complete, task_id=task_id, session_id=session_id)
            await asyncio.sleep(2)
            break
    else:
        print("\n❌ 60x2s 内未收到 AwaitingCompletion")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
