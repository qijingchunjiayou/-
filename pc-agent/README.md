# 小智AI PC MCP Agent

让 ESP32 小智通过 MCP 协议操控 Windows 电脑。

## 架构

```
云端 LLM ←→ WebSocket ←→ mcp_pipe.py ←→ stdio ←→ pc_mcp_server.py ←→ Windows 操作
```

## 文件说明

| 文件 | 作用 |
|------|------|
| `pc_mcp_server.py` | FastMCP Server，提供11个PC操控工具（文件/浏览器/命令/剪贴板等）|
| `mcp_pipe.py` | WebSocket ↔ MCP stdio 双向桥接（基于 moss-xiaozhi-mcp）|
| `.env` | MCP端点Token配置 |

## 快速开始

### 1. 配置 Token

编辑 `.env` 文件，填入你的小智AI MCP接入点 Token:
```
MCP_ENDPOINT=wss://api.xiaozhi.me/mcp/?token=你的token
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动

```bash
python mcp_pipe.py pc_mcp_server.py
```

或双击项目根目录的 `start_all.bat`

## PC 工具列表 (11个)

| 工具 | 功能 | 示例（对着小智说） |
|------|------|-------------------|
| `pc_file_create` | 创建文件 | "帮我在桌面创建一个 todolist.txt" |
| `pc_file_read` | 读取文件 | "帮我看看 config.json 里写了什么" |
| `pc_file_delete` | 删除文件 | "删除 D 盘的临时文件 temp.log" |
| `pc_file_list` | 列出目录 | "桌面上有哪些文件" |
| `pc_browser_open` | 打开网页 | "打开百度" |
| `pc_browser_search` | 百度搜索 | "帮我搜一下今天的天气" |
| `pc_cmd_run` | 执行CMD命令 | "帮我 ping 一下 baidu.com" |
| `pc_app_launch` | 启动程序 | "打开记事本" |
| `pc_system_info` | 系统信息 | "我的电脑配置怎么样" |
| `pc_clipboard_read` | 读剪贴板 | "我刚刚复制了什么" |
| `pc_clipboard_write` | 写剪贴板 | "把这段话复制到剪贴板" |

## 技术栈

- FastMCP (mcp>=1.8.1)
- websockets>=11.0.3
- python-dotenv
