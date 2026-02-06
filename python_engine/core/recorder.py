# -*- coding: utf-8 -*-
"""
操作录制器
录制用户操作并转换为RPA流程
"""

import time
import json
import logging
import uuid
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum

try:
    from pynput import mouse, keyboard
except ImportError:
    mouse = None
    keyboard = None
    
try:
    import pyautogui
except ImportError:
    pyautogui = None

logger = logging.getLogger(__name__)


class ActionType(Enum):
    """操作类型"""
    MOUSE_CLICK = "mouse_click"
    MOUSE_DOUBLE_CLICK = "mouse_double_click"
    MOUSE_MOVE = "mouse_move"
    MOUSE_DRAG = "mouse_drag"
    MOUSE_SCROLL = "mouse_scroll"
    KEY_PRESS = "key_press"
    KEY_HOTKEY = "key_hotkey"
    DELAY = "delay"
    SCREENSHOT = "screenshot"


@dataclass
class RecordedAction:
    """录制的操作"""
    id: str
    type: str
    timestamp: float
    data: Dict[str, Any]
    screenshot: Optional[str] = None  # 截图路径


class ActionRecorder:
    """操作录制器"""
    
    def __init__(self):
        self._recording = False
        self._actions: List[RecordedAction] = []
        self._start_time: Optional[float] = None
        
        # 监听器
        self._mouse_listener: Optional[mouse.Listener] = None
        self._keyboard_listener: Optional[keyboard.Listener] = None
        
        # 状态追踪
        self._last_mouse_pos = (0, 0)
        self._last_click_time = 0
        self._click_count = 0
        self._pressed_keys = set()
        
        # 回调
        self.on_action: Optional[Callable] = None
        self.on_start: Optional[Callable] = None
        self.on_stop: Optional[Callable] = None
    
    def start_recording(self, capture_screenshots: bool = False,
                       screenshot_dir: str = None):
        """
        开始录制
        
        Args:
            capture_screenshots: 是否捕获截图
            screenshot_dir: 截图保存目录
        """
        if self._recording:
            logger.warning("录制已在进行中")
            return
        
        self._recording = True
        self._actions = []
        self._start_time = time.time()
        self._capture_screenshots = capture_screenshots
        self._screenshot_dir = screenshot_dir
        self._pressed_keys.clear()
        
        # 设置鼠标监听
        self._mouse_listener = mouse.Listener(
            on_click=self._on_mouse_click,
            on_scroll=self._on_mouse_scroll,
            on_move=self._on_mouse_move
        )
        
        # 设置键盘监听
        self._keyboard_listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release
        )
        
        self._mouse_listener.start()
        self._keyboard_listener.start()
        
        logger.info("开始录制用户操作")
        
        if self.on_start:
            self.on_start()
    
    def stop_recording(self) -> List[RecordedAction]:
        """停止录制并返回录制的操作"""
        if not self._recording:
            return []
        
        self._recording = False
        
        if self._mouse_listener:
            self._mouse_listener.stop()
        if self._keyboard_listener:
            self._keyboard_listener.stop()
        
        self._mouse_listener = None
        self._keyboard_listener = None
        
        logger.info(f"录制完成，共 {len(self._actions)} 个操作")
        
        if self.on_stop:
            self.on_stop(self._actions)
        
        return self._actions
    
    def is_recording(self) -> bool:
        """检查是否正在录制"""
        return self._recording
    
    def get_actions(self) -> List[RecordedAction]:
        """获取录制的操作"""
        return self._actions.copy()
    
    def clear_actions(self):
        """清空录制的操作"""
        self._actions = []
    
    def export_to_flow(self, actions: List[RecordedAction] = None) -> Dict[str, Any]:
        """
        将录制的操作导出为RPA流程
        
        Returns:
            流程JSON数据
        """
        actions = actions or self._actions
        
        flow = {
            'id': str(uuid.uuid4()),
            'name': f'录制流程_{int(time.time())}',
            'description': '自动录制的RPA流程',
            'nodes': [],
            'edges': []
        }
        
        # 添加开始节点
        start_node = {
            'id': 'start',
            'type': 'start',
            'position': {'x': 100, 'y': 100},
            'data': {'label': '开始'}
        }
        flow['nodes'].append(start_node)
        
        prev_node_id = 'start'
        y_position = 200
        
        for i, action in enumerate(actions):
            node_id = f"node_{i}"
            
            # 根据操作类型创建节点
            if action.type == ActionType.MOUSE_CLICK.value:
                node = self._create_click_node(node_id, action, y_position)
            elif action.type == ActionType.MOUSE_DOUBLE_CLICK.value:
                node = self._create_double_click_node(node_id, action, y_position)
            elif action.type == ActionType.MOUSE_DRAG.value:
                node = self._create_drag_node(node_id, action, y_position)
            elif action.type == ActionType.MOUSE_SCROLL.value:
                node = self._create_scroll_node(node_id, action, y_position)
            elif action.type == ActionType.KEY_PRESS.value:
                node = self._create_key_node(node_id, action, y_position)
            elif action.type == ActionType.KEY_HOTKEY.value:
                node = self._create_hotkey_node(node_id, action, y_position)
            elif action.type == ActionType.DELAY.value:
                node = self._create_delay_node(node_id, action, y_position)
            else:
                continue
            
            flow['nodes'].append(node)
            
            # 添加边
            edge = {
                'id': f'edge_{prev_node_id}_{node_id}',
                'source': prev_node_id,
                'target': node_id
            }
            flow['edges'].append(edge)
            
            prev_node_id = node_id
            y_position += 100
        
        # 添加结束节点
        end_node = {
            'id': 'end',
            'type': 'end',
            'position': {'x': 100, 'y': y_position},
            'data': {'label': '结束'}
        }
        flow['nodes'].append(end_node)
        
        edge = {
            'id': f'edge_{prev_node_id}_end',
            'source': prev_node_id,
            'target': 'end'
        }
        flow['edges'].append(edge)
        
        return flow
    
    def export_to_json(self, filepath: str, actions: List[RecordedAction] = None):
        """导出录制的操作到JSON文件"""
        flow = self.export_to_flow(actions)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(flow, f, ensure_ascii=False, indent=2)
    
    # ==================== 事件处理器 ====================
    
    def _on_mouse_click(self, x, y, button, pressed):
        """鼠标点击事件"""
        if not self._recording:
            return
        
        if not pressed:
            return  # 只在按下时记录
        
        current_time = time.time()
        time_diff = current_time - self._last_click_time
        
        # 检测双击 (300ms内同一位置)
        if (time_diff < 0.3 and 
            abs(x - self._last_mouse_pos[0]) < 5 and 
            abs(y - self._last_mouse_pos[1]) < 5):
            self._click_count += 1
        else:
            self._click_count = 1
        
        self._last_click_time = current_time
        self._last_mouse_pos = (x, y)
        
        # 延迟检测
        if len(self._actions) > 0:
            delay = current_time - self._actions[-1].timestamp
            if delay > 1.0:  # 超过1秒的延迟
                self._add_action(ActionType.DELAY, {'seconds': delay})
        
        # 记录点击
        if self._click_count == 2:
            # 替换上一个单击为双击
            self._actions.pop()
            action_type = ActionType.MOUSE_DOUBLE_CLICK
        else:
            action_type = ActionType.MOUSE_CLICK
        
        self._add_action(action_type, {
            'x': x,
            'y': y,
            'button': str(button)
        })
    
    def _on_mouse_scroll(self, x, y, dx, dy):
        """鼠标滚动事件"""
        if not self._recording:
            return
        
        self._add_action(ActionType.MOUSE_SCROLL, {
            'x': x,
            'y': y,
            'dx': dx,
            'dy': dy
        })
    
    def _on_mouse_move(self, x, y):
        """鼠标移动事件"""
        if not self._recording:
            return
        
        self._last_mouse_pos = (x, y)
    
    def _on_key_press(self, key):
        """键盘按下事件"""
        if not self._recording:
            return
        
        try:
            key_str = key.char
        except AttributeError:
            key_str = str(key).replace('Key.', '')
        
        self._pressed_keys.add(key_str)
        
        # 检测组合键
        if len(self._pressed_keys) > 1:
            # 记录为热键
            self._add_action(ActionType.KEY_HOTKEY, {
                'keys': list(self._pressed_keys)
            })
        else:
            # 记录为单键
            self._add_action(ActionType.KEY_PRESS, {
                'key': key_str
            })
    
    def _on_key_release(self, key):
        """键盘释放事件"""
        try:
            key_str = key.char
        except AttributeError:
            key_str = str(key).replace('Key.', '')
        
        self._pressed_keys.discard(key_str)
    
    def _add_action(self, action_type: ActionType, data: Dict[str, Any]):
        """添加操作记录"""
        action = RecordedAction(
            id=str(uuid.uuid4()),
            type=action_type.value,
            timestamp=time.time(),
            data=data
        )
        
        self._actions.append(action)
        
        if self.on_action:
            self.on_action(action)
        
        logger.debug(f"记录操作: {action_type.value}")
    
    def _capture_screenshot_base(self) -> Optional[str]:
        """捕获截图"""
        if not self._capture_screenshots:
            return None
        
        try:
            screenshot = pyautogui.screenshot()
            filename = f"{self._screenshot_dir}/screenshot_{int(time.time())}.png"
            screenshot.save(filename)
            return filename
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return None
    
    # ==================== 节点创建 ====================
    
    def _create_click_node(self, node_id: str, action: RecordedAction, y: int) -> Dict:
        """创建点击节点"""
        return {
            'id': node_id,
            'type': 'command',
            'position': {'x': 100, 'y': y},
            'data': {
                'label': f'点击 ({action.data["x"]}, {action.data["y"]})',
                'commandType': 'desktop.click',
                'params': {
                    'clickType': 'position',
                    'x': action.data['x'],
                    'y': action.data['y'],
                    'button': action.data.get('button', 'left').split('.')[-1]
                }
            }
        }
    
    def _create_double_click_node(self, node_id: str, action: RecordedAction, y: int) -> Dict:
        """创建双击节点"""
        return {
            'id': node_id,
            'type': 'command',
            'position': {'x': 100, 'y': y},
            'data': {
                'label': f'双击 ({action.data["x"]}, {action.data["y"]})',
                'commandType': 'desktop.click',
                'params': {
                    'clickType': 'position',
                    'x': action.data['x'],
                    'y': action.data['y'],
                    'clicks': 2
                }
            }
        }
    
    def _create_drag_node(self, node_id: str, action: RecordedAction, y: int) -> Dict:
        """创建拖拽节点"""
        return {
            'id': node_id,
            'type': 'command',
            'position': {'x': 100, 'y': y},
            'data': {
                'label': '拖拽',
                'commandType': 'desktop.drag',
                'params': {
                    'startX': action.data.get('startX'),
                    'startY': action.data.get('startY'),
                    'endX': action.data.get('endX'),
                    'endY': action.data.get('endY')
                }
            }
        }
    
    def _create_scroll_node(self, node_id: str, action: RecordedAction, y: int) -> Dict:
        """创建滚动节点"""
        return {
            'id': node_id,
            'type': 'command',
            'position': {'x': 100, 'y': y},
            'data': {
                'label': f'滚动 {action.data["dy"]}',
                'commandType': 'mouse.scroll',
                'params': {
                    'clicks': action.data['dy'] * 3  # 转换滚轮单位
                }
            }
        }
    
    def _create_key_node(self, node_id: str, action: RecordedAction, y: int) -> Dict:
        """创建按键节点"""
        return {
            'id': node_id,
            'type': 'command',
            'position': {'x': 100, 'y': y},
            'data': {
                'label': f'按键 {action.data["key"]}',
                'commandType': 'desktop.key',
                'params': {
                    'key': action.data['key']
                }
            }
        }
    
    def _create_hotkey_node(self, node_id: str, action: RecordedAction, y: int) -> Dict:
        """创建热键节点"""
        keys = action.data.get('keys', [])
        return {
            'id': node_id,
            'type': 'command',
            'position': {'x': 100, 'y': y},
            'data': {
                'label': f'热键 {"+".join(keys)}',
                'commandType': 'desktop.key',
                'params': {
                    'keyCombination': keys
                }
            }
        }
    
    def _create_delay_node(self, node_id: str, action: RecordedAction, y: int) -> Dict:
        """创建延迟节点"""
        return {
            'id': node_id,
            'type': 'command',
            'position': {'x': 100, 'y': y},
            'data': {
                'label': f'等待 {action.data["seconds"]:.1f}s',
                'commandType': 'control.wait',
                'params': {
                    'seconds': action.data['seconds']
                }
            }
        }
