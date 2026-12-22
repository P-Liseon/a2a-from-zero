"""第 10～12 课。每个专员负责一个来源，调度员只看 A2A 返回的结果。"""
import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from agents import TaskAgent, count, data_of
from runtime import ask
from workshop import remaining

HERE = Path(__file__).resolve().parent


async def read_mcp(tool):
    # 默认运行仓库内的工具。设置 A2A_MCP_HOME 后联动已有的 MCP 课程。
    python = Path(sys.executable)
    if home := os.environ.get("A2A_MCP_HOME"):
        python = Path(home) / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
        if not python.is_file() or not (Path(home) / "server.py").is_file():
            raise RuntimeError("请检查 A2A_MCP_HOME 指向的课程目录和虚拟环境")
    command = [str(python), "-B", "-X", "utf8", str(HERE / "mcp_reader.py"), tool]
    try:
        p = await asyncio.to_thread(subprocess.run, command, capture_output=True,
                                    encoding="utf-8", timeout=30, check=True)
        return json.loads(p.stdout)
    except (OSError, subprocess.SubprocessError, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"MCP 的 {tool} 查询失败，请检查依赖和练习数据") from exc


class Stock(TaskAgent):
    async def handle(self, text, task, update):
        if text != "MILK":
            raise ValueError("本课只核对牛奶库存，请发 MILK")
        qty = await read_mcp("stock")
        if type(qty) is not int or qty < 0:
            raise RuntimeError("库存不是有效瓶数")
        print(f"  库存员 → MCP stock(MILK) → {qty} 瓶")
        await self.finish(update, f"牛奶库存 {qty} 瓶",
                          {"stock": qty, "source": "stock(MILK)"})


def extract_rule(hits):
    for hit in hits:
        if hit["source"] == "发货规则.txt":
            match = re.search(r"每箱\s*([1-9][0-9]*)\s*瓶", hit["quote"])
            if match:
                return int(match[1]), hit["source"], hit["quote"]
    raise RuntimeError("缺少可核对的每箱瓶数，停止试算")


class Rules(TaskAgent):
    def __init__(self, missing=False):
        self.missing = missing

    async def handle(self, text, task, update):
        if text != "整箱发货":
            raise ValueError("请查询整箱发货")
        hits = await read_mcp("search_docs")
        # 用空结果模拟没有查到依据。原始资料和数据库保持不变。
        if self.missing:
            print("  故障实验，模拟检索结果为空")
            hits = []
        size, source, quote = extract_rule(hits)
        print(f"  规则员 → MCP search_docs(整箱发货) → {source}，每箱 {size} 瓶")
        await self.finish(update, f"据{source}，每箱 {size} 瓶",
                          {"per_box": size, "source": source, "quote": quote})


class Warehouse(TaskAgent):
    def __init__(self, stock_url, rules_url):
        self.stock_url = stock_url
        self.rules_url = rules_url

    async def handle(self, text, task, update):
        boxes = count(text)
        # 两个子任务没有数据依赖，可以同时发出。
        stock_task, rule_task = await asyncio.gather(
            ask(self.stock_url, "MILK"), ask(self.rules_url, "整箱发货"))
        print("  库存子任务", stock_task.id)
        print("  规则子任务", rule_task.id)
        stock, rules = data_of(stock_task), data_of(rule_task)
        qty, size = int(stock["stock"]), int(rules["per_box"])
        left = remaining(qty, boxes, size)
        report = f"试算 {qty} − {boxes} × {size} = {left} 瓶。依据为 {stock['source']} 和 {rules['source']}。"
        await self.finish(update, report, {
            "remaining": left, "boxes": boxes, "stock": qty, "per_box": size,
            "sources": [stock["source"], rules["source"]],
            "child_tasks": [stock_task.id, rule_task.id],
        })
