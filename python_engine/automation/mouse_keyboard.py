# -*- coding: utf-8 -*-
"""
鼠标键盘控制器
实现精确的鼠标键盘模拟操作
"""

import time
import logging
from typing import Tuple, Optional, List
from dataclasses import dataclass
from enum import Enum

import pyautogui
import pyperclip
from pynput import mouse, keyboard as pynput_keyboard

logger = logging.getLogger(__name__)


class MouseButton(Enum):
    """鼠标按钮"""
    LEFT = "left"
    RIGHT = "right"
    MIDDLE = "middle"


@dataclass
class Point:
    """坐标点"""
    x: int
    y: int


class MouseKeyboardController:
    """鼠标键盘控制器"""
    
    def __init__(self):
        # 设置PyAutoGUI
        pyautogui.FAILSAFE = True  # 鼠标移到左上角停止
        pyautogui.PAUSE = 0.05
        
        # 屏幕尺寸
        self.screen_width, self.screen_height = pyautogui.size()
        
        # 监听状态
        self._recording = False
        self._recorded_actions = []
        self._mouse_listener = None
        self._keyboard_listener = None
    
    # ==================== 鼠标操作 ====================
    
    def get_position(self) -> Point:
        """获取当前鼠标位置"""
        x, y = pyautogui.position()
        return Point(x, y)
    
    def move_to(self, x: int, y: int, duration: float = 0.25):
        """
        移动鼠标到指定位置
        
        Args:
            x: X坐标
            y: Y坐标
            duration: 移动持续时间
        """
        pyautogui.moveTo(x, y, duration=duration)
    
    def move_relative(self, dx: int, dy: int, duration: float = 0.25):
        """相对移动鼠标"""
        pyautogui.moveRel(dx, dy, duration=duration)
    
    def click(self, x: int = None, y: int = None, 
             button: str = "left", clicks: int = 1,
             interval: float = 0.0):
        """
        点击鼠标
        
        Args:
            x: X坐标(默认当前位置)
            y: Y坐标(默认当前位置)
            button: 按钮 (left, right, middle)
            clicks: 点击次数
            interval: 多次点击间隔
        """
        pyautogui.click(x=x, y=y, button=button, 
                       clicks=clicks, interval=interval)
    
    def double_click(self, x: int = None, y: int = None,
                    button: str = "left", interval: float = 0.0):
        """双击鼠标"""
        pyautogui.doubleClick(x=x, y=y, button=button, interval=interval)
    
    def triple_click(self, x: int = None, y: int = None,
                    button: str = "left", interval: float = 0.0):
        """三击鼠标"""
        pyautogui.tripleClick(x=x, y=y, button=button, interval=interval)
    
    def mouse_down(self, button: str = "left"):
        """按下鼠标按钮"""
        pyautogui.mouseDown(button=button)
    
    def mouse_up(self, button: str = "left"):
        """释放鼠标按钮"""
        pyautogui.mouseUp(button=button)
    
    def drag_to(self, x: int, y: int, duration: float = 0.5,
               button: str = "left"):
        """拖拽到指定位置"""
        pyautogui.dragTo(x, y, duration=duration, button=button)
    
    def drag_relative(self, dx: int, dy: int, duration: float = 0.5,
                     button: str = "left"):
        """相对拖拽"""
        pyautogui.dragRel(dx, dy, duration=duration, button=button)
    
    def scroll(self, clicks: int, x: int = None, y: int = None):
        """
        滚动鼠标滚轮
        
        Args:
            clicks: 滚动次数(正数向上，负数向下)
            x: 鼠标X位置
            y: 鼠标Y位置
        """
        pyautogui.scroll(clicks, x=x, y=y)
    
    def hscroll(self, clicks: int, x: int = None, y: int = None):
        """水平滚动"""
        pyautogui.hscroll(clicks, x=x, y=y)
    
    # ==================== 键盘操作 ====================
    
    def type_text(self, text: str, interval: float = 0.01):
        """
        输入文本
        
        Args:
            text: 要输入的文本
            interval: 按键间隔
        """
        pyautogui.typewrite(text, interval=interval)
    
    def press_key(self, key: str, presses: int = 1, interval: float = 0.0):
        """
        按下按键
        
        Args:
            key: 按键名称
            presses: 按键次数
            interval: 间隔
        """
        pyautogui.press(key, presses=presses, interval=interval)
    
    def hotkey(self, *keys: str):
        """
        按下组合键
        
        Args:
            *keys: 按键序列，如 'ctrl', 'c'
        """
        pyautogui.hotkey(*keys)
    
    def key_down(self, key: str):
        """按下按键(不释放)"""
        pyautogui.keyDown(key)
    
    def key_up(self, key: str):
        """释放按键"""
        pyautogui.keyUp(key)
    
    def hold_key(self, key: str):
        """上下文管理器方式按住按键"""
        return pyautogui.hold(key)
    
    # ==================== 剪贴板操作 ====================
    
    def copy_to_clipboard(self, text: str):
        """复制文本到剪贴板"""
        pyperclip.copy(text)
    
    def paste_from_clipboard(self) -> str:
        """从剪贴板粘贴"""
        return pyperclip.paste()
    
    def paste(self):
        """执行粘贴操作"""
        self.hotkey('ctrl', 'v')
    
    def copy(self):
        """执行复制操作"""
        self.hotkey('ctrl', 'c')
    
    def cut(self):
        """执行剪切操作"""
        self.hotkey('ctrl', 'x')
    
    def select_all(self):
        """全选"""
        self.hotkey('ctrl', 'a')
    
    # ==================== 屏幕操作 ====================
    
    def screenshot(self, region: Tuple[int, int, int, int] = None) -> 'PIL.Image.Image':
        """
        屏幕截图
        
        Args:
            region: (left, top, width, height)
        """
        return pyautogui.screenshot(region=region)
    
    def locate_on_screen(self, image_path: str, 
                        confidence: float = 0.9,
                        region: Tuple[int, int, int, int] = None):
        """在屏幕上查找图像"""
        try:
            return pyautogui.locateOnScreen(image_path, 
                                           confidence=confidence,
                                           region=region)
        except Exception as e:
            logger.error(f"图像查找失败: {e}")
            return None
    
    def locate_center_on_screen(self, image_path: str,
                                confidence: float = 0.9):
        """查找图像中心位置"""
        try:
            return pyautogui.locateCenterOnScreen(image_path, 
                                                 confidence=confidence)
        except Exception as e:
            logger.error(f"图像查找失败: {e}")
            return None
    
    # ==================== 录制功能 ====================
    
    def start_recording(self):
        """开始录制鼠标键盘操作"""
        self._recording = True
        self._recorded_actions = []
        
        # 鼠标监听
        def on_click(x, y, button, pressed):
            if self._recording:
                self._recorded_actions.append({
                    'type': 'mouse_click',
                    'x': x,
                    'y': y,
                    'button': str(button),
                    'pressed': pressed,
                    'time': time.time()
                })
        
        def on_scroll(x, y, dx, dy):
            if self._recording:
                self._recorded_actions.append({
                    'type': 'mouse_scroll',
                    'x': x,
                    'y': y,
                    'dx': dx,
                    'dy': dy,
                    'time': time.time()
                })
        
        # 键盘监听
        def on_press(key):
            if self._recording:
                try:
                    key_str = key.char
                except AttributeError:
                    key_str = str(key)
                
                self._recorded_actions.append({
                    'type': 'key_press',
                    'key': key_str,
                    'time': time.time()
                })
        
        self._mouse_listener = mouse.Listener(on_click=on_click, 
                                              on_scroll=on_scroll)
        self._keyboard_listener = pynput_keyboard.Listener(on_press=on_press)
        
        self._mouse_listener.start()
        self._keyboard_listener.start()
        
        logger.info("开始录制操作")
    
    def stop_recording(self) -> List[Dict]:
        """停止录制并返回录制的操作"""
        self._recording = False
        
        if self._mouse_listener:
            self._mouse_listener.stop()
        if self._keyboard_listener:
            self._keyboard_listener.stop()
        
        self._mouse_listener = None
        self._keyboard_listener = None
        
        logger.info(f"录制完成，共 {len(self._recorded_actions)} 个操作")
        return self._recorded_actions
    
    def is_recording(self) -> bool:
        """检查是否正在录制"""
        return self._recording
    
    # ==================== 安全功能 ====================
    
    def is_on_screen(self, x: int, y: int) -> bool:
        """检查坐标是否在屏幕范围内"""
        return 0 <= x <= self.screen_width and 0 <= y <= self.screen_height
    
    def get_screen_size(self) -> Tuple[int, int]:
        """获取屏幕尺寸"""
        return (self.screen_width, self.screen_height)
    
    def pause(self, seconds: float):
        """暂停指定时间"""
        time.sleep(seconds)
