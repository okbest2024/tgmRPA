#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RPA 执行引擎主程序
影刀RPA 同类产品的核心执行引擎
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Dict, Any, Optional

# 添加python_engine目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from core.engine import RPAEngine
from core.recorder import ActionRecorder
from server.websocket_server import WebSocketServer
from server.http_server import HTTPServer

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('rpa_engine.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


class RPAApplication:
    """RPA应用程序主类"""
    
    def __init__(self):
        self.engine = RPAEngine()
        self.recorder = ActionRecorder()
        self.ws_server = WebSocketServer(self.engine, self.recorder)
        self.http_server = HTTPServer(self.engine)
        self.running = False
    
    async def start(self):
        """启动RPA应用"""
        logger.info("=" * 50)
        logger.info("RPA 执行引擎启动中...")
        logger.info("=" * 50)
        
        # 启动WebSocket服务器 (用于实时通信)
        ws_task = asyncio.create_task(self.ws_server.start())
        
        # 启动HTTP服务器 (用于REST API)
        http_task = asyncio.create_task(self.http_server.start())
        
        self.running = True
        
        try:
            await asyncio.gather(ws_task, http_task)
        except KeyboardInterrupt:
            logger.info("收到停止信号，正在关闭...")
        finally:
            await self.stop()
    
    async def stop(self):
        """停止RPA应用"""
        self.running = False
        await self.ws_server.stop()
        await self.http_server.stop()
        logger.info("RPA 执行引擎已停止")


def main():
    """主入口函数"""
    app = RPAApplication()
    
    try:
        asyncio.run(app.start())
    except Exception as e:
        logger.error(f"应用程序异常: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
