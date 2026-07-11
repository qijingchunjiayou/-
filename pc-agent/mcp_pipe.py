#!/usr/bin/env python3
"""
MCP Pipe — WebSocket ↔ MCP stdio 双向桥接

将云端 MCP 端点通过 WebSocket 连接到本地 MCP Server 子进程。
架构: 云端 ←→ WebSocket ←→ mcp_pipe ←→ stdin/stdout ←→ MCP Server

基于: https://github.com/yokochen222/moss-xiaozhi-mcp

用法:
  set MCP_ENDPOINT=wss://api.xiaozhi.me/mcp/?token=xxx
  python mcp_pipe.py pc_mcp_server.py
"""

import asyncio
import websockets
import subprocess
import logging
import os
import signal
import sys
import random
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('MCP_PIPE')

INITIAL_BACKOFF = 1
MAX_BACKOFF = 60
reconnect_attempt = 0
backoff = INITIAL_BACKOFF


async def connect_with_retry(uri):
    global reconnect_attempt, backoff
    while True:
        try:
            if reconnect_attempt > 0:
                wait_time = backoff * (1 + random.random() * 0.1)
                logger.info(f"等待 {wait_time:.1f}s 后重连 (第 {reconnect_attempt} 次)...")
                await asyncio.sleep(wait_time)
            await connect_to_server(uri)
        except Exception as e:
            reconnect_attempt += 1
            logger.warning(f"连接断开 (第 {reconnect_attempt} 次): {e}")
            backoff = min(backoff * 2, MAX_BACKOFF)


async def connect_to_server(uri):
    global reconnect_attempt, backoff
    try:
        logger.info(f"正在连接 MCP 端点: {uri[:60]}...")
        async with websockets.connect(uri, ping_interval=30, ping_timeout=10) as websocket:
            logger.info("WebSocket 连接成功")
            reconnect_attempt = 0
            backoff = INITIAL_BACKOFF

            process = subprocess.Popen(
                ['python', mcp_script],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                encoding='utf-8',
                errors='replace',
                env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}
            )
            logger.info(f"启动 MCP Server: {mcp_script} (PID {process.pid})")

            await asyncio.gather(
                pipe_websocket_to_process(websocket, process),
                pipe_process_to_websocket(process, websocket),
                pipe_process_stderr(process)
            )
    except websockets.exceptions.ConnectionClosed as e:
        logger.error(f"WebSocket 连接关闭: {e}")
        raise
    except Exception as e:
        logger.error(f"连接错误: {e}")
        raise
    finally:
        if 'process' in locals():
            logger.info(f"终止 MCP Server 进程 (PID {process.pid})")
            try:
                process.terminate()
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


async def pipe_websocket_to_process(websocket, process):
    """云端 WebSocket → MCP Server stdin"""
    try:
        while True:
            message = await websocket.recv()
            logger.debug(f"<< {str(message)[:120]}")
            if isinstance(message, bytes):
                message = message.decode('utf-8')
            process.stdin.write(message + '\n')
            process.stdin.flush()
    except Exception as e:
        logger.error(f"WebSocket→进程管道错误: {e}")
        raise
    finally:
        if not process.stdin.closed:
            process.stdin.close()


async def pipe_process_to_websocket(process, websocket):
    """MCP Server stdout → 云端 WebSocket"""
    try:
        while True:
            data = await asyncio.get_event_loop().run_in_executor(
                None, process.stdout.readline
            )
            if not data:
                logger.info("MCP Server 进程输出结束")
                break
            logger.debug(f">> {data[:120]}")
            await websocket.send(data)
    except Exception as e:
        logger.error(f"进程→WebSocket管道错误: {e}")
        raise


async def pipe_process_stderr(process):
    """MCP Server stderr → 终端"""
    try:
        while True:
            data = await asyncio.get_event_loop().run_in_executor(
                None, process.stderr.readline
            )
            if not data:
                break
            sys.stderr.write(data)
            sys.stderr.flush()
    except Exception as e:
        logger.error(f"stderr管道错误: {e}")
        raise


def signal_handler(sig, frame):
    logger.info("收到中断信号，正在关闭...")
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)

    if len(sys.argv) < 2:
        logger.error("用法: python mcp_pipe.py <mcp_script>")
        sys.exit(1)

    mcp_script = sys.argv[1]

    endpoint_url = os.environ.get('MCP_ENDPOINT')
    if not endpoint_url:
        logger.error("请设置 MCP_ENDPOINT 环境变量，或在 .env 文件中配置")
        logger.error("例如: MCP_ENDPOINT=wss://api.xiaozhi.me/mcp/?token=你的token")
        sys.exit(1)

    try:
        asyncio.run(connect_with_retry(endpoint_url))
    except KeyboardInterrupt:
        logger.info("用户中断")
    except Exception as e:
        logger.error(f"程序错误: {e}")
