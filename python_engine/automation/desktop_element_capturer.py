#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows桌面程序元素捕获器 - 影刀风格
支持可视化元素选择和高亮
"""

import asyncio
import json
import logging
import threading
import time
import traceback
from typing import Optional, Dict, Any, Callable, List
from dataclasses import dataclass, asdict

# Windows API 导入
try:
    import win32gui
    import win32con
    import win32api
    import win32process
    WINDOWS_API_AVAILABLE = True
except ImportError:
    WINDOWS_API_AVAILABLE = False
    win32gui = win32con = win32api = win32process = None

try:
    import uiautomation as auto
    UIA_AVAILABLE = True
except ImportError:
    UIA_AVAILABLE = False
    auto = None

logger = logging.getLogger(__name__)

# Windows 常量
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_POPUP = 0x80000000
SWP_FRAMECHANGED = 0x0020
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_SHOWWINDOW = 0x0040
SWP_NOACTIVATE = 0x0010
SWP_HIDEWINDOW = 0x0080
HWND_TOPMOST = -1
LWA_ALPHA = 0x00000002
GWL_EXSTYLE = -20

# 屏幕尺寸常量
SM_CXSCREEN = 0
SM_CYSCREEN = 1

# 画笔/画刷常量
NULL_BRUSH = 5
PS_SOLID = 0

# Windows消息
WM_PAINT = 0x000F

# ShowWindow常量
SW_HIDE = 0

# 绘制模式
TRANSPARENT = 1

# DrawText格式
DT_LEFT = 0x00000000
DT_VCENTER = 0x00000004
DT_SINGLELINE = 0x00000020

# 虚拟键码
VK_CONTROL = 0x11
VK_SHIFT = 0x10
VK_ESCAPE = 0x1B
VK_LBUTTON = 0x01


@dataclass
class DesktopElementInfo:
    """桌面元素信息"""
    name: str = ""
    control_type: str = ""
    automation_id: str = ""
    class_name: str = ""
    bounding_rectangle: Dict[str, int] = None
    process_id: int = 0
    process_name: str = ""
    window_title: str = ""
    parent_name: str = ""
    locator_suggestions: List[Dict[str, str]] = None
    path: str = ""
    
    def __post_init__(self):
        if self.bounding_rectangle is None:
            self.bounding_rectangle = {'left': 0, 'top': 0, 'width': 0, 'height': 0}
        if self.locator_suggestions is None:
            self.locator_suggestions = []
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DesktopElementCapturer:
    """Windows桌面元素捕获器"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._is_capturing = False
        self._captured_element: Optional[DesktopElementInfo] = None
        self._capture_callback: Optional[Callable] = None
        self._hover_element = None
        self._hook_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        # 高亮窗口句柄
        self._highlight_hwnd = None
        self._label_hwnd = None
        self._hint_hwnd = None
        
        self._initialized = True
        
        # 检查可用性
        if not WINDOWS_API_AVAILABLE:
            logger.warning("Windows API (pywin32) 不可用")
        if not UIA_AVAILABLE:
            logger.warning("UIAutomation 不可用，尝试安装: pip install uiautomation")
    
    def is_available(self) -> bool:
        """检查捕获器是否可用"""
        return WINDOWS_API_AVAILABLE and UIA_AVAILABLE
    
    def start_capture(self, callback: Callable[[DesktopElementInfo], None] = None) -> bool:
        """开始元素捕获模式"""
        if not self.is_available():
            error_msg = "Windows元素捕获不可用: "
            if not WINDOWS_API_AVAILABLE:
                error_msg += "缺少 pywin32; "
            if not UIA_AVAILABLE:
                error_msg += "缺少 uiautomation; "
            error_msg += "请运行: pip install pywin32 uiautomation"
            logger.error(error_msg)
            return False
        
        if self._is_capturing:
            logger.warning("元素捕获已在进行中，请先停止")
            return False
        
        try:
            self._is_capturing = True
            self._capture_callback = callback
            self._captured_element = None
            self._stop_event.clear()
            
            # 创建高亮窗口
            if not self._create_windows():
                logger.error("创建高亮窗口失败")
                self._is_capturing = False
                return False
            
            # 启动捕获循环线程
            self._hook_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._hook_thread.start()
            
            logger.info("[桌面元素捕获] 模式已启动")
            logger.info("         将鼠标移动到目标元素上")
            logger.info("         Ctrl + Shift + 点击 = 捕获")
            logger.info("         ESC = 退出")
            
            return True
            
        except Exception as e:
            logger.error(f"启动捕获失败: {e}")
            logger.error(traceback.format_exc())
            self._is_capturing = False
            return False
    
    def stop_capture(self):
        """停止元素捕获"""
        if not self._is_capturing:
            return
        
        logger.info("[桌面元素捕获] 正在停止...")
        self._stop_event.set()
        self._is_capturing = False
        
        # 销毁窗口
        self._destroy_windows()
        
        # 等待线程结束
        if self._hook_thread and self._hook_thread.is_alive():
            self._hook_thread.join(timeout=1.0)
        
        logger.info("[桌面元素捕获] 已停止")
    
    def _create_windows(self) -> bool:
        """创建所有捕获窗口"""
        try:
            self._create_highlight_window()
            self._create_label_window()
            self._create_hint_window()
            return True
        except Exception as e:
            logger.error(f"创建窗口失败: {e}")
            return False
    
    def _create_highlight_window(self):
        """创建元素高亮窗口 - 影刀风格红色边框"""
        try:
            # 注册窗口类
            class_name = "RPA_Highlight_" + str(id(self))
            wc = win32gui.WNDCLASS()
            wc.lpfnWndProc = self._highlight_wnd_proc
            wc.hInstance = win32api.GetModuleHandle(None)
            wc.lpszClassName = class_name
            
            try:
                win32gui.RegisterClass(wc)
            except Exception as e:
                logger.debug(f"窗口类已存在或注册失败: {e}")
            
            # 创建分层透明窗口 - 使用WS_EX_LAYERED实现透明效果
            ex_style = (
                WS_EX_LAYERED |      # 分层窗口，支持透明
                WS_EX_TRANSPARENT |   # 点击穿透
                WS_EX_TOOLWINDOW |    # 工具窗口，不在任务栏显示
                WS_EX_NOACTIVATE      # 不获取焦点
            )
            
            self._highlight_hwnd = win32gui.CreateWindowEx(
                ex_style,
                class_name,
                "",
                WS_POPUP,  # 弹出窗口，无边框
                0, 0, 0, 0,  # 初始位置和大小
                0, 0, wc.hInstance, None
            )
            
            if not self._highlight_hwnd:
                raise Exception("CreateWindowEx 失败")
            
            # 设置分层窗口属性 - 使用Alpha通道实现半透明
            # 注意：LWA_COLORKEY会使指定颜色透明，这里只使用Alpha
            from ctypes import windll
            windll.user32.SetLayeredWindowAttributes(
                self._highlight_hwnd,  # 窗口句柄
                0,                     # 透明色（不使用）
                200,                   # Alpha值 (0-255)，200约等于78%不透明
                LWA_ALPHA              # 使用Alpha混合
            )
            
            # 设置窗口始终在最顶层
            win32gui.SetWindowPos(
                self._highlight_hwnd,
                HWND_TOPMOST,  # 最顶层
                0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
            )
            
            logger.debug(f"高亮窗口创建成功: {self._highlight_hwnd}")
            
        except Exception as e:
            logger.error(f"创建高亮窗口失败: {e}")
            raise
    
    def _create_label_window(self):
        """创建元素信息标签窗口"""
        try:
            class_name = "RPA_Label_" + str(id(self))
            wc = win32gui.WNDCLASS()
            wc.lpfnWndProc = self._label_wnd_proc
            wc.hInstance = win32api.GetModuleHandle(None)
            wc.hbrBackground = win32gui.CreateSolidBrush(win32api.RGB(255, 77, 79))
            wc.lpszClassName = class_name
            
            try:
                win32gui.RegisterClass(wc)
            except:
                pass
            
            ex_style = WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            
            self._label_hwnd = win32gui.CreateWindowEx(
                ex_style,
                class_name,
                "",
                WS_POPUP,
                0, 0, 200, 30,
                0, 0, wc.hInstance, None
            )
            
            if self._label_hwnd:
                from ctypes import windll
                windll.user32.SetLayeredWindowAttributes(
                    self._label_hwnd, 0, 230, LWA_ALPHA
                )
            
        except Exception as e:
            logger.error(f"创建标签窗口失败: {e}")
    
    def _create_hint_window(self):
        """创建操作提示窗口"""
        try:
            class_name = "RPA_Hint_" + str(id(self))
            wc = win32gui.WNDCLASS()
            wc.lpfnWndProc = self._hint_wnd_proc
            wc.hInstance = win32api.GetModuleHandle(None)
            wc.hbrBackground = win32gui.CreateSolidBrush(win32api.RGB(45, 45, 48))
            wc.lpszClassName = class_name
            
            try:
                win32gui.RegisterClass(wc)
            except:
                pass
            
            ex_style = WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            
            # 屏幕居中顶部
            screen_width = win32api.GetSystemMetrics(0)
            width, height = 320, 90
            x = (screen_width - width) // 2
            y = 30
            
            self._hint_hwnd = win32gui.CreateWindowEx(
                ex_style,
                class_name,
                "",
                WS_POPUP,
                x, y, width, height,
                0, 0, wc.hInstance, None
            )
            
            if self._hint_hwnd:
                from ctypes import windll
                windll.user32.SetLayeredWindowAttributes(
                    self._hint_hwnd, 0, 245, LWA_ALPHA
                )
                # 显示窗口
                win32gui.SetWindowPos(
                    self._hint_hwnd, HWND_TOPMOST,
                    0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW | SWP_NOACTIVATE
                )
            
        except Exception as e:
            logger.error(f"创建提示窗口失败: {e}")
    
    def _destroy_windows(self):
        """销毁所有窗口"""
        for hwnd_attr in ['_highlight_hwnd', '_label_hwnd', '_hint_hwnd']:
            hwnd = getattr(self, hwnd_attr)
            if hwnd:
                try:
                    win32gui.ShowWindow(hwnd, 0)  # 先隐藏
                    win32gui.DestroyWindow(hwnd)
                except:
                    pass
                setattr(self, hwnd_attr, None)
    
    def _highlight_wnd_proc(self, hwnd, msg, wparam, lparam):
        """高亮窗口消息处理 - 影刀风格红色边框"""
        if msg == WM_PAINT:
            try:
                hdc, ps = win32gui.BeginPaint(hwnd)
                rect = win32gui.GetClientRect(hwnd)
                width = rect[2] - rect[0]
                height = rect[3] - rect[1]
                
                # 影刀风格：使用粗红色边框
                BORDER_WIDTH = 3
                HIGHLIGHT_COLOR = win32api.RGB(255, 0, 0)  # 纯红色
                FILL_COLOR = win32api.RGB(255, 200, 200)   # 淡红色填充
                
                # 创建空心画刷（透明填充）
                null_brush = win32gui.GetStockObject(NULL_BRUSH)
                old_brush = win32gui.SelectObject(hdc, null_brush)
                
                # 绘制填充效果（使用画刷）
                fill_brush = win32gui.CreateSolidBrush(FILL_COLOR)
                win32gui.FillRect(hdc, (0, 0, width, height), fill_brush)
                win32gui.DeleteObject(fill_brush)
                
                # 创建粗红色画笔
                pen = win32gui.CreatePen(PS_SOLID, BORDER_WIDTH, HIGHLIGHT_COLOR)
                old_pen = win32gui.SelectObject(hdc, pen)
                
                # 绘制外边框
                half_border = BORDER_WIDTH // 2
                win32gui.MoveToEx(hdc, half_border, half_border)
                win32gui.LineTo(hdc, width - half_border - 1, half_border)
                win32gui.LineTo(hdc, width - half_border - 1, height - half_border - 1)
                win32gui.LineTo(hdc, half_border, height - half_border - 1)
                win32gui.LineTo(hdc, half_border, half_border)
                
                # 绘制角落标记（十字效果）
                CORNER_SIZE = 12
                corner_pen = win32gui.CreatePen(PS_SOLID, 2, HIGHLIGHT_COLOR)
                win32gui.SelectObject(hdc, corner_pen)
                
                # 左上角
                win32gui.MoveToEx(hdc, 0, CORNER_SIZE)
                win32gui.LineTo(hdc, 0, 0)
                win32gui.LineTo(hdc, CORNER_SIZE, 0)
                
                # 右上角
                win32gui.MoveToEx(hdc, width - CORNER_SIZE, 0)
                win32gui.LineTo(hdc, width - 1, 0)
                win32gui.LineTo(hdc, width - 1, CORNER_SIZE)
                
                # 左下角
                win32gui.MoveToEx(hdc, 0, height - CORNER_SIZE)
                win32gui.LineTo(hdc, 0, height - 1)
                win32gui.LineTo(hdc, CORNER_SIZE, height - 1)
                
                # 右下角
                win32gui.MoveToEx(hdc, width - CORNER_SIZE, height - 1)
                win32gui.LineTo(hdc, width - 1, height - 1)
                win32gui.LineTo(hdc, width - 1, height - CORNER_SIZE)
                
                win32gui.DeleteObject(corner_pen)
                
                # 恢复原始画笔和画刷
                win32gui.SelectObject(hdc, old_pen)
                win32gui.SelectObject(hdc, old_brush)
                win32gui.DeleteObject(pen)
                
                win32gui.EndPaint(hwnd, ps)
                return 0
            except Exception as e:
                logger.debug(f"高亮绘制错误: {e}")
                pass
        
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)
    
    def _label_wnd_proc(self, hwnd, msg, wparam, lparam):
        """标签窗口消息处理"""
        if msg == WM_PAINT:
            try:
                hdc, ps = win32gui.BeginPaint(hwnd)
                rect = win32gui.GetClientRect(hwnd)
                
                # 红色背景
                brush = win32gui.CreateSolidBrush(win32api.RGB(255, 77, 79))
                win32gui.FillRect(hdc, rect, brush)
                win32gui.DeleteObject(brush)
                
                # 白色文字
                text = getattr(self, '_label_text', "元素")
                win32gui.SetTextColor(hdc, win32api.RGB(255, 255, 255))
                win32gui.SetBkMode(hdc, TRANSPARENT)
                
                # 绘制文字（带边距）
                text_rect = (rect[0] + 10, rect[1], rect[2] - 10, rect[3])
                win32gui.DrawText(hdc, text, -1, text_rect,
                    DT_LEFT | DT_VCENTER | DT_SINGLELINE)
                
                win32gui.EndPaint(hwnd, ps)
                return 0
            except:
                pass
        
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)
    
    def _hint_wnd_proc(self, hwnd, msg, wparam, lparam):
        """提示窗口消息处理"""
        if msg == WM_PAINT:
            try:
                hdc, ps = win32gui.BeginPaint(hwnd)
                rect = win32gui.GetClientRect(hwnd)
                
                # 深灰色背景
                brush = win32gui.CreateSolidBrush(win32api.RGB(45, 45, 48))
                win32gui.FillRect(hdc, rect, brush)
                win32gui.DeleteObject(brush)
                
                # 白色标题
                win32gui.SetTextColor(hdc, win32api.RGB(255, 255, 255))
                win32gui.SetBkMode(hdc, TRANSPARENT)
                
                title_rect = (rect[0] + 15, rect[1] + 10, rect[2] - 15, rect[1] + 30)
                win32gui.DrawText(hdc, "🔍 元素捕获模式", -1, title_rect,
                    DT_LEFT | DT_VCENTER | DT_SINGLELINE)
                
                # 灰色说明文字
                win32gui.SetTextColor(hdc, win32api.RGB(200, 200, 200))
                
                hint1_rect = (rect[0] + 15, rect[1] + 35, rect[2] - 15, rect[1] + 55)
                win32gui.DrawText(hdc, "Ctrl + Shift + 点击：捕获元素", -1, hint1_rect,
                    DT_LEFT | DT_VCENTER | DT_SINGLELINE)
                
                hint2_rect = (rect[0] + 15, rect[1] + 55, rect[2] - 15, rect[1] + 75)
                win32gui.DrawText(hdc, "ESC：退出捕获", -1, hint2_rect,
                    DT_LEFT | DT_VCENTER | DT_SINGLELINE)
                
                win32gui.EndPaint(hwnd, ps)
                return 0
            except:
                pass
        
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)
    
    def _capture_loop(self):
        """捕获循环 - 在单独线程中运行"""
        logger.debug("捕获循环线程启动")
        
        # 初始化COM（多线程必需）
        try:
            import pythoncom
            pythoncom.CoInitialize()
            logger.debug("COM 初始化成功")
        except Exception as e:
            logger.warning(f"COM 初始化失败: {e}")
        
        # 使用 uiautomation 的线程初始化器
        uia_init = None
        if UIA_AVAILABLE and auto:
            try:
                uia_init = auto.UIAutomationInitializerInThread()
                logger.debug("UIAutomation 线程初始化器创建成功")
            except Exception as e:
                logger.warning(f"UIAutomation 线程初始化器创建失败: {e}")
        
        last_element = None
        last_click_time = 0
        
        try:
            while not self._stop_event.is_set() and self._is_capturing:
                try:
                    # 获取鼠标位置
                    pos = win32gui.GetCursorPos()
                    x, y = pos
                    
                    # 检查按键状态
                    ctrl_down = (win32api.GetAsyncKeyState(VK_CONTROL) & 0x8000) != 0
                    shift_down = (win32api.GetAsyncKeyState(VK_SHIFT) & 0x8000) != 0
                    esc_down = (win32api.GetAsyncKeyState(VK_ESCAPE) & 0x8000) != 0
                    lbutton_down = (win32api.GetAsyncKeyState(VK_LBUTTON) & 0x8000) != 0
                    
                    # ESC 退出
                    if esc_down:
                        logger.info("用户按ESC退出捕获")
                        self.stop_capture()
                        break
                    
                    # 获取鼠标下的UIA元素
                    element = None
                    try:
                        if UIA_AVAILABLE and auto:
                            element = auto.ControlFromPoint(x, y)
                    except Exception as e:
                        logger.debug(f"获取元素失败: {e}")
                    
                    # 检查元素是否有效
                    element_valid = False
                    if element:
                        try:
                            element_valid = element.Exists(0)  # 0秒超时，快速检查
                        except:
                            pass
                    
                    if element_valid:
                        # 更新高亮
                        if element != last_element:
                            self._update_highlight(element)
                            last_element = element
                        
                        # 检查是否捕获 (Ctrl+Shift+点击)
                        current_time = time.time()
                        if ctrl_down and shift_down and lbutton_down:
                            # 防抖动
                            if current_time - last_click_time > 0.5:
                                last_click_time = current_time
                                logger.info("检测到 Ctrl+Shift+点击，捕获元素")
                                self._do_capture(element)
                                break
                    else:
                        # 隐藏高亮
                        if last_element:
                            self._hide_highlight()
                            last_element = None
                    
                    # 短暂休眠
                    time.sleep(0.03)  # ~30fps
                    
                except Exception as e:
                    logger.error(f"捕获循环错误: {e}")
                    time.sleep(0.1)
        finally:
            # 清理COM
            if uia_init:
                try:
                    del uia_init
                except:
                    pass
            try:
                import pythoncom
                pythoncom.CoUninitialize()
            except:
                pass
        
        logger.debug("捕获循环线程结束")
    
    def _update_highlight(self, element):
        """更新元素高亮 - 影刀风格"""
        try:
            # 获取元素矩形
            rect = element.BoundingRectangle
            left, top, right, bottom = rect.left, rect.top, rect.right, rect.bottom
            width = right - left
            height = bottom - top
            
            # 确保窗口有有效大小
            if width < 5 or height < 5:
                logger.debug(f"元素太小，跳过高亮: {width}x{height}")
                return
            
            # 移动并显示高亮窗口
            if self._highlight_hwnd:
                # 使用SetWindowPos更新位置和大小，并确保窗口可见
                win32gui.SetWindowPos(
                    self._highlight_hwnd,
                    HWND_TOPMOST,  # 始终在最顶层
                    left, top,
                    width, height,
                    SWP_SHOWWINDOW | SWP_NOACTIVATE
                )
                # 强制重绘窗口
                win32gui.InvalidateRect(self._highlight_hwnd, None, True)
                win32gui.UpdateWindow(self._highlight_hwnd)
                logger.debug(f"高亮窗口更新: ({left}, {top}) {width}x{height}")
            
            # 更新标签
            control_type = ""
            name = ""
            try:
                control_type = element.ControlTypeName or ""
                name = element.Name or ""
            except:
                pass
            
            # 截断名称
            if len(name) > 25:
                name = name[:22] + "..."
            
            self._label_text = f"{name} ({control_type})" if name else control_type
            
            # 计算标签位置
            label_width = min(max(len(self._label_text) * 8 + 30, 120), 350)
            label_height = 28
            label_x = left
            label_y = top - label_height - 5
            
            # 如果顶部空间不足，显示在底部
            if label_y < 0:
                label_y = bottom + 5
            
            # 确保标签不超出屏幕边界
            screen_width = win32api.GetSystemMetrics(SM_CXSCREEN)
            screen_height = win32api.GetSystemMetrics(SM_CYSCREEN)
            if label_x + label_width > screen_width:
                label_x = screen_width - label_width - 5
            if label_y + label_height > screen_height:
                label_y = top - label_height - 5
            
            if self._label_hwnd:
                win32gui.SetWindowPos(
                    self._label_hwnd,
                    HWND_TOPMOST,
                    label_x, label_y,
                    label_width, label_height,
                    SWP_SHOWWINDOW | SWP_NOACTIVATE
                )
                win32gui.InvalidateRect(self._label_hwnd, None, True)
                win32gui.UpdateWindow(self._label_hwnd)
            
        except Exception as e:
            logger.debug(f"更新高亮失败: {e}")
    
    def _hide_highlight(self):
        """隐藏高亮窗口"""
        try:
            if self._highlight_hwnd:
                # 使用SW_HIDE隐藏窗口
                win32gui.ShowWindow(self._highlight_hwnd, SW_HIDE)
                # 强制重绘以清除残影
                win32gui.InvalidateRect(self._highlight_hwnd, None, True)
            if self._label_hwnd:
                win32gui.ShowWindow(self._label_hwnd, SW_HIDE)
                win32gui.InvalidateRect(self._label_hwnd, None, True)
            logger.debug("高亮窗口已隐藏")
        except Exception as e:
            logger.debug(f"隐藏高亮失败: {e}")
    
    def _do_capture(self, element):
        """执行元素捕获"""
        try:
            element_info = self._build_element_info(element)
            self._captured_element = element_info
            
            # 显示成功提示
            self._show_success()
            
            # 调用回调
            if self._capture_callback:
                try:
                    self._capture_callback(element_info)
                except Exception as e:
                    logger.error(f"回调函数错误: {e}")
            
            logger.info(f"元素捕获成功: {element_info.name} ({element_info.control_type})")
            
        except Exception as e:
            logger.error(f"捕获元素失败: {e}")
        finally:
            # 延迟停止捕获
            threading.Timer(0.5, self.stop_capture).start()
    
    def _build_element_info(self, element) -> DesktopElementInfo:
        """构建元素信息"""
        info = DesktopElementInfo()
        
        try:
            # 基本信息
            info.name = element.Name or ""
            info.control_type = element.ControlTypeName or ""
            info.automation_id = element.AutomationId or ""
            info.class_name = element.ClassName or ""
            info.process_id = element.ProcessId or 0
            
            # 矩形
            try:
                rect = element.BoundingRectangle
                info.bounding_rectangle = {
                    'left': rect.left,
                    'top': rect.top,
                    'width': rect.width(),
                    'height': rect.height()
                }
            except:
                pass
            
            # 进程名称
            if info.process_id:
                try:
                    import psutil
                    proc = psutil.Process(info.process_id)
                    info.process_name = proc.name()
                except:
                    pass
            
            # 窗口标题
            try:
                hwnd = element.NativeWindowHandle
                if hwnd:
                    info.window_title = win32gui.GetWindowText(hwnd)
            except:
                pass
            
            # 父元素
            try:
                parent = element.GetParentControl()
                if parent:
                    info.parent_name = parent.Name or ""
            except:
                pass
            
            # 定位建议
            suggestions = []
            
            if info.name:
                suggestions.append({
                    'type': 'name',
                    'value': info.name,
                    'priority': 'high' if len(info.name) > 2 else 'medium'
                })
            
            if info.automation_id:
                suggestions.append({
                    'type': 'automation_id',
                    'value': info.automation_id,
                    'priority': 'high'
                })
            
            if info.class_name:
                suggestions.append({
                    'type': 'class_name',
                    'value': info.class_name,
                    'priority': 'medium'
                })
            
            suggestions.append({
                'type': 'control_type',
                'value': info.control_type,
                'priority': 'low'
            })
            
            info.locator_suggestions = suggestions
            
            # 构建路径
            path_parts = []
            current = element
            depth = 0
            while current and depth < 6:
                try:
                    name = current.Name or ""
                    ctype = current.ControlTypeName or ""
                    if name:
                        path_parts.append(f"{name}({ctype})")
                    elif ctype:
                        path_parts.append(ctype)
                    current = current.GetParentControl()
                    depth += 1
                except:
                    break
            
            info.path = " > ".join(reversed(path_parts))
            
        except Exception as e:
            logger.error(f"构建元素信息失败: {e}")
        
        return info
    
    def _show_success(self):
        """显示捕获成功"""
        try:
            if self._label_hwnd:
                self._label_text = "✓ 已捕获"
                
                # 改变背景为绿色
                hdc = win32gui.GetDC(self._label_hwnd)
                rect = win32gui.GetClientRect(self._label_hwnd)
                brush = win32gui.CreateSolidBrush(win32api.RGB(82, 196, 26))
                win32gui.FillRect(hdc, rect, brush)
                win32gui.DeleteObject(brush)
                win32gui.ReleaseDC(self._label_hwnd, hdc)
                
                win32gui.InvalidateRect(self._label_hwnd, None, True)
        except:
            pass
    
    def get_captured_element(self) -> Optional[DesktopElementInfo]:
        """获取捕获的元素"""
        return self._captured_element
    
    def is_capturing(self) -> bool:
        """是否正在捕获"""
        return self._is_capturing


# 全局实例
_capturer_instance: Optional[DesktopElementCapturer] = None


def get_capturer() -> DesktopElementCapturer:
    """获取捕获器实例"""
    global _capturer_instance
    if _capturer_instance is None:
        _capturer_instance = DesktopElementCapturer()
    return _capturer_instance


async def capture_desktop_element(timeout: float = 60.0) -> Optional[Dict[str, Any]]:
    """
    异步捕获桌面元素
    
    Args:
        timeout: 超时时间（秒）
        
    Returns:
        元素信息字典，失败返回None
    """
    import asyncio
    
    capturer = get_capturer()
    
    # 检查是否可用
    if not capturer.is_available():
        logger.error("桌面元素捕获不可用，请安装依赖: pip install pywin32 uiautomation")
        return None
    
    result = None
    captured_event = threading.Event()
    
    def on_capture(element_info: DesktopElementInfo):
        nonlocal result
        result = element_info.to_dict()
        captured_event.set()
    
    # 启动捕获
    if not capturer.start_capture(on_capture):
        logger.error("启动捕获失败")
        return None
    
    # 在单独的线程中等待捕获完成（不阻塞事件循环）
    loop = asyncio.get_event_loop()
    
    def wait_for_capture():
        return captured_event.wait(timeout=timeout)
    
    try:
        # 使用 run_in_executor 在线程池中等待
        captured = await asyncio.wait_for(
            loop.run_in_executor(None, wait_for_capture),
            timeout=timeout
        )
        
        if not captured:
            logger.warning("捕获超时")
            capturer.stop_capture()
            return None
        
        return result
        
    except asyncio.TimeoutError:
        logger.warning("捕获超时")
        capturer.stop_capture()
        return None
    except Exception as e:
        logger.error(f"捕获过程出错: {e}")
        capturer.stop_capture()
        return None


# 兼容性导出
DesktopCapturer = DesktopElementCapturer
