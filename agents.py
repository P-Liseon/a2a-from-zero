"""第 3～9 课。把直接回复、有状态任务、等待补充和失败处理放在一起对照。"""
import re

from a2a.helpers import (get_message_text, new_data_part, new_task_from_user_message,
                         new_text_message, new_text_part)
from a2a.server.agent_execution import AgentExecutor
from a2a.server.tasks import TaskUpdater
from google.protobuf.json_format import MessageToDict

import workshop
from runtime import ask, discover, state


class DirectReply(AgentExecutor):
    async def execute(self, context, event_queue):
        text = get_message_text(context.message)
        await event_queue.enqueue_event(
            new_text_message(workshop.reply(text), context_id=context.context_id))

    async def cancel(self, context, event_queue):
        raise NotImplementedError("练习服务没有取消操作")


class TaskAgent(AgentExecutor):
    """任务的共同步骤。子类在 handle 里定义业务行为。"""
    async def execute(self, context, event_queue):
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)
        update = TaskUpdater(event_queue, task.id, task.context_id)
        text = get_message_text(context.message).strip()
        await update.start_work(new_text_message("正在处理"))
        try:
            await self.handle(text, task, update)
        except ValueError as error:
            await update.reject(new_text_message(str(error)))
        except (RuntimeError, TimeoutError) as error:
            await update.failed(new_text_message(str(error) or "上游超时，本次停止"))

    async def cancel(self, context, event_queue):
        raise NotImplementedError("练习服务没有取消操作")

    async def finish(self, update, text, data):
        # 一个 Artifact 有两个 Part，分别供人阅读和程序处理。
        await update.add_artifact(parts=[
            new_text_part(text, media_type="text/plain"),
            new_data_part(data, media_type="application/json"),
        ])
        await update.complete()


def count(text):
    if not re.fullmatch(r"[1-9][0-9]{0,3}", text):
        raise ValueError("请输入 1 到 9999 之间的整数箱数")
    return int(text)


class Packing(TaskAgent):
    def __init__(self, practice=False):
        self.practice = practice

    async def handle(self, text, task, update):
        if text == "发牛奶":
            await update.requires_input(new_text_message("需要几箱牛奶？请只发数字。"))
            return
        if text == "扣库存":
            raise ValueError("这是试算服务，不能扣库存")
        if text == "模拟故障":
            raise RuntimeError("练习故障，装箱规格暂时无法读取")
        boxes = count(text)
        # 第 5 课使用自己的练习函数。后续实验独立使用参考逻辑。
        qty = workshop.bottles(boxes, 12) if self.practice else boxes * 12
        await self.finish(update, f"{boxes} 箱牛奶共 {qty} 瓶",
                          {"boxes": boxes, "bottles": qty})


def data_of(task):
    if state(task) != "COMPLETED":
        raise RuntimeError(f"子任务 {state(task)}，{get_message_text(task.status.message)}")
    for artifact in task.artifacts:
        for part in artifact.parts:
            if part.HasField("data"):
                return MessageToDict(part.data)
    raise RuntimeError("缺少结构化结果，停止计算")


class Dispatcher(TaskAgent):
    def __init__(self, candidates):
        self.candidates = candidates

    async def handle(self, text, task, update):
        count(text)
        for url in self.candidates:
            card = await discover(url)
            print("  调度员查看名片", card.name, [s.id for s in card.skills])
            if any(s.id == "pack" for s in card.skills):
                child = await ask(url, text)
                qty = int(data_of(child)["bottles"])
                print("  装箱子任务", child.id)
                await self.finish(update, f"装箱员答复，共 {qty} 瓶",
                                  {"child_task": child.id, "bottles": qty})
                return
        raise RuntimeError("没有找到具备 pack 技能的智能体")
