# 从零学 A2A · 12 节中文实验课

**从发出一条消息，到组织三个智能体核对库存。** 全程约 3 小时 30 分钟，建议分 6 次学，每次两课。会读 Python 函数、列表和字典即可。遇到 `await`，先理解为等这次异步操作返回，`async for` 表示逐个接收结果。

**开始上课**　环境就绪后，双击 [上课.cmd](上课.cmd)，按回车学习第一课。读完预测题，再按回车运行实验。输入 A、B 或 C 看解析。答对后会在本机的 `progress.txt` 记录课号，下次回车打开第一节未通过的课。输入 `q` 退出。也可以直接阅读 [第 1 课](lessons/01.md)。

每课先做一次预测，再看真实请求的输出，最后自己改一个条件。建议在笔记里留下三行话，写清「我预测了什么」「我看到了哪一行证据」「改哪个条件会改变结果」。

## 首次安装

下载或克隆本仓库后，进入包含 `classroom.py` 的项目根目录。推荐 Python 3.11。首次安装依赖需要联网，之后 12 课均可离线运行。仓库内已包含练习数据和 MCP 工具。

**Windows · PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\上课.cmd
```

**macOS 或 Linux**

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B classroom.py
```

各课的命令以 Windows 为例。其他系统把 `.\.venv\Scripts\python.exe` 换成 `.venv/bin/python` 即可。

## 课程地图

| 学习安排 | 第一课 | 第二课 | 学完能做什么 |
| --- | --- | --- | --- |
| 第 1 次 · 22 分钟 | [01 谁在回答 7 + 5？](lessons/01.md) | [02 先读名片，再决定找谁](lessons/02.md) | 找到服务地址、技能和交付结果 |
| 第 2 次 · 30 分钟 | [03 一句回复，还是一个任务？](lessons/03.md) | [04 看见进度，还是只等结果？](lessons/04.md) | 分辨两类回复，按顺序读出流式事件 |
| 第 3 次 · 35 分钟 | [05 动手修好装箱员](lessons/05.md) | [06 把三种编号对上号](lessons/06.md) | 改业务代码，查询指定任务 |
| 第 4 次 · 35 分钟 | [07 信息不够时，先问再继续](lessons/07.md) | [08 读懂拒绝和故障](lessons/08.md) | 继续未完成任务，处理不同状态 |
| 第 5 次 · 40 分钟 | [09 调度员怎样找到装箱员？](lessons/09.md) | [10 让库存员调用 MCP 工具](lessons/10.md) | 按技能找服务，说出两个协议的分工 |
| 第 6 次 · 50 分钟 | [11 让规则员交付可以核对的依据](lessons/11.md) | [12 毕业项目 · 三个智能体试算库存](lessons/12.md) | 汇总有来源的结果，处理缺证据和库存不足 |

## 毕业项目

沿用 MCP 课程中的虚构仓库场景。面对「发出 8 箱牛奶，还剩几瓶」，你能用两笔子任务解释每个数字从哪里来。

```text
你的客户端
    │  A2A 发送箱数
    ▼
调度员 ── A2A ──► 库存员 ── MCP stock ────────► 练习数据库
    │                  ↳ 195 瓶
    └──── A2A ──► 规则员 ── MCP search_docs ──► 发货规则.txt
                       ↳ 12 瓶 / 箱

调度员核对两份结果，交付剩余瓶数、来源和子任务编号。
```

**交付要求**　保留 8 箱、6 箱、17 箱、规则缺失四次试算记录。解释为什么两次能计算、一次应拒绝、一次无法得出结论。最后独立给 [workshop.py](workshop.py) 加上第 12 课的最低库存约束，并检查边界。

## 代码怎么读

- [workshop.py](workshop.py) 是练习本。第 5 课故意只返回箱数，第一次会提示「练习尚未完成」。改好后可直接回车重试。后面的课程能独立运行。
- [lab.py](lab.py) 是客户端实验。看 `follow` 如何接收事件、`compare_ids` 如何查询、`resume` 如何补充信息。
- [agents.py](agents.py) 是回执员、装箱员和调度员。[runtime.py](runtime.py) 负责创建名片、启停服务和连接客户端。
- [warehouse.py](warehouse.py) 定义三个毕业项目角色。[mcp_reader.py](mcp_reader.py) 调用 [配套工具](mcp_tools.py)，查询库存与 [发货规则](data/发货规则.txt)。
- 选读 [官方示例及许可](examples/helloworld/README.md)、[A2A 核心概念](https://a2a-protocol.org/latest/topics/key-concepts/)、[任务生命周期](https://a2a-protocol.org/latest/topics/life-of-a-task/) 和 [协议规范](https://a2a-protocol.org/latest/specification/)。

## 运行与排查

所有命令都在项目根目录执行。菜单会自动完成主实验，以下命令用于独立验证。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 lab.py 1 "你能做什么？"
.\.venv\Scripts\python.exe -B -X utf8 lab.py 7 6
.\.venv\Scripts\python.exe -B -X utf8 lab.py 12 8
```

课程使用 Python 3.11 和 `a2a-sdk==1.1.0`。前四课复用官方回声执行器，使用课堂名片。为避免短时实验退出时遗留异步队列，课程选择 SDK 提供的 `LegacyRequestHandler`，通信仍为 A2A 1.0 JSON-RPC。

各 A2A 服务在同一个 Python 进程中独立监听本机临时端口，通过 HTTP 往来，实验结束后关停，任务只保存在内存。分工由 Python 规则决定，无需 Qwen 或 API Key。第 10～12 课的 MCP 工具通过 stdio 自动启停，只读虚构数据。

**选做联动**　如果你还装有原 MCP 课程，可在启动前将环境变量 `A2A_MCP_HOME` 设为该课程的绝对路径。这个模式会执行指定目录中自己的 Python 环境和 `server.py --extended`，请使用你信任的课程代码。取消设置即可切回内置工具。

| 遇到什么 | 先检查哪里 |
| --- | --- |
| 找不到 Python | 先用 Python 3.11 创建项目内的 `.venv`，再安装 [依赖](requirements.txt)。已配置的电脑可直接打开菜单。 |
| 修改练习后无法启动 | 根据报错行号检查 [练习本](workshop.py) 的引号和缩进。第 5 课函数内保留四个空格。 |
| MCP 查询失败 | 检查 `mcp_tools.py` 和 `data/发货规则.txt` 是否存在。联动模式还需检查 `A2A_MCP_HOME` 和对应的虚拟环境。 |
| 终端出现 REJECTED 或 FAILED | 先看状态说明。第 8、11、12 课会主动触发失败作为对照，未成功的查询或试算命令会返回非零退出码。 |
