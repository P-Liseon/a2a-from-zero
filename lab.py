"""运行单课，例如 python lab.py 7 6。课号对应下面的实验函数。"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

from a2a.helpers import get_message_text
from a2a.types import GetTaskRequest, TaskState
from google.protobuf.json_format import MessageToDict

import workshop
from agents import DirectReply, Dispatcher, Packing, data_of
from runtime import ask, connect, discover, request, serve, state
from warehouse import Rules, Stock, Warehouse

SAMPLE = Path(__file__).resolve().parent / "examples/helloworld"
sys.path.insert(0, str(SAMPLE))
from agent_executor import HelloWorldAgentExecutor


def echo():
    return serve(HelloWorldAgentExecutor(), workshop.DISPLAY_NAME, "echo", "复述一条文本消息")


def packing(practice=False):
    return serve(Packing(practice), "装箱员", "pack", "按每箱 12 瓶试算发货瓶数")


def show(task):
    print(f"  Task {task.id}  {state(task)}")
    if task.status.message.parts:
        print("  状态说明", get_message_text(task.status.message))
    for artifact in task.artifacts:
        for part in artifact.parts:
            if part.HasField("text"):
                print("  Artifact · 文字", part.text)
            if part.HasField("data"):
                print("  Artifact · 数据", json.dumps(MessageToDict(part.data), ensure_ascii=False))


async def follow(url, text, streaming=True):
    async with connect(url, streaming=streaming) as client:
        print(f"\n  客户端 → {text}    streaming={streaming}")
        async for event in client.send_message(request(text)):
            if event.HasField("task"):
                show(event.task)
            elif event.HasField("status_update"):
                value = event.status_update.status.state
                print("  进度", TaskState.Name(value).removeprefix("TASK_STATE_"))
            elif event.HasField("artifact_update"):
                print("  Artifact · 文字", event.artifact_update.artifact.parts[0].text)
            elif event.HasField("message"):
                print("  直接回复 Message", get_message_text(event.message))


async def first_steps(n, text):
    async with echo() as url:
        if n == 1:
            print("  客户端 → A2A →", (await discover(url)).name)
            await follow(url, text)
        elif n == 2:
            card = await discover(url)
            print("  GET", url + "/.well-known/agent-card.json")
            print(json.dumps(MessageToDict(card), ensure_ascii=False, indent=2))
            show(await ask(url, text))
        elif n == 3:
            print("一条用户消息的内容")
            print(json.dumps(MessageToDict(request(text).message), ensure_ascii=False, indent=2))
            async with serve(DirectReply(), "回执员", "receipt", "只回复一句话") as direct:
                await follow(direct, text, streaming=False)
            await follow(url, text, streaming=False)
        elif n == 4:
            await follow(url, text, streaming=False)
            await follow(url, text, streaming=True)


async def compare_ids(url, text):
    async with connect(url) as client:
        first = request(text)
        another = None
        async for event in client.send_message(first):
            a = event.task
            print("  消息 A", first.message.message_id, "上下文", a.context_id)
            show(a)
            another = request("6", context_id=a.context_id)
        async for event in client.send_message(another):
            b = event.task
            print("  消息 B", another.message.message_id, "上下文", b.context_id)
            show(b)
        print("  GetTask 查第一笔")
        original = await client.get_task(GetTaskRequest(id=a.id))
        show(original)
        assert a.id != b.id and a.context_id == b.context_id and original.id == a.id


async def resume(url, text):
    print("  第一轮 → 发牛奶")
    first = await ask(url, "发牛奶")
    show(first)
    print("  第二轮 →", text, "（带回 task_id 和 context_id）")
    second = await ask(url, text, task_id=first.id, context_id=first.context_id)
    show(second)
    print("  同一任务", first.id == second.id, "  同一上下文", first.context_id == second.context_id)
    assert first.id == second.id and first.context_id == second.context_id


async def practice(n, text):
    async with packing(practice=(n == 5)) as url:
        if n == 5:
            checks = []
            for number in dict.fromkeys([text, "8", "6"]):
                t = await ask(url, number)
                show(t)
                checks.append(state(t) == "COMPLETED" and
                              data_of(t)["bottles"] == int(number) * 12)
            passed = all(checks) and workshop.bottles(3, 10) == 30
            print("  自检通过，换了装箱规格也能算对。" if passed else
                  "  练习尚未完成。检查 workshop.py 的 bottles，记得用上 per_box。")
            return passed
        if n == 6:
            await compare_ids(url, text)
        elif n == 7:
            await resume(url, text)
        elif n == 8:
            for item in ["扣库存", "模拟故障", text]:
                print("  客户端 →", item)
                show(await ask(url, item))
        elif n == 9:
            async with echo() as other:
                agent = Dispatcher([other, url])
                async with serve(agent, "调度员", "route", "找到装箱员并委派任务") as entry:
                    print("  客户端 → 调度员 → 按技能选人")
                    show(await ask(entry, text))


async def project(n, text, missing):
    async with serve(Stock(), "库存员", "stock", "查询 MILK 库存") as stock:
        if n == 10:
            task = await ask(stock, text)
        else:
            async with serve(Rules(missing), "规则员", "rules", "核对整箱发货规则") as rules:
                if n == 11:
                    task = await ask(rules, text)
                else:
                    agent = Warehouse(stock, rules)
                    async with serve(agent, "调度员", "plan", "查询库存与规则，试算余量") as entry:
                        print(f"  发出 {text} 箱牛奶后还剩多少瓶？（只读试算）")
                        task = await ask(entry, text)
        show(task)
        return task


async def run(n, text=None, missing=False):
    if n < 5:
        return await first_steps(n, text or workshop.QUESTION)
    if n < 10:
        return await practice(n, text or "8")
    default = {10: "MILK", 11: "整箱发货", 12: "8"}
    return await project(n, text or default[n], missing)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", type=int, choices=range(1, 13))
    parser.add_argument("text", nargs="?", help="消息内容或箱数")
    parser.add_argument("--missing", action="store_true", help="第 11、12 课模拟缺少资料")
    args = parser.parse_args()
    result = asyncio.run(run(args.lesson, args.text, args.missing))
    if result is False:
        sys.exit(5)  # 第 5 课等待学习者完成换算
    if args.lesson >= 10 and state(result) != "COMPLETED":
        sys.exit(2)
