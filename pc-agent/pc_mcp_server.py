#!/usr/bin/env python3
"""
小智AI PC MCP Server — 让 ESP32 小智通过 MCP 协议操控电脑

基于 FastMCP，提供 14 个 PC 操控工具。
通过 stdin/stdout 与 mcp_pipe.py 通信，mcp_pipe.py 负责 WebSocket 桥接。

架构:
  云端 LLM → WebSocket → mcp_pipe.py → stdin/stdout → pc_mcp_server.py → Windows 操作

用法:
  python pc_mcp_server.py     # stdio 模式 (配合 mcp_pipe.py)
"""

import os
import json
import asyncio
import time
import webbrowser
import subprocess
import urllib.parse
import urllib.request
import urllib.error
import concurrent.futures
from pathlib import Path
from datetime import datetime

from mcp.server.fastmcp import FastMCP

# ============================================================
# CDP (Chrome DevTools Protocol) 辅助函数
# ============================================================
CDP_PORT = 9222
CDP_MAX_CONTENT = 8000  # 网页内容最大字符数

# 常见 Chrome/Edge 安装路径
_CHROME_PATHS = [
    # Chrome (优先找用户安装的版本)
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    # Edge
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    os.path.expandvars(r"%PROGRAMFILES(x86)%\Microsoft\Edge\Application\msedge.exe"),
]

# 不算"真实页面"的内部 URL 前缀
_SKIP_URL_PREFIXES = (
    "about:", "chrome://", "edge://", "chrome-extension://",
    "devtools://", "javascript:", "data:",
    "http://localhost:9222", "https://localhost:9222",
    "http://127.0.0.1:9222", "https://127.0.0.1:9222",
)


def _cdp_http_get(path: str, timeout: float = 3.0) -> list:
    """调用 CDP HTTP API，返回 JSON 解析结果"""
    try:
        url = f"http://localhost:{CDP_PORT}{path}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []


def _check_browser_already_running() -> list:
    """检查 Chrome/Edge 是否已经在运行（通过 tasklist 命令）。
    返回正在运行的浏览器名称列表，如 ['chrome.exe', 'msedge.exe']
    """
    running = []
    try:
        for exe in ("chrome.exe", "msedge.exe"):
            proc = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {exe}", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=5, encoding="gbk", errors="replace",
            )
            if exe[:6] in proc.stdout.lower():  # "chrome" or "msedge"
                running.append(exe)
    except Exception:
        pass
    return running


def _find_browser_path(prefer: str = "") -> str:
    """找到已安装的浏览器路径。prefer="edge" 优先 Edge，"chrome" 优先 Chrome。"""
    candidates = list(_CHROME_PATHS)
    if prefer == "edge":
        edge_paths = [p for p in candidates if "edge" in p.lower() or "Edge" in p]
        other = [p for p in candidates if p not in edge_paths]
        candidates = edge_paths + other
    elif prefer == "chrome":
        chrome_paths = [p for p in candidates if "chrome" in p.lower() or "Chrome" in p]
        other = [p for p in candidates if p not in chrome_paths]
        candidates = chrome_paths + other

    for p in candidates:
        if os.path.exists(p):
            return p
    return ""


def _get_browser_name(path: str) -> str:
    """从路径提取浏览器显示名称"""
    if path and "edge" in path.lower():
        return "Edge"
    return "Chrome"


def _cdp_ensure_browser() -> tuple:
    """确保有 Chrome/Edge 开启远程调试端口。
    智能策略：
    1. 端口已就绪 → 直接使用
    2. 浏览器已在运行但无调试端口 → 提示用户 taskkill + 重启
    3. 浏览器未运行 → taskkill 清理残留后自动启动（优先 Edge）

    返回 (success: bool, message: str)
    """
    # 1. 端口已就绪
    tabs = _cdp_http_get("/json", timeout=2.0)
    if tabs:
        return True, ""

    # 2. 浏览器已在运行但无调试端口 → 自动杀掉重启
    running = _check_browser_already_running()
    if running:
        # 确定要操作哪个浏览器
        if any("msedge" in r.lower() for r in running) and not any("chrome" in r.lower() for r in running):
            prefer = "edge"
            exe_name = "msedge.exe"
        else:
            prefer = "chrome"
            exe_name = "chrome.exe"

        found_path = _find_browser_path(prefer)
        if not found_path:
            return False, f"未找到浏览器路径，请手动安装 Chrome 或 Edge"

        browser_name = _get_browser_name(found_path)

        # 自动杀进程 + 重启
        subprocess.run(
            ["taskkill", "/F", "/IM", exe_name],
            capture_output=True, timeout=5,
        )
        time.sleep(1)

        subprocess.Popen(
            [found_path, f"--remote-debugging-port={CDP_PORT}"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # 等待调试端口就绪
        for _ in range(20):
            time.sleep(0.5)
            if _cdp_http_get("/json", timeout=1.0):
                return True, f"已自动重启 {browser_name} 并开启远程调试（标签页已恢复）"

        return False, (
            f"{browser_name} 重启后调试端口未响应。请手动执行:\n"
            f'  taskkill /F /IM {exe_name}\n'
            f'  "{found_path}" --remote-debugging-port=9222'
        )

    # 3. 浏览器未运行 → 先清理残留，再自动启动
    browser_path = _find_browser_path("edge") or _find_browser_path("chrome")
    if not browser_path:
        return False, (
            "未找到 Chrome 或 Edge 浏览器。\n"
            "Windows 自带 Edge，无需额外安装。\n"
            "或安装 Chrome: https://www.google.com/chrome/\n\n"
            "安装后在命令行执行一次:\n"
            '  msedge.exe --remote-debugging-port=9222'
        )

    browser_name = _get_browser_name(browser_path)
    exe_name = os.path.basename(browser_path)

    # 清理可能残留的后台进程（Edge 启动增强 / Chrome 后台驻留）
    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", exe_name],
            capture_output=True, timeout=5,
        )
        time.sleep(1)  # 等进程彻底退出
    except Exception:
        pass

    try:
        subprocess.Popen(
            [browser_path, f"--remote-debugging-port={CDP_PORT}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        # 等待调试端口就绪（最多等 10 秒）
        for _ in range(20):
            time.sleep(0.5)
            if _cdp_http_get("/json", timeout=1.0):
                return True, f"已自动启动 {browser_name} 并开启远程调试（标签页已恢复）"

        return False, (
            f"{browser_name} 已启动但调试端口未响应。\n"
            f"请手动执行:\n"
            f'  taskkill /F /IM {exe_name}\n'
            f'  "{browser_path}" --remote-debugging-port=9222'
        )
    except Exception as e:
        return False, f"启动 {browser_name} 失败: {e}"


def _cdp_pick_best_page(tabs: list) -> dict:
    """从标签页列表中选出最有可能是用户想读的页面。
    优先选有真实 URL 的页面（跳过 about:blank、chrome:// 等内部页面）。
    返回选中的 page dict 或 None。
    """
    pages = [t for t in tabs if t.get("type") == "page"]
    if not pages:
        return None

    # 优先选有真实 URL 且不是内部页面的
    for page in pages:
        url = page.get("url", "")
        if url and not url.startswith(_SKIP_URL_PREFIXES):
            return page

    # 退而求其次：选第一个非 about:blank 的
    for page in pages:
        url = page.get("url", "")
        if url and url != "about:blank":
            return page

    # 实在没有就第一个
    return pages[0]


def _run_async_in_thread(coro, timeout: float = 15.0):
    """在独立线程中运行异步协程，避免与 FastMCP 的 asyncio 事件循环冲突。"""
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(asyncio.run, coro)
        return future.result(timeout=timeout)


def _cdp_exec_js(expression: str, timeout: float = 15.0) -> dict:
    """通过 CDP WebSocket 在活跃标签页执行 JavaScript。
    使用独立线程运行 asyncio，避免与 FastMCP 的事件循环冲突。
    """
    tabs = _cdp_http_get("/json")
    page = _cdp_pick_best_page(tabs)

    if not page:
        return {"ok": False, "error": "没有找到打开的网页标签页。请先在浏览器中打开一个网页。"}

    ws_url = page.get("webSocketDebuggerUrl", "")
    if not ws_url:
        return {"ok": False, "error": "无法获取标签页调试URL"}

    async def _connect_and_eval():
        import websockets
        async with websockets.connect(ws_url, max_size=10 * 1024 * 1024) as ws:
            cmd = {
                "id": 1,
                "method": "Runtime.evaluate",
                "params": {
                    "expression": expression,
                    "returnByValue": True,
                    "timeout": int(timeout * 1000),
                },
            }
            await ws.send(json.dumps(cmd))
            raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
            return json.loads(raw)

    try:
        result = _run_async_in_thread(_connect_and_eval(), timeout=timeout)
    except (concurrent.futures.TimeoutError, asyncio.TimeoutError):
        return {"ok": False, "error": "读取超时，页面可能太大或正在加载中，请等页面加载完再试"}
    except Exception as e:
        return {"ok": False, "error": f"连接浏览器失败: {e}"}

    # 检查 CDP 层异常
    if "error" in result:
        err_msg = result["error"].get("message", str(result["error"]))
        return {"ok": False, "error": f"浏览器返回错误: {err_msg}"}

    # 检查 JS 执行结果是否为异常对象
    js_result = result.get("result", {}).get("result", {})
    if js_result.get("type") == "object" and js_result.get("subtype") == "error":
        return {"ok": False, "error": f"JS执行异常: {js_result.get('description', js_result.get('value', ''))}"}

    value = js_result.get("value", "")
    return {
        "ok": True,
        "title": page.get("title", ""),
        "url": page.get("url", ""),
        "content": value if value else "",
    }

# ============================================================
# 创建 MCP Server
# ============================================================
mcp = FastMCP("xiaozhi-pc-agent")

DESKTOP_PATH = str(Path.home() / "Desktop")


# ============================================================
# PC 工具实现
# ============================================================

@mcp.tool()
def pc_file_create(filepath: str, content: str = "") -> str:
    """在Windows电脑上创建文件并写入内容。
    参数:
      filepath: 文件完整路径，例如 C:\\Users\\用户名\\Desktop\\test.txt
      content: 文件内容
    """
    try:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"[OK] 文件已创建: {filepath}"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_file_read(filepath: str) -> str:
    """读取Windows电脑上的文件内容。
    参数:
      filepath: 文件完整路径
    """
    try:
        content = Path(filepath).read_text(encoding="utf-8")
        return content[:3000] + "\n...(已截断)" if len(content) > 3000 else content
    except FileNotFoundError:
        return f"[FAIL] 文件不存在: {filepath}"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_file_delete(filepath: str) -> str:
    """删除Windows电脑上的文件（谨慎使用）。
    参数:
      filepath: 要删除的文件完整路径
    """
    try:
        path = Path(filepath)
        if not path.exists():
            return f"[FAIL] 文件不存在: {filepath}"
        path.unlink()
        return f"[OK] 已删除: {filepath}"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_file_list(directory: str) -> str:
    """列出Windows电脑上指定目录的文件和文件夹。
    参数:
      directory: 目录路径，例如 C:\\Users\\用户名\\Desktop
    """
    try:
        path = Path(directory)
        if not path.exists():
            return f"[FAIL] 目录不存在: {directory}"
        items = []
        for item in sorted(path.iterdir()):
            icon = "[DIR]" if item.is_dir() else "[FILE]"
            items.append(f"  {icon} {item.name}")
        return f"目录: {directory}\n" + "\n".join(items) if items else f"目录: {directory}\n  (空)"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_browser_open(url: str) -> str:
    """在Windows默认浏览器中打开网页。
    参数:
      url: 网址，例如 https://www.baidu.com
    """
    try:
        webbrowser.open(url)
        return f"[OK] 浏览器已打开: {url}"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_browser_search(query: str) -> str:
    """在Windows浏览器中使用百度搜索。
    参数:
      query: 搜索关键词
    """
    try:
        url = f"https://www.baidu.com/s?wd={urllib.parse.quote(query)}"
        webbrowser.open(url)
        return f"[OK] 已搜索: {query}"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_cmd_run(command: str) -> str:
    """在Windows上执行CMD命令并返回结果。
    参数:
      command: CMD命令，例如 dir、ipconfig、echo hello
    """
    try:
        proc = subprocess.run(
            command, shell=True, capture_output=True, text=True,
            timeout=30, encoding="gbk", errors="replace"
        )
        output = proc.stdout.strip() or proc.stderr.strip()
        if not output:
            output = "[OK] 命令执行成功 (无输出)"
        return output[:2000] + "\n...(已截断)" if len(output) > 2000 else output
    except subprocess.TimeoutExpired:
        return "[FAIL] 命令超时 (30秒)"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_app_launch(app_name: str) -> str:
    """启动Windows应用程序。
    常用: notepad(记事本), calc(计算器), explorer(文件管理器),
          mspaint(画图), taskmgr(任务管理器), write(写字板)
    参数:
      app_name: 应用程序名称
    """
    try:
        os.system(f"start {app_name}")
        return f"[OK] 已启动: {app_name}"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_system_info() -> str:
    """获取当前Windows电脑的系统信息（用户名、桌面路径、时间等）。"""
    info = {
        "用户名": os.getlogin(),
        "桌面路径": str(Path.home() / "Desktop"),
        "文档路径": str(Path.home() / "Documents"),
        "当前目录": os.getcwd(),
        "当前时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    return "电脑信息:\n" + "\n".join(f"  {k}: {v}" for k, v in info.items())


@mcp.tool()
def pc_clipboard_read() -> str:
    """读取Windows剪贴板中的文本内容。"""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        text = root.clipboard_get()
        root.destroy()
        return text if text else "(剪贴板为空)"
    except Exception as e:
        return f"[FAIL] {e}"


@mcp.tool()
def pc_clipboard_write(text: str) -> str:
    """将文本写入Windows剪贴板。
    参数:
      text: 要写入剪贴板的文本内容
    """
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()
        preview = text[:100] + ("..." if len(text) > 100 else "")
        return f"[OK] 已写入剪贴板: {preview}"
    except Exception as e:
        return f"[FAIL] {e}"


# ============================================================
# 浏览器网页读取工具 (CDP)
# ============================================================

@mcp.tool()
def pc_browser_read_page(selector: str = "", max_chars: int = 0) -> str:
    """读取浏览器当前活跃网页的文本内容。

    工作原理：通过 Chrome DevTools Protocol 连接到浏览器的 9222 调试端口，
    执行 JavaScript 提取页面文本。会自动跳过 about:blank、chrome:// 等内部页面。

    ⚙️ 首次使用：如果 Chrome 未运行，会自动启动并开启调试端口。
       如果 Chrome 已在运行，需要重启一次（关闭→重新打开）才能启用调试。
       重启后原来打开的标签页会自动恢复。

    参数:
      selector: 可选CSS选择器，只提取匹配元素的内容。例如:
                "div.article" → 提取文章正文
                "h1" → 提取所有标题
                "#main" → 提取id为main的区域
                不填则提取整个页面文本
      max_chars: 返回的最大字符数，默认8000。设为0表示不限制
    """
    limit = max_chars if max_chars > 0 else CDP_MAX_CONTENT

    # 确保 CDP 可用
    ok, msg = _cdp_ensure_browser()
    if not ok:
        return f"[CDP] {msg}"

    # 构造 JS 表达式
    if selector:
        js = (
            f"(function(){{"
            f"var el=document.querySelector('{selector}');"
            f"if(!el) return '[!] 未找到匹配元素: {selector}';"
            f"return el.innerText || el.textContent || '';"
            f"}})()"
        )
    else:
        js = (
            "(function(){"
            "return document.body ? document.body.innerText : document.documentElement.innerText;"
            "})()"
        )

    result = _cdp_exec_js(js)
    if not result.get("ok"):
        return f"[CDP] {result.get('error', '未知错误')}"

    content = result["content"]
    if content and len(content) > limit:
        content = content[:limit] + f"\n\n... (已截断，共 {len(content)} 字符，显示前 {limit} 字符)"

    info = f"[页面] {result['title']}\n[网址] {result['url']}\n"
    if content.strip():
        return info + "\n" + content.strip()
    else:
        return info + "\n(页面无文本内容，可能是动态加载的SPA页面)"


@mcp.tool()
def pc_browser_get_tabs() -> str:
    """列出当前浏览器中打开的所有标签页（标题和URL）。
    会标注哪个标签页将被 pc_browser_read_page 读取。
    """
    ok, msg = _cdp_ensure_browser()
    if not ok:
        return f"[CDP] {msg}"

    tabs = _cdp_http_get("/json")
    if not tabs:
        return "[CDP] 没有打开的标签页"

    # 确定哪个页面会被读取
    best = _cdp_pick_best_page(tabs)
    best_id = id(best) if best else None

    pages = [t for t in tabs if t.get("type") == "page"]
    if not pages:
        return "[CDP] 没有打开的网页标签页"

    lines = []
    for i, t in enumerate(pages):
        title = t.get("title", "无标题").strip() or "(无标题)"
        url = t.get("url", "").strip()
        if len(title) > 60:
            title = title[:57] + "..."
        if len(url) > 80:
            url = url[:77] + "..."

        mark = ""
        if best is not None and t.get("id") == best.get("id"):
            mark = " [当前读取]"

        # 标记内部页面
        if url.startswith(_SKIP_URL_PREFIXES):
            mark = " (内部页面，自动跳过)"

        lines.append(f"  [{i + 1}] {title}{mark}\n      {url}")

    return f"浏览器标签页 ({len(pages)} 个):\n" + "\n".join(lines)


@mcp.tool()
def pc_browser_exec_js(expression: str) -> str:
    """在当前浏览器页面中执行JavaScript代码并返回结果。
    可以用来操控网页、提取特定内容、点击按钮等。

    参数:
      expression: JavaScript表达式，例如:
                  "document.title" → 获取标题
                  "document.querySelector('.btn').click()" → 点击按钮
                  "window.scrollTo(0, 500)" → 滚动页面
    """
    ok, msg = _cdp_ensure_browser()
    if not ok:
        return f"[CDP] {msg}"

    result = _cdp_exec_js(expression)
    if not result.get("ok"):
        return f"[CDP] {result.get('error', '未知错误')}"

    content = result["content"]
    display = str(content) if content is not None else "(undefined)"
    if len(display) > 3000:
        display = display[:3000] + f"\n...(已截断)"
    return display


# ============================================================
# 启动入口
# ============================================================
if __name__ == "__main__":
    print(f"小智AI PC MCP Server 启动 (stdio模式)", flush=True)
    print(f"桌面路径: {DESKTOP_PATH}", flush=True)
    print(f"工具数: 14", flush=True)

    # 预启动 CDP：提前设置好浏览器调试端口，避免首次调用时超时
    print("检查浏览器 CDP 端口...", flush=True)
    ok, msg = _cdp_ensure_browser()
    if ok:
        print(f"  CDP 就绪: {msg}" if msg else "  CDP 端口已就绪", flush=True)
    else:
        print(f"  CDP 未就绪（网页读取功能暂不可用，但不影响其他功能）", flush=True)
        print(f"  {msg}", flush=True)

    mcp.run(transport="stdio")
