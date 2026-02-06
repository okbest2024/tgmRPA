# -*- coding: utf-8 -*-
"""
桌面自动化模块
实现Windows桌面应用程序自动化
支持UIAutomation、PyAutoGUI等多种技术
"""

import os
import sys
import time
import asyncio
import logging
import subprocess
import re
from typing import Optional, List, Dict, Any, Tuple
from pathlib import Path
from datetime import datetime

# Windows特定导入
try:
    import uiautomation as auto
    import win32gui
    import win32con
    import win32process
    import psutil
    WINDOWS_AVAILABLE = True
except ImportError:
    WINDOWS_AVAILABLE = False

import pyautogui
import pygetwindow as gw
from PIL import Image

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    cv2 = None
    np = None

logger = logging.getLogger(__name__)


class WindowInfo:
    """窗口信息类"""
    def __init__(self, title: str = "", hwnd: int = 0, 
                 left: int = 0, top: int = 0, 
                 width: int = 0, height: int = 0,
                 is_active: bool = False,
                 is_maximized: bool = False,
                 is_minimized: bool = False,
                 process_id: int = 0,
                 process_name: str = ""):
        self.title = title
        self.hwnd = hwnd
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.is_active = is_active
        self.is_maximized = is_maximized
        self.is_minimized = is_minimized
        self.process_id = process_id
        self.process_name = process_name
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'title': self.title,
            'hwnd': self.hwnd,
            'position': {'x': self.left, 'y': self.top},
            'size': {'width': self.width, 'height': self.height},
            'is_active': self.is_active,
            'is_maximized': self.is_maximized,
            'is_minimized': self.is_minimized,
            'process_id': self.process_id,
            'process_name': self.process_name
        }


class DesktopAutomation:
    """桌面自动化控制器"""
    
    def __init__(self):
        self._current_window = None
        self._current_window_info: Optional[WindowInfo] = None
        self._element_cache = {}
        self._attached_windows: Dict[str, Any] = {}  # 存储绑定的窗口对象
        
        # 设置PyAutoGUI安全模式
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1
    
    async def launch_application(self, app_path: str, 
                                  arguments: str = "",
                                  wait_time: int = 5) -> Optional[WindowInfo]:
        """
        启动应用程序
        
        Args:
            app_path: 应用程序路径或系统命令
            arguments: 启动参数
            wait_time: 等待时间
        
        Returns:
            WindowInfo: 窗口信息对象
        """
        try:
            logger.info(f"启动应用: {app_path} {arguments}")
            
            if arguments:
                subprocess.Popen(f'"{app_path}" {arguments}', shell=True)
            else:
                subprocess.Popen(app_path, shell=True)
            
            # 等待应用启动（增加等待时间）
            logger.info(f"等待应用启动 {wait_time} 秒...")
            await asyncio.sleep(wait_time)
            
            # 尝试获取窗口信息（最多重试5次）
            for attempt in range(5):
                window_info = await self._get_window_by_process(app_path)
                if window_info:
                    self._current_window_info = window_info
                    logger.info(f"应用窗口已找到: {window_info.title}")
                    return window_info
                logger.info(f"尝试获取窗口 {attempt+1}/5...")
                await asyncio.sleep(2)
            
            logger.warning("无法获取应用窗口，但应用可能已启动")
            return None
            
            return None
        
        except Exception as e:
            logger.error(f"启动应用失败: {e}")
            return None
    
    async def close_application(self, window_title: str = None,
                                 process_name: str = None,
                                 force_kill: bool = False) -> bool:
        """
        关闭应用程序
        
        Args:
            window_title: 窗口标题
            process_name: 进程名称
            force_kill: 是否强制结束
        
        Returns:
            bool: 是否成功关闭
        """
        try:
            if window_title:
                windows = gw.getWindowsWithTitle(window_title)
                if windows:
                    for win in windows:
                        if force_kill:
                            # 获取进程ID并强制结束
                            import psutil
                            hwnd = win._hWnd
                            _, pid = win32process.GetWindowThreadProcessId(hwnd)
                            process = psutil.Process(pid)
                            process.terminate()
                        else:
                            win.close()
                    logger.info(f"关闭窗口: {window_title}")
                    return True
            
            if process_name:
                import psutil
                for proc in psutil.process_iter(['pid', 'name']):
                    if proc.info['name'].lower() == process_name.lower():
                        if force_kill:
                            proc.kill()
                        else:
                            proc.terminate()
                        logger.info(f"结束进程: {process_name}")
                        return True
            
            return False
        
        except Exception as e:
            logger.error(f"关闭应用失败: {e}")
            return False
    
    async def attach_window(self, window_title: str,
                           match_mode: str = 'contains',
                           wait_time: int = 5) -> Optional[WindowInfo]:
        """
        绑定窗口
        
        Args:
            window_title: 窗口标题
            match_mode: 匹配模式 (contains, equals, regex, startswith)
            wait_time: 等待时间
        
        Returns:
            WindowInfo: 窗口信息对象
        """
        start_time = time.time()
        
        while time.time() - start_time < wait_time:
            try:
                window_info = await self._find_window_by_title(
                    window_title, match_mode
                )
                if window_info:
                    self._current_window_info = window_info
                    # 存储到绑定窗口字典
                    window_key = f"window_{window_info.hwnd}"
                    self._attached_windows[window_key] = window_info
                    logger.info(f"绑定窗口成功: {window_info.title}")
                    return window_info
                
                await asyncio.sleep(0.5)
            
            except Exception as e:
                logger.error(f"绑定窗口失败: {e}")
                await asyncio.sleep(0.5)
        
        logger.warning(f"绑定窗口超时: {window_title}")
        return None
    
    async def click_element(self, element_name: str,
                           element_class: str = None,
                           element_automation_id: str = None,
                           window_obj: str = None,
                           click_type: str = 'default',
                           wait_time: float = 0) -> bool:
        """
        点击元素
        
        Args:
            element_name: 元素名称
            element_class: 元素类名
            element_automation_id: 自动化ID
            window_obj: 窗口对象变量名
            click_type: 点击方式 (default, simulate, invoke)
            wait_time: 点击后等待时间
        
        Returns:
            bool: 是否成功点击
        """
        try:
            # 获取目标窗口
            window = self._get_target_window(window_obj)
            
            # 查找元素
            element = self._find_element(
                name=element_name,
                class_name=element_class,
                automation_id=element_automation_id,
                parent=window
            )
            
            if not element:
                logger.warning(f"未找到元素: {element_name}")
                return False
            
            # 执行点击
            if click_type == 'invoke' and WINDOWS_AVAILABLE:
                # 使用UIA的后台点击
                element.Invoke()
            elif click_type == 'simulate':
                # 模拟鼠标点击
                rect = element.BoundingRectangle
                x = rect.left + rect.width() // 2
                y = rect.top + rect.height() // 2
                pyautogui.click(x, y)
            else:
                # 默认点击
                element.Click()
            
            logger.info(f"点击元素: {element_name}")
            
            if wait_time > 0:
                await asyncio.sleep(wait_time)
            
            return True
        
        except Exception as e:
            logger.error(f"点击元素失败: {e}")
            return False
    
    async def double_click_element(self, element_name: str,
                                    window_obj: str = None,
                                    wait_time: float = 0.5) -> bool:
        """双击元素"""
        try:
            window = self._get_target_window(window_obj)
            element = self._find_element(name=element_name, parent=window)
            
            if not element:
                return False
            
            element.DoubleClick()
            logger.info(f"双击元素: {element_name}")
            
            if wait_time > 0:
                await asyncio.sleep(wait_time)
            
            return True
        
        except Exception as e:
            logger.error(f"双击元素失败: {e}")
            return False
    
    async def right_click_element(self, element_name: str,
                                   window_obj: str = None,
                                   wait_time: float = 0.5) -> bool:
        """右键点击元素"""
        try:
            window = self._get_target_window(window_obj)
            element = self._find_element(name=element_name, parent=window)
            
            if not element:
                return False
            
            rect = element.BoundingRectangle
            x = rect.left + rect.width() // 2
            y = rect.top + rect.height() // 2
            pyautogui.rightClick(x, y)
            logger.info(f"右键点击元素: {element_name}")
            
            if wait_time > 0:
                await asyncio.sleep(wait_time)
            
            return True
        
        except Exception as e:
            logger.error(f"右键点击失败: {e}")
            return False

    async def hover_element(self, element_name: str,
                            element_class: str = None,
                            element_automation_id: str = None,
                            window_obj: str = None,
                            hover_type: str = 'simulate',
                            wait_time: float = 0.5) -> bool:
        """
        悬停在元素上
        
        Args:
            element_name: 元素名称
            element_class: 元素类名
            element_automation_id: 元素Automation ID
            window_obj: 窗口对象变量名
            hover_type: 悬停类型 (simulate=模拟人工移动, direct=直接移动)
            wait_time: 悬停后等待时间
        
        Returns:
            bool: 是否成功
        """
        try:
            window = self._get_target_window(window_obj)
            element = self._find_element(
                name=element_name,
                class_name=element_class,
                automation_id=element_automation_id,
                parent=window
            )
            
            if not element:
                logger.warning(f"未找到元素: {element_name}")
                return False
            
            # 获取元素中心坐标
            rect = element.BoundingRectangle
            x = rect.left + rect.width() // 2
            y = rect.top + rect.height() // 2
            
            # 执行悬停
            if hover_type == 'simulate':
                # 模拟人工移动 - 使用渐变移动
                import pyautogui
                current_x, current_y = pyautogui.position()
                
                # 计算移动步数
                steps = 20
                duration = 0.5  # 总持续时间
                
                for i in range(1, steps + 1):
                    t = i / steps
                    # 使用缓动函数
                    ease_t = t * t * (3 - 2 * t)
                    new_x = current_x + (x - current_x) * ease_t
                    new_y = current_y + (y - current_y) * ease_t
                    pyautogui.moveTo(new_x, new_y, duration=0.01)
                    await asyncio.sleep(duration / steps)
            else:
                # 直接移动
                import pyautogui
                pyautogui.moveTo(x, y, duration=0.1)
            
            logger.info(f"悬停在元素: {element_name} (坐标: {x}, {y})")
            
            # 等待一段时间以触发悬停效果
            if wait_time > 0:
                await asyncio.sleep(wait_time)
            
            return True
        
        except Exception as e:
            logger.error(f"悬停元素失败: {e}")
            return False
    
    async def type_text(self, text: str,
                       element_name: str = None,
                       window_obj: str = None,
                       input_method: str = 'simulate',
                       clear_first: bool = True,
                       press_enter: bool = False) -> bool:
        """
        输入文本
        
        Args:
            text: 要输入的文本
            element_name: 目标元素名称（可选）
            window_obj: 窗口对象变量名
            input_method: 输入方式 (simulate, value, character)
            clear_first: 是否先清空
            press_enter: 是否按回车
        """
        try:
            if element_name:
                # 先点击元素获取焦点
                await self.click_element(element_name, window_obj=window_obj)
                await asyncio.sleep(0.2)
            
            if clear_first:
                pyautogui.hotkey('ctrl', 'a')
                pyautogui.press('delete')
                await asyncio.sleep(0.1)
            
            if input_method == 'simulate':
                # 模拟键盘输入
                pyautogui.typewrite(text, interval=0.01)
            elif input_method == 'character':
                # 逐字符输入
                for char in text:
                    pyautogui.press(char)
                    await asyncio.sleep(0.05)
            elif input_method == 'value' and WINDOWS_AVAILABLE and element_name:
                # 直接设置值（如果元素支持）
                window = self._get_target_window(window_obj)
                element = self._find_element(name=element_name, parent=window)
                if element:
                    element.SendKeys(text)
            
            if press_enter:
                pyautogui.press('enter')
            
            logger.info(f"输入文本: {text[:50]}...")
            return True
        
        except Exception as e:
            logger.error(f"输入文本失败: {e}")
            return False
    
    async def clear_input(self, element_name: str,
                         window_obj: str = None) -> bool:
        """清空输入框"""
        try:
            await self.click_element(element_name, window_obj=window_obj)
            await asyncio.sleep(0.1)
            pyautogui.hotkey('ctrl', 'a')
            pyautogui.press('delete')
            logger.info(f"清空输入框: {element_name}")
            return True
        except Exception as e:
            logger.error(f"清空输入框失败: {e}")
            return False
    
    async def get_element_text(self, element_name: str,
                               window_obj: str = None) -> str:
        """获取元素文本"""
        try:
            window = self._get_target_window(window_obj)
            element = self._find_element(name=element_name, parent=window)
            
            if element:
                text = element.Name or ""
                logger.info(f"获取元素文本: {element_name} = {text[:50]}...")
                return text
            
            return ""
        except Exception as e:
            logger.error(f"获取元素文本失败: {e}")
            return ""
    
    async def get_element_attribute(self, element_name: str,
                                    attribute_name: str,
                                    window_obj: str = None) -> Any:
        """
        获取元素属性
        
        Args:
            element_name: 元素名称
            attribute_name: 属性名称 (IsEnabled, IsVisible, IsChecked, Name, ControlType, BoundingRectangle, HelpText)
            window_obj: 窗口对象变量名
        """
        try:
            window = self._get_target_window(window_obj)
            element = self._find_element(name=element_name, parent=window)
            
            if not element:
                return None
            
            # 映射属性名到UIA属性
            attr_map = {
                'IsEnabled': lambda e: e.IsEnabled,
                'IsVisible': lambda e: e.IsVisible,
                'IsChecked': lambda e: e.GetPropertyValue(auto.PropertyId.IsCheckedProperty) if WINDOWS_AVAILABLE else None,
                'Name': lambda e: e.Name,
                'ControlType': lambda e: e.ControlTypeName if WINDOWS_AVAILABLE else str(e.ControlType),
                'BoundingRectangle': lambda e: {
                    'left': e.BoundingRectangle.left,
                    'top': e.BoundingRectangle.top,
                    'width': e.BoundingRectangle.width(),
                    'height': e.BoundingRectangle.height()
                } if WINDOWS_AVAILABLE else None,
                'HelpText': lambda e: e.HelpText if WINDOWS_AVAILABLE else "",
            }
            
            if attribute_name in attr_map:
                value = attr_map[attribute_name](element)
                logger.info(f"获取属性 {attribute_name}: {value}")
                return value
            
            return None
        except Exception as e:
            logger.error(f"获取元素属性失败: {e}")
            return None
    
    async def element_exists(self, element_name: str,
                            window_obj: str = None,
                            wait_time: float = 0) -> bool:
        """判断元素是否存在"""
        try:
            if wait_time > 0:
                start_time = time.time()
                while time.time() - start_time < wait_time:
                    window = self._get_target_window(window_obj)
                    element = self._find_element(name=element_name, parent=window)
                    if element and element.Exists():
                        return True
                    await asyncio.sleep(0.5)
                return False
            else:
                window = self._get_target_window(window_obj)
                element = self._find_element(name=element_name, parent=window)
                return element is not None and element.Exists()
        except Exception as e:
            logger.error(f"判断元素存在失败: {e}")
            return False
    
    async def wait_for_element(self, element_name: str,
                               timeout: int = 10,
                               window_obj: str = None,
                               wait_disappear: bool = False) -> bool:
        """等待元素出现或消失"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                exists = await self.element_exists(element_name, window_obj)
                
                if wait_disappear:
                    if not exists:
                        logger.info(f"元素已消失: {element_name}")
                        return True
                else:
                    if exists:
                        logger.info(f"元素已出现: {element_name}")
                        return True
                
                await asyncio.sleep(0.5)
            except:
                await asyncio.sleep(0.5)
        
        logger.warning(f"等待元素超时: {element_name}")
        return False
    
    # ========== 窗口操作 ==========
    
    async def activate_window(self, window_obj: str = None,
                             window_title: str = None,
                             bring_to_front: bool = True) -> bool:
        """激活窗口"""
        try:
            if window_obj and window_obj in self._attached_windows:
                window_info = self._attached_windows[window_obj]
                hwnd = window_info.hwnd
            elif window_title:
                windows = gw.getWindowsWithTitle(window_title)
                if windows:
                    hwnd = windows[0]._hWnd
                else:
                    return False
            elif self._current_window_info:
                hwnd = self._current_window_info.hwnd
            else:
                return False
            
            if WINDOWS_AVAILABLE:
                # 使用Win32 API激活窗口
                if win32gui.IsIconic(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                
                if bring_to_front:
                    win32gui.SetForegroundWindow(hwnd)
                else:
                    win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            
            logger.info(f"激活窗口: {window_title or window_obj}")
            return True
        except Exception as e:
            logger.error(f"激活窗口失败: {e}")
            return False
    
    async def maximize_window(self, window_obj: str = None,
                             window_title: str = None) -> bool:
        """最大化窗口"""
        try:
            if window_title:
                windows = gw.getWindowsWithTitle(window_title)
                if windows:
                    windows[0].maximize()
            elif window_obj and window_obj in self._attached_windows:
                hwnd = self._attached_windows[window_obj].hwnd
                if WINDOWS_AVAILABLE:
                    win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
            elif self._current_window_info:
                hwnd = self._current_window_info.hwnd
                if WINDOWS_AVAILABLE:
                    win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
            
            logger.info("最大化窗口")
            return True
        except Exception as e:
            logger.error(f"最大化窗口失败: {e}")
            return False
    
    async def minimize_window(self, window_obj: str = None,
                             window_title: str = None) -> bool:
        """最小化窗口"""
        try:
            if window_title:
                windows = gw.getWindowsWithTitle(window_title)
                if windows:
                    windows[0].minimize()
            elif window_obj and window_obj in self._attached_windows:
                hwnd = self._attached_windows[window_obj].hwnd
                if WINDOWS_AVAILABLE:
                    win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
            elif self._current_window_info:
                hwnd = self._current_window_info.hwnd
                if WINDOWS_AVAILABLE:
                    win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
            
            logger.info("最小化窗口")
            return True
        except Exception as e:
            logger.error(f"最小化窗口失败: {e}")
            return False
    
    async def restore_window(self, window_obj: str = None,
                            window_title: str = None) -> bool:
        """恢复窗口"""
        try:
            if window_title:
                windows = gw.getWindowsWithTitle(window_title)
                if windows:
                    windows[0].restore()
            elif window_obj and window_obj in self._attached_windows:
                hwnd = self._attached_windows[window_obj].hwnd
                if WINDOWS_AVAILABLE:
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            elif self._current_window_info:
                hwnd = self._current_window_info.hwnd
                if WINDOWS_AVAILABLE:
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            
            logger.info("恢复窗口")
            return True
        except Exception as e:
            logger.error(f"恢复窗口失败: {e}")
            return False
    
    async def get_window_info(self, window_obj: str = None,
                             window_title: str = None,
                             info_type: str = 'all') -> Any:
        """
        获取窗口信息
        
        Args:
            info_type: all, title, position, size, is_active, is_maximized, process_id, process_name
        """
        try:
            window_info = None
            
            if window_obj and window_obj in self._attached_windows:
                window_info = self._attached_windows[window_obj]
            elif window_title:
                window_info = await self._find_window_by_title(window_title)
            elif self._current_window_info:
                window_info = self._current_window_info
            
            if not window_info:
                return None
            
            info_map = {
                'all': lambda w: w.to_dict(),
                'title': lambda w: w.title,
                'position': lambda w: {'x': w.left, 'y': w.top},
                'size': lambda w: {'width': w.width, 'height': w.height},
                'is_active': lambda w: w.is_active,
                'is_maximized': lambda w: w.is_maximized,
                'process_id': lambda w: w.process_id,
                'process_name': lambda w: w.process_name,
            }
            
            result = info_map.get(info_type, lambda w: w.to_dict())(window_info)
            logger.info(f"获取窗口信息: {info_type}")
            return result
        except Exception as e:
            logger.error(f"获取窗口信息失败: {e}")
            return None
    
    async def capture_screenshot(self, window_obj: str = None,
                                 filename: str = None,
                                 save_path: str = None) -> str:
        """
        截图
        
        Returns:
            str: 截图文件路径
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            if not filename:
                filename = f"screenshot_{timestamp}"
            
            if not save_path:
                save_path = os.path.join(os.path.expanduser("~"), "Pictures", "RPA_Screenshots")
            
            os.makedirs(save_path, exist_ok=True)
            
            filepath = os.path.join(save_path, f"{filename}.png")
            
            if window_obj and window_obj in self._attached_windows:
                # 截取特定窗口
                window_info = self._attached_windows[window_obj]
                screenshot = pyautogui.screenshot(region=(
                    window_info.left, window_info.top,
                    window_info.width, window_info.height
                ))
            else:
                # 截取全屏
                screenshot = pyautogui.screenshot()
            
            screenshot.save(filepath)
            logger.info(f"截图保存: {filepath}")
            return filepath
        
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return ""
    
    # ========== 辅助方法 ==========
    
    def _get_target_window(self, window_obj: str = None) -> Optional[Any]:
        """获取目标窗口"""
        if window_obj and window_obj in self._attached_windows:
            hwnd = self._attached_windows[window_obj].hwnd
            if WINDOWS_AVAILABLE:
                return auto.ControlFromHandle(hwnd)
        
        if self._current_window_info:
            if WINDOWS_AVAILABLE:
                return auto.ControlFromHandle(self._current_window_info.hwnd)
        
        return None
    
    def _find_element(self, name: str = None,
                     class_name: str = None,
                     automation_id: str = None,
                     parent: Any = None) -> Optional[Any]:
        """查找元素 - 使用精确匹配和优先级策略"""
        if not WINDOWS_AVAILABLE:
            return None
        
        try:
            search_root = parent if parent else auto.GetRootControl()
            
            # 使用深度优先搜索查找元素
            def search_control(control, depth=0):
                # 检查当前控件 - 优先级：automation_id > name > class_name
                
                # 1. 首先尝试精确匹配 automation_id（最可靠）
                if automation_id and control.AutomationId == automation_id:
                    return control
                
                # 2. 然后尝试精确匹配 name
                if name and control.Name == name:
                    return control
                
                # 3. 最后尝试匹配 class_name
                if class_name and control.ClassName == class_name:
                    return control
                
                # 递归搜索子控件
                for child in control.GetChildren():
                    result = search_control(child, depth + 1)
                    if result:
                        return result
                
                return None
            
            result = search_control(search_root)
            if result and result.Exists():
                logger.info(f"找到元素: {result.Name} (类型: {result.ControlTypeName})")
                return result
            
            # 如果没找到，尝试模糊匹配（作为备选）
            logger.warning(f"精确匹配失败，尝试模糊匹配: name={name}, class={class_name}")
            def fuzzy_search(control):
                if name and control.Name and name in control.Name:
                    return control
                if automation_id and control.AutomationId and automation_id in control.AutomationId:
                    return control
                for child in control.GetChildren():
                    result = fuzzy_search(child)
                    if result:
                        return result
                return None
            
            result = fuzzy_search(search_root)
            if result and result.Exists():
                logger.info(f"模糊匹配找到元素: {result.Name}")
                return result
            
            logger.error(f"未找到元素: name={name}, class={class_name}, automation_id={automation_id}")
            return None
        except Exception as e:
            logger.error(f"查找元素失败: {e}")
            return None
    
    async def _find_window_by_title(self, title: str, 
                                    match_mode: str = 'contains') -> Optional[WindowInfo]:
        """根据标题查找窗口"""
        try:
            all_windows = gw.getAllWindows()
            
            for win in all_windows:
                if not win.title:
                    continue
                
                match = False
                if match_mode == 'contains':
                    match = title in win.title
                elif match_mode == 'equals':
                    match = title == win.title
                elif match_mode == 'regex':
                    match = bool(re.search(title, win.title))
                elif match_mode == 'startswith':
                    match = win.title.startswith(title)
                
                if match:
                    hwnd = win._hWnd
                    _, pid = win32process.GetWindowThreadProcessId(hwnd) if WINDOWS_AVAILABLE else (0, 0)
                    
                    try:
                        import psutil
                        process = psutil.Process(pid)
                        process_name = process.name()
                    except:
                        process_name = ""
                    
                    return WindowInfo(
                        title=win.title,
                        hwnd=hwnd,
                        left=win.left,
                        top=win.top,
                        width=win.width,
                        height=win.height,
                        is_active=win.isActive,
                        is_maximized=win.isMaximized if hasattr(win, 'isMaximized') else False,
                        is_minimized=win.isMinimized if hasattr(win, 'isMinimized') else False,
                        process_id=pid,
                        process_name=process_name
                    )
            
            return None
        except Exception as e:
            logger.error(f"查找窗口失败: {e}")
            return None
    
    async def _get_window_by_process(self, app_path: str) -> Optional[WindowInfo]:
        """根据进程路径获取窗口"""
        try:
            import psutil
            process_name = os.path.basename(app_path).lower()
            
            for proc in psutil.process_iter(['pid', 'name', 'exe']):
                try:
                    if proc.info['name'].lower() == process_name:
                        pid = proc.info['pid']
                        
                        # 查找该进程的窗口
                        def callback(hwnd, extra):
                            _, window_pid = win32process.GetWindowThreadProcessId(hwnd)
                            if window_pid == pid and win32gui.IsWindowVisible(hwnd):
                                title = win32gui.GetWindowText(hwnd)
                                if title:
                                    rect = win32gui.GetWindowRect(hwnd)
                                    extra.append({
                                        'hwnd': hwnd,
                                        'title': title,
                                        'left': rect[0],
                                        'top': rect[1],
                                        'width': rect[2] - rect[0],
                                        'height': rect[3] - rect[1]
                                    })
                            return True
                        
                        windows = []
                        if WINDOWS_AVAILABLE:
                            win32gui.EnumWindows(callback, windows)
                        
                        if windows:
                            win = windows[0]
                            return WindowInfo(
                                title=win['title'],
                                hwnd=win['hwnd'],
                                left=win['left'],
                                top=win['top'],
                                width=win['width'],
                                height=win['height'],
                                process_id=pid,
                                process_name=process_name
                            )
                except:
                    continue
            
            return None
        except Exception as e:
            logger.error(f"获取进程窗口失败: {e}")
            return None
    
    async def get_window_list(self) -> List[Dict[str, Any]]:
        """获取所有窗口列表"""
        windows = []
        
        try:
            all_windows = gw.getAllWindows()
            for win in all_windows:
                if win.title:
                    try:
                        hwnd = win._hWnd
                        _, pid = win32process.GetWindowThreadProcessId(hwnd) if WINDOWS_AVAILABLE else (0, 0)
                        
                        try:
                            import psutil
                            process = psutil.Process(pid)
                            process_name = process.name()
                        except:
                            process_name = ""
                        
                        windows.append({
                            'title': win.title,
                            'hwnd': hwnd,
                            'left': win.left,
                            'top': win.top,
                            'width': win.width,
                            'height': win.height,
                            'is_active': win.isActive,
                            'process_id': pid,
                            'process_name': process_name
                        })
                    except:
                        pass
        except Exception as e:
            logger.error(f"获取窗口列表失败: {e}")
        
        return windows
    
    async def highlight_element(self, element_data: Dict[str, Any], 
                                 duration: float = 3.0,
                                 flash_count: int = 3) -> bool:
        """
        在屏幕上高亮显示元素（红框闪烁）
        
        Args:
            element_data: 元素数据
            duration: 总持续时间（秒）
            flash_count: 闪烁次数
            
        Returns:
            bool: 是否成功高亮
        """
        if not WINDOWS_AVAILABLE:
            logger.warning("Windows API不可用，无法高亮元素")
            return False
        
        try:
            import win32gui
            import win32con
            import win32api
            import threading
            import time
            
            # 查找元素
            name = element_data.get('name', '')
            control_type = element_data.get('control_type', '')
            automation_id = element_data.get('automation_id', '')
            
            # 尝试找到元素
            found_element = None
            
            def search_control(control, depth=0):
                nonlocal found_element
                if depth > 5 or found_element:
                    return
                
                # 检查名称匹配
                if name and control.Name and name in control.Name:
                    found_element = control
                    return
                
                # 检查 AutomationId
                if automation_id and control.AutomationId == automation_id:
                    found_element = control
                    return
                
                # 递归查找
                for child in control.GetChildren():
                    search_control(child, depth + 1)
            
            import uiautomation as auto
            search_control(auto.GetRootControl())
            
            if not found_element or not found_element.Exists():
                logger.warning(f"未找到元素: {name}")
                return False
            
            # 获取元素位置
            rect = found_element.BoundingRectangle
            left, top, right, bottom = rect.left, rect.top, rect.right, rect.bottom
            
            # 创建高亮窗口类
            class HighlightWindow:
                def __init__(self, left, top, right, bottom):
                    self.left = left
                    self.top = top
                    self.right = right
                    self.bottom = bottom
                    self.hwnd = None
                    
                def create(self):
                    # 注册窗口类
                    wc = win32gui.WNDCLASS()
                    wc.lpfnWndProc = self._wnd_proc
                    wc.hInstance = win32api.GetModuleHandle(None)
                    wc.hCursor = win32gui.LoadCursor(None, win32con.IDC_ARROW)
                    wc.hbrBackground = win32gui.GetStockObject(win32con.NULL_BRUSH)
                    wc.lpszClassName = "RPA_Highlight_Window"
                    
                    try:
                        win32gui.RegisterClass(wc)
                    except:
                        pass  # 类可能已存在
                    
                    # 创建窗口
                    style = win32con.WS_POPUP | win32con.WS_VISIBLE | win32con.WS_EX_TOPMOST
                    self.hwnd = win32gui.CreateWindowEx(
                        win32con.WS_EX_TOPMOST | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_LAYERED,
                        "RPA_Highlight_Window",
                        "",
                        style,
                        self.left, self.top,
                        self.right - self.left, self.bottom - self.top,
                        None, None, wc.hInstance, None
                    )
                    
                    # 设置窗口透明度和颜色键
                    win32gui.SetLayeredWindowAttributes(
                        self.hwnd, 
                        win32api.RGB(0, 0, 0), 
                        128,  # 半透明
                        win32con.LWA_ALPHA | win32con.LWA_COLORKEY
                    )
                    
                    return self.hwnd
                
                def _wnd_proc(self, hwnd, msg, wParam, lParam):
                    if msg == win32con.WM_PAINT:
                        hdc, ps = win32gui.BeginPaint(hwnd)
                        
                        # 创建红色画笔（3像素宽）
                        pen = win32gui.CreatePen(win32con.PS_SOLID, 3, win32api.RGB(255, 0, 0))
                        old_pen = win32gui.SelectObject(hdc, pen)
                        
                        # 画红色边框
                        width = self.right - self.left
                        height = self.bottom - self.top
                        win32gui.Rectangle(hdc, 0, 0, width, height)
                        
                        # 清理
                        win32gui.SelectObject(hdc, old_pen)
                        win32gui.DeleteObject(pen)
                        win32gui.EndPaint(hwnd, ps)
                        return 0
                    
                    return win32gui.DefWindowProc(hwnd, msg, wParam, lParam)
                
                def destroy(self):
                    if self.hwnd:
                        win32gui.DestroyWindow(self.hwnd)
            
            # 创建高亮窗口并闪烁
            highlight = HighlightWindow(left, top, right, bottom)
            highlight.create()
            
            # 闪烁效果
            flash_interval = duration / (flash_count * 2)
            for _ in range(flash_count):
                win32gui.ShowWindow(highlight.hwnd, win32con.SW_SHOW)
                time.sleep(flash_interval)
                win32gui.ShowWindow(highlight.hwnd, win32con.SW_HIDE)
                time.sleep(flash_interval)
            
            highlight.destroy()
            logger.info(f"元素高亮完成: {name}")
            return True
            
        except Exception as e:
            logger.error(f"高亮元素失败: {e}")
            import traceback
            traceback.print_exc()
            return False
