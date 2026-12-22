"""本机实验环境。各服务独立监听临时端口，退出实验即关停。"""
import asyncio
import socket
from contextlib import asynccontextmanager

import httpx
import uvicorn
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import new_text_message
from a2a.server.request_handlers import LegacyRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (AgentCapabilities, AgentCard, AgentInterface, AgentSkill,
                       Role, SendMessageRequest, TaskState)
from starlette.applications import Starlette


def make_card(url, name, skill, description):
    """第 2 课。名片描述能力，具体怎样执行由另一个对象决定。"""
    return AgentCard(
        name=name, description=description, version="1.0.0",
        supported_interfaces=[AgentInterface(
            url=url, protocol_binding="JSONRPC", protocol_version="1.0")],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain", "application/json"],
        capabilities=AgentCapabilities(streaming=True),
        skills=[AgentSkill(id=skill, name=name, description=description, tags=[skill])],
    )


@asynccontextmanager
async def serve(executor, name, skill, description):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        card = make_card(url, name, skill, description)
        # SDK 1.1.0 自带的另一种队列实现，避免短时实验结束时残留分发任务。
        # 对外仍使用 1.0 的 JSON-RPC 路由和消息。
        handler = LegacyRequestHandler(agent_executor=executor, agent_card=card,
                                       task_store=InMemoryTaskStore())
        app = Starlette(routes=[*create_agent_card_routes(card),
                                *create_jsonrpc_routes(handler, "/")])
        server = uvicorn.Server(uvicorn.Config(app, lifespan="off", ws="none",
                                                access_log=False, log_level="error"))
        runner = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            async with asyncio.timeout(6):
                while not server.started:
                    if runner.done():
                        await runner
                        raise RuntimeError("本机实验服务未能启动")
                    await asyncio.sleep(0.01)
            yield url
        finally:
            server.should_exit = True
            await runner


async def discover(url):
    async with httpx.AsyncClient(trust_env=False) as http:
        return await A2ACardResolver(http, url).get_agent_card()


@asynccontextmanager
async def connect(url, streaming=False):
    card = await discover(url)
    async with httpx.AsyncClient(trust_env=False, timeout=45) as http:
        config = ClientConfig(streaming=streaming, httpx_client=http)
        client = await create_client(agent=card, client_config=config)
        try:
            yield client
        finally:
            await client.close()


def request(text, *, task_id=None, context_id=None):
    # 第 6、7 课。每次都创建新消息，可以指定要继续的任务和上下文。
    msg = new_text_message(text, role=Role.ROLE_USER, task_id=task_id, context_id=context_id)
    return SendMessageRequest(message=msg)


async def ask(url, text, **ids):
    """非流式。本函数只用于约定返回 Task 的练习服务。"""
    async with connect(url) as client:
        async for response in client.send_message(request(text, **ids)):
            if response.HasField("task"):
                return response.task
            raise ValueError("收到直接回复 Message，不能把它当 Task 使用")
    raise ValueError("未收到任务")


def state(task):
    return TaskState.Name(task.status.state).removeprefix("TASK_STATE_")
