"""第 10、11 课。调用配套 MCP 工具，标准输出只传 JSON。"""
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


async def read(tool):
    arguments = {"stock": {"sku": "MILK"}, "search_docs": {"query": "整箱发货"}}
    if tool not in arguments:
        raise ValueError("本课只提供两种查询")
    home = os.environ.get("A2A_MCP_HOME")
    server = Path(home) / "server.py" if home else Path(__file__).with_name("mcp_tools.py")
    args = ["-B", "-X", "utf8", str(server)]
    if home:
        args.append("--extended")
    params = StdioServerParameters(command=sys.executable, args=args)
    async with Client(params, read_timeout_seconds=12) as client:
        names = [t.name for t in (await client.list_tools()).tools]
        if tool not in names:
            raise RuntimeError("没有找到指定工具")
        result = await client.call_tool(tool, arguments[tool])
        if result.is_error or not result.structured_content:
            raise RuntimeError("MCP 查询没有返回有效结果")
        print(json.dumps(result.structured_content["result"], ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(read(sys.argv[1]))
