"""配套只读练习服务。提供毕业项目依赖的两种 MCP 工具。"""
import sqlite3
from contextlib import closing
from pathlib import Path

from mcp.server.mcpserver import MCPServer

mcp = MCPServer("WarehouseLab")


@mcp.tool()
def stock(sku: str) -> int:
    """在虚构数据库中查询牛奶 MILK 或茶 TEA 的数量。"""
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE inventory(product TEXT PRIMARY KEY, bottles INTEGER)")
        db.executemany("INSERT INTO inventory VALUES (?, ?)", [("MILK", 195), ("TEA", 48)])
        row = db.execute("SELECT bottles FROM inventory WHERE product = ?", (sku,)).fetchone()
        if row is None:
            raise ValueError("找不到该商品")
        return row[0]


@mcp.tool()
def search_docs(query: str) -> list[dict]:
    """按关键词查找课程配套的发货规则，返回来源和原文。"""
    file = Path(__file__).parent / "data" / "发货规则.txt"
    quote = file.read_text(encoding="utf8").strip()
    if query and query in quote:
        return [{"source": file.name, "quote": quote}]
    return []


if __name__ == "__main__":
    mcp.run(transport="stdio")
