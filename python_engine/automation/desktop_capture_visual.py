#!/usr/bin/env python3
"""
可视化桌面元素捕获器 - 影刀风格
- 红色边框高亮
- 元素信息标签
- 操作提示窗口

注意：此模块不使用多进程，直接在线程中运行
"""

import json
import logging
import time
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


def capture_desktop_element_visual(timeout: int = 60) -> Optional[Dict]:
    """
    可视化捕获桌面元素 - 单线程版本
    显示红色高亮边框和元素标签

    注意：此函数应该在一个独立的线程中运行，避免阻塞主事件循环
    """
    try:
        import win32gui
        import win32con
        import win32api
        # 在线程中初始化 COM
        import pythoncom
        pythoncom.CoInitialize()
        import uiautomation as auto
    except ImportError as e:
        logger.error(f"依赖缺失: {e}")
        raise ImportError(f"缺少依赖: {e}. 请安装: pip install pywin32 uiautomation")

    # Windows常量
    WS_EX_LAYERED = 0x00080000
    WS_EX_TRANSPARENT = 0x00000020
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_NOACTIVATE = 0x08000000
    WS_POPUP = 0x80000000
    SWP_SHOWWINDOW = 0x0040
    SWP_NOACTIVATE = 0x0010
    SWP_FRAMECHANGED = 0x0020
    HWND_TOPMOST = -1
    LWA_ALPHA = 0x00000002
    LWA_COLORKEY = 0x00000001

    # 当前显示的标签文本
    current_label = ["元素"]

    # ========== 高亮窗口 ==========
    def create_highlight_window():
        def highlight_proc(hwnd, msg, wparam, lparam):
            if msg == win32con.WM_PAINT:
                hdc, ps = win32gui.BeginPaint(hwnd)
                rect = win32gui.GetClientRect(hwnd)

                # 填充透明色（黑色会被颜色键透明）
                brush = win32gui.CreateSolidBrush(win32api.RGB(0, 0, 0))
                win32gui.FillRect(hdc, rect, brush)
                win32gui.DeleteObject(brush)

                # 红色边框 3px
                pen = win32gui.CreatePen(win32con.PS_SOLID, 3, win32api.RGB(255, 59, 48))
                old_pen = win32gui.SelectObject(hdc, pen)
                old_brush = win32gui.SelectObject(hdc, win32gui.GetStockObject(win32con.NULL_BRUSH))
                win32gui.Rectangle(hdc, rect[0]+1, rect[1]+1, rect[2]-2, rect[3]-2)
                win32gui.SelectObject(hdc, old_brush)
                win32gui.SelectObject(hdc, old_pen)
                win32gui.DeleteObject(pen)

                win32gui.EndPaint(hwnd, ps)
                return 0
            return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = highlight_proc
        wc.hInstance = win32api.GetModuleHandle(None)
        wc.lpszClassName = "RPA_HL_5"
        wc.hbrBackground = win32gui.GetStockObject(win32con.NULL_BRUSH)
        try:
            win32gui.RegisterClass(wc)
        except:
            pass

        hwnd = win32gui.CreateWindowEx(
            WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            "RPA_HL_5", "", WS_POPUP,
            0, 0, 100, 100, 0, 0, wc.hInstance, None
        )

        # 关键：设置颜色键，使黑色(0,0,0)变透明
        from ctypes import windll
        windll.user32.SetLayeredWindowAttributes(hwnd, win32api.RGB(0, 0, 0), 0, LWA_COLORKEY)

        return hwnd

    # ========== 标签窗口 ==========
    def create_label_window():
        def label_proc(hwnd, msg, wparam, lparam):
            if msg == win32con.WM_PAINT:
                hdc, ps = win32gui.BeginPaint(hwnd)
                rect = win32gui.GetClientRect(hwnd)

                # 背景 - 深灰色
                bg_brush = win32gui.CreateSolidBrush(win32api.RGB(50, 50, 53))
                win32gui.FillRect(hdc, rect, bg_brush)
                win32gui.DeleteObject(bg_brush)

                # 文字 - 白色
                win32gui.SetTextColor(hdc, win32api.RGB(255, 255, 255))
                win32gui.SetBkMode(hdc, win32con.TRANSPARENT)

                text = current_label[0] if current_label[0] else "元素"
                padding = 10
                win32gui.DrawText(hdc, text, -1,
                    (rect[0]+padding, rect[1]+3, rect[2]-padding, rect[3]-3),
                    win32con.DT_LEFT | win32con.DT_VCENTER | win32con.DT_SINGLELINE | win32con.DT_END_ELLIPSIS)

                win32gui.EndPaint(hwnd, ps)
                return 0
            return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = label_proc
        wc.hInstance = win32api.GetModuleHandle(None)
        wc.lpszClassName = "RPA_LB_1"
        wc.hbrBackground = win32gui.CreateSolidBrush(win32api.RGB(50, 50, 53))

        try:
            win32gui.RegisterClass(wc)
        except:
            pass

        hwnd = win32gui.CreateWindowEx(
            WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            "RPA_LB_1", "", WS_POPUP,
            0, 0, 200, 26, 0, 0, wc.hInstance, None
        )
        return hwnd

    # ========== 提示窗口 ==========
    def create_hint_window():
        def hint_proc(hwnd, msg, wparam, lparam):
            if msg == win32con.WM_PAINT:
                hdc, ps = win32gui.BeginPaint(hwnd)
                rect = win32gui.GetClientRect(hwnd)

                # 背景 - 深灰
                bg_brush = win32gui.CreateSolidBrush(win32api.RGB(45, 45, 48))
                win32gui.FillRect(hdc, rect, bg_brush)
                win32gui.DeleteObject(bg_brush)

                # 标题 - 白色
                win32gui.SetTextColor(hdc, win32api.RGB(255, 255, 255))
                win32gui.SetBkMode(hdc, win32con.TRANSPARENT)
                title_rect = (rect[0]+15, rect[1]+10, rect[2]-15, rect[1]+30)
                win32gui.DrawText(hdc, "元素捕获模式", -1, title_rect,
                    win32con.DT_LEFT | win32con.DT_VCENTER | win32con.DT_SINGLELINE)

                # 提示文字 - 浅灰
                win32gui.SetTextColor(hdc, win32api.RGB(180, 180, 180))
                hint1_rect = (rect[0]+15, rect[1]+35, rect[2]-15, rect[1]+55)
                win32gui.DrawText(hdc, "Ctrl + 单击 = 捕获", -1, hint1_rect,
                    win32con.DT_LEFT | win32con.DT_VCENTER | win32con.DT_SINGLELINE)
                hint2_rect = (rect[0]+15, rect[1]+55, rect[2]-15, rect[1]+75)
                win32gui.DrawText(hdc, "Ctrl + Shift + 单击 = 捕获悬停元素 | ESC = 退出", -1, hint2_rect,
                    win32con.DT_LEFT | win32con.DT_VCENTER | win32con.DT_SINGLELINE)

                win32gui.EndPaint(hwnd, ps)
                return 0
            return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = hint_proc
        wc.hInstance = win32api.GetModuleHandle(None)
        wc.lpszClassName = "RPA_HT_1"
        wc.hbrBackground = win32gui.CreateSolidBrush(win32api.RGB(45, 45, 48))

        try:
            win32gui.RegisterClass(wc)
        except:
            pass

        screen_width = win32api.GetSystemMetrics(0)
        hwnd = win32gui.CreateWindowEx(
            WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            "RPA_HT_1", "", WS_POPUP,
            (screen_width-300)//2, 20, 300, 90, 0, 0, wc.hInstance, None
        )
        return hwnd

    # ========== 创建窗口 ==========
    highlight_hwnd = create_highlight_window()
    label_hwnd = create_label_window()
    hint_hwnd = create_hint_window()

    # 显示提示窗口
    win32gui.ShowWindow(hint_hwnd, win32con.SW_SHOWNA)
    win32gui.SetWindowPos(hint_hwnd, HWND_TOPMOST, 0, 0, 0, 0,
        SWP_SHOWWINDOW | SWP_NOACTIVATE | 0x0001 | 0x0002)

    # ========== 捕获循环 ==========
    start = time.time()
    last_click = 0
    last_element = None
    result = None

    try:
        while time.time() - start < timeout:
            try:
                # 获取鼠标位置
                x, y = win32gui.GetCursorPos()

                # 检查按键
                ctrl = win32api.GetAsyncKeyState(win32con.VK_CONTROL) & 0x8000
                shift = win32api.GetAsyncKeyState(win32con.VK_SHIFT) & 0x8000
                esc = win32api.GetAsyncKeyState(win32con.VK_ESCAPE) & 0x8000
                lbutton = win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000

                # ESC退出
                if esc:
                    logger.info("[桌面元素捕获] 用户取消 (ESC)")
                    result = None
                    break

                # 获取元素
                element = auto.ControlFromPoint(x, y)
                valid = element and element.Exists(0)

                if valid:
                    name = element.Name or ""
                    ctype = element.ControlTypeName or ""

                    # 更新高亮和标签
                    if element != last_element:
                        rect = element.BoundingRectangle

                        # 更新高亮窗口位置
                        win32gui.SetWindowPos(highlight_hwnd, HWND_TOPMOST,
                            rect.left, rect.top, rect.width(), rect.height(),
                            SWP_SHOWWINDOW | SWP_NOACTIVATE)
                        win32gui.InvalidateRect(highlight_hwnd, None, True)
                        win32gui.UpdateWindow(highlight_hwnd)
                        # 强制刷新确保显示
                        win32gui.ShowWindow(highlight_hwnd, win32con.SW_SHOWNA)

                        # 更新标签文本和位置
                        current_label[0] = f"{name} ({ctype})" if name else ctype
                        label_width = min(max(len(current_label[0]) * 7 + 20, 80), 380)
                        label_x = rect.left
                        label_y = rect.top - 28
                        if label_y < 0:
                            label_y = rect.bottom + 4

                        win32gui.SetWindowPos(label_hwnd, HWND_TOPMOST,
                            label_x, label_y, label_width, 26,
                            SWP_SHOWWINDOW | SWP_NOACTIVATE)
                        win32gui.InvalidateRect(label_hwnd, None, True)
                        win32gui.UpdateWindow(label_hwnd)
                        # 强制刷新确保显示
                        win32gui.ShowWindow(label_hwnd, win32con.SW_SHOWNA)

                        last_element = element

                    # 检查捕获
                    # 1. Ctrl + 左键单击 = 捕获元素（普通）
                    # 2. Ctrl + Shift + 单击 = 捕获悬停元素
                    capture_triggered = False
                    capture_mode = 'normal'  # normal 或 hover

                    if ctrl and lbutton and not shift:
                        # Ctrl + 单击 = 普通捕获
                        if time.time() - last_click > 0.5:
                            capture_triggered = True
                            capture_mode = 'normal'
                            last_click = time.time()
                    elif ctrl and shift and lbutton:
                        # Ctrl + Shift + 单击 = 捕获悬停元素
                        if time.time() - last_click > 0.5:
                            capture_triggered = True
                            capture_mode = 'hover'
                            last_click = time.time()

                    if capture_triggered:
                        # 构建元素信息
                        info = {
                            'name': name,
                            'control_type': ctype,
                            'automation_id': element.AutomationId or '',
                            'class_name': element.ClassName or '',
                            'process_id': element.ProcessId or 0,
                            'capture_mode': capture_mode,
                            'bounding_rectangle': {
                                'left': element.BoundingRectangle.left,
                                'top': element.BoundingRectangle.top,
                                'width': element.BoundingRectangle.width(),
                                'height': element.BoundingRectangle.height()
                            }
                        }

                        # 获取进程名
                        try:
                            import psutil
                            info['process_name'] = psutil.Process(info['process_id']).name()
                        except:
                            info['process_name'] = ''

                        # 获取窗口标题
                        try:
                            hwnd = element.NativeWindowHandle
                            if hwnd:
                                info['window_title'] = win32gui.GetWindowText(hwnd)
                        except:
                            info['window_title'] = ''

                        # 添加定位建议
                        info['locator_suggestions'] = [
                            {'type': 'name', 'value': info['name'], 'priority': 'high'},
                            {'type': 'control_type', 'value': info['control_type'], 'priority': 'low'}
                        ]
                        info['path'] = f"{info.get('window_title', '')} > {info.get('name', '')}({info.get('control_type', '')})"

                        logger.info(f"[桌面元素捕获] 成功: {info.get('name')}")
                        result = info
                        break
                else:
                    # 隐藏高亮和标签
                    if last_element:
                        win32gui.ShowWindow(highlight_hwnd, win32con.SW_HIDE)
                        win32gui.ShowWindow(label_hwnd, win32con.SW_HIDE)
                        last_element = None

                time.sleep(0.02)

            except Exception as e:
                logger.warning(f"[桌面元素捕获] 循环中出错: {e}")
                continue

        if result is None:
            logger.info("[桌面元素捕获] 超时")

    finally:
        # 清理窗口
        for hwnd in [highlight_hwnd, label_hwnd, hint_hwnd]:
            if hwnd:
                try:
                    win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
                    win32gui.DestroyWindow(hwnd)
                except:
                    pass
        # 释放 COM
        try:
            pythoncom.CoUninitialize()
        except:
            pass

    return result


# 为了向后兼容，保留旧函数名
capture_with_visual = capture_desktop_element_visual
