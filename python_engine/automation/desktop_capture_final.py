#!/usr/bin/env python3
"""
最终版桌面元素捕获器
- 在主线程运行（避免UIA线程问题）
- 使用进程隔离
"""

import json
import logging
import multiprocessing
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


def capture_worker(timeout: int, result_queue):
    """捕获工作进程"""
    try:
        import win32gui, win32con, win32api
        import uiautomation as auto
    except ImportError as e:
        result_queue.put({'error': str(e)})
        return
    
    start = time.time()
    last_click = 0
    
    while time.time() - start < timeout:
        try:
            x, y = win32gui.GetCursorPos()
            
            ctrl = win32api.GetAsyncKeyState(win32con.VK_CONTROL) & 0x8000
            shift = win32api.GetAsyncKeyState(win32con.VK_SHIFT) & 0x8000
            esc = win32api.GetAsyncKeyState(win32con.VK_ESCAPE) & 0x8000
            lbtn = win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000
            
            if esc:
                result_queue.put({'cancelled': True})
                return
            
            el = auto.ControlFromPoint(x, y)
            if el and el.Exists(0):
                if ctrl and shift and lbtn:
                    if time.time() - last_click > 0.5:
                        last_click = time.time()
                        
                        # 构建元素信息
                        info = {
                            'name': el.Name or '',
                            'control_type': el.ControlTypeName or '',
                            'automation_id': el.AutomationId or '',
                            'class_name': el.ClassName or '',
                            'process_id': el.ProcessId or 0,
                            'bounding_rectangle': {
                                'left': el.BoundingRectangle.left,
                                'top': el.BoundingRectangle.top,
                                'width': el.BoundingRectangle.width(),
                                'height': el.BoundingRectangle.height()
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
                            hwnd = el.NativeWindowHandle
                            if hwnd:
                                info['window_title'] = win32gui.GetWindowText(hwnd)
                        except:
                            info['window_title'] = ''
                        
                        result_queue.put({'success': True, 'element': info})
                        return
            
            time.sleep(0.02)
        except:
            pass
    
    result_queue.put({'timeout': True})


def capture_desktop_element(timeout: int = 60) -> Optional[Dict]:
    """
    捕获桌面元素
    使用独立进程避免线程问题
    """
    # 检查依赖
    try:
        import win32gui
        import uiautomation
    except ImportError as e:
        logger.error(f"依赖缺失: {e}")
        return None
    
    logger.info("启动桌面元素捕获...")
    logger.info("请移动鼠标到目标元素，Ctrl+Shift+点击捕获")
    
    # 使用队列获取结果
    result_queue = multiprocessing.Queue()
    
    # 启动捕获进程
    process = multiprocessing.Process(
        target=capture_worker,
        args=(timeout, result_queue)
    )
    process.start()
    process.join(timeout + 5)
    
    if process.is_alive():
        process.terminate()
        process.join()
    
    # 获取结果
    if not result_queue.empty():
        result = result_queue.get()
        
        if result.get('success'):
            logger.info(f"捕获成功: {result['element'].get('name')}")
            # 添加额外字段
            element = result['element']
            element['locator_suggestions'] = [
                {'type': 'name', 'value': element.get('name', ''), 'priority': 'high'},
                {'type': 'control_type', 'value': element.get('control_type', ''), 'priority': 'low'}
            ]
            element['path'] = f"{element.get('window_title', '')} > {element.get('name', '')}({element.get('control_type', '')})"
            return element
        elif result.get('cancelled'):
            logger.info("用户取消")
        elif result.get('timeout'):
            logger.info("超时")
        elif result.get('error'):
            logger.error(f"错误: {result['error']}")
    
    return None
