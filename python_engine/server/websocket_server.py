# -*- coding: utf-8 -*-
"""
WebSocket服务器
实现前后端实时通信
"""

import asyncio
import json
import logging
import time
from typing import Dict, Set, Callable, Any
import websockets
from websockets.server import WebSocketServerProtocol

logger = logging.getLogger(__name__)


class WebSocketServer:
    """WebSocket服务器"""
    
    def __init__(self, engine, recorder, host: str = 'localhost', port: int = 8765):
        self.engine = engine
        self.recorder = recorder
        self.host = host
        self.port = port
        
        self.clients: Set[WebSocketServerProtocol] = set()
        self.server = None
        
        # 注册引擎回调
        self._register_callbacks()
        
        # 消息处理器
        self.message_handlers: Dict[str, Callable] = {
            'execute_flow': self._handle_execute_flow,
            'stop_flow': self._handle_stop_flow,
            'pause_flow': self._handle_pause_flow,
            'resume_flow': self._handle_resume_flow,
            'start_recording': self._handle_start_recording,
            'stop_recording': self._handle_stop_recording,
            'get_element': self._handle_get_element,
            'click_at': self._handle_click_at,
            'get_window_list': self._handle_get_window_list,
            'ping': self._handle_ping,
        }
    
    def _register_callbacks(self):
        """注册引擎回调函数"""
        self.engine.on_node_start = self._on_node_start
        self.engine.on_node_complete = self._on_node_complete
        self.engine.on_flow_complete = self._on_flow_complete
        self.engine.on_error = self._on_error
        self.engine.on_log = self._on_log
    
    async def start(self):
        """启动WebSocket服务器"""
        logger.info(f"启动WebSocket服务器: ws://{self.host}:{self.port}")
        
        # 使用127.0.0.1明确监听IPv4，避免IPv6问题
        self.server = await websockets.serve(
            self._handle_client,
            "127.0.0.1",
            self.port,
            ping_interval=20,
            ping_timeout=10
        )
        
        logger.info(f"WebSocket服务器已启动在 ws://127.0.0.1:{self.port}")
        await self.server.wait_closed()
    
    async def stop(self):
        """停止WebSocket服务器"""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            logger.info("WebSocket服务器已停止")
    
    async def _handle_client(self, websocket: WebSocketServerProtocol):
        """处理客户端连接"""
        self.clients.add(websocket)
        client_info = f"{websocket.remote_address}"
        logger.info(f"客户端连接: {client_info}")
        
        try:
            await self._send_message(websocket, 'connected', {
                'message': '已连接到RPA执行引擎'
            })
            
            async for message in websocket:
                try:
                    data = json.loads(message)
                    await self._process_message(websocket, data)
                except json.JSONDecodeError:
                    await self._send_error(websocket, 'Invalid JSON format')
                except Exception as e:
                    logger.error(f"处理消息失败: {e}")
                    await self._send_error(websocket, str(e))
        
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"客户端断开连接: {client_info}")
        finally:
            self.clients.discard(websocket)
    
    async def _process_message(self, websocket: WebSocketServerProtocol, data: Dict):
        """处理客户端消息"""
        msg_type = data.get('type')
        msg_payload = data.get('payload', {})
        
        handler = self.message_handlers.get(msg_type)
        if handler:
            await handler(websocket, msg_payload)
        else:
            await self._send_error(websocket, f'Unknown message type: {msg_type}')
    
    async def _broadcast(self, msg_type: str, payload: Dict):
        """广播消息到所有客户端"""
        if not self.clients:
            return
        
        message = json.dumps({
            'type': msg_type,
            'payload': payload
        })
        
        await asyncio.gather(
            *[client.send(message) for client in self.clients],
            return_exceptions=True
        )
    
    async def _send_message(self, websocket: WebSocketServerProtocol, 
                           msg_type: str, payload: Dict):
        """发送消息到指定客户端"""
        message = json.dumps({
            'type': msg_type,
            'payload': payload
        })
        await websocket.send(message)
    
    async def _send_error(self, websocket: WebSocketServerProtocol, error: str):
        """发送错误消息"""
        await self._send_message(websocket, 'error', {'message': error})
    
    # ==================== 消息处理器 ====================
    
    async def _handle_execute_flow(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理执行流程请求"""
        flow_data = payload.get('flow')
        flow_id = payload.get('flowId')
        element_library = payload.get('elementLibrary', [])
        
        logger.info(f"[执行流程] flow_id: {flow_id}, 元素库数量: {len(element_library)}")
        if element_library:
            for el in element_library:
                logger.info(f"  元素: {el.get('id')} - {el.get('name')}")
        
        if not flow_data:
            await self._send_error(websocket, 'Flow data is required')
            return
        
        # 异步执行流程
        asyncio.create_task(self._execute_flow_async(flow_data, flow_id, element_library))
        
        await self._send_message(websocket, 'flow_started', {
            'flowId': flow_id
        })
    
    async def _execute_flow_async(self, flow_data: Dict, flow_id: str, element_library: list = None):
        """异步执行流程"""
        try:
            await self.engine.execute_flow(flow_data, flow_id, element_library)
        except Exception as e:
            logger.error(f"流程执行失败: {e}")
    
    async def _handle_stop_flow(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理停止流程请求"""
        self.engine.stop()
        await self._send_message(websocket, 'flow_stopped', {})
    
    async def _handle_pause_flow(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理暂停流程请求"""
        self.engine.pause()
        await self._send_message(websocket, 'flow_paused', {})
    
    async def _handle_resume_flow(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理恢复流程请求"""
        self.engine.resume()
        await self._send_message(websocket, 'flow_resumed', {})
    
    async def _handle_start_recording(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理开始录制请求"""
        self.recorder.start_recording()
        await self._send_message(websocket, 'recording_started', {})
    
    async def _handle_stop_recording(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理停止录制请求"""
        actions = self.recorder.stop_recording()
        flow = self.recorder.export_to_flow(actions)
        
        await self._send_message(websocket, 'recording_stopped', {
            'actions': [{'type': a.type, 'data': a.data} for a in actions],
            'flow': flow
        })
    
    async def _handle_get_element(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理获取元素请求"""
        x = payload.get('x')
        y = payload.get('y')
        
        # 这里可以实现元素检测逻辑
        element_info = {
            'x': x,
            'y': y,
            'element': None  # 实际实现中返回元素信息
        }
        
        await self._send_message(websocket, 'element_info', element_info)
    
    async def _handle_click_at(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理点击坐标请求"""
        import pyautogui
        x = payload.get('x')
        y = payload.get('y')
        pyautogui.click(x, y)
        await self._send_message(websocket, 'click_executed', {'x': x, 'y': y})
    
    async def _handle_get_window_list(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理获取窗口列表请求"""
        try:
            import pygetwindow as gw
            windows = gw.getAllWindows()
            window_list = [
                {
                    'title': w.title,
                    'left': w.left,
                    'top': w.top,
                    'width': w.width,
                    'height': w.height
                }
                for w in windows if w.title
            ]
            await self._send_message(websocket, 'window_list', {'windows': window_list})
        except Exception as e:
            await self._send_error(websocket, str(e))
    
    async def _handle_ping(self, websocket: WebSocketServerProtocol, payload: Dict):
        """处理心跳 ping 请求"""
        await self._send_message(websocket, 'pong', {'timestamp': time.time()})
    
    # ==================== 引擎回调 ====================
    
    async def _on_node_start(self, node_id: str, node_data: Dict):
        """节点开始回调"""
        await self._broadcast('node_start', {
            'nodeId': node_id,
            'nodeData': node_data
        })
    
    async def _on_node_complete(self, node_id: str, node_data: Dict, error: Exception):
        """节点完成回调"""
        payload = {
            'nodeId': node_id,
            'nodeData': node_data
        }
        if error:
            payload['error'] = str(error)
        
        await self._broadcast('node_complete', payload)
    
    async def _on_flow_complete(self, context):
        """流程完成回调"""
        await self._broadcast('flow_complete', {
            'flowId': context.flow_id,
            'status': context.status.value,
            'duration': context.end_time - context.start_time if context.end_time else 0
        })
    
    async def _on_error(self, context, error: Exception):
        """错误回调"""
        await self._broadcast('flow_error', {
            'flowId': context.flow_id,
            'error': str(error),
            'nodeId': context.current_node_id
        })
    
    async def _on_log(self, log_entry: Dict):
        """日志回调"""
        await self._broadcast('log', log_entry)
