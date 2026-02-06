# -*- coding: utf-8 -*-
"""
HTTP服务器
提供REST API接口
"""

import json
import logging
import time
from typing import Dict, Any
from aiohttp import web

logger = logging.getLogger(__name__)


class HTTPServer:
    """HTTP服务器"""
    
    def __init__(self, engine, host: str = 'localhost', port: int = 8080):
        self.engine = engine
        self.host = host
        self.port = port
        self.app = web.Application()
        self.runner = None
        
        # 注册路由
        self._setup_routes()
    
    def _setup_routes(self):
        """设置路由"""
        self.app.router.add_get('/', self._index)
        self.app.router.add_get('/api/status', self._get_status)
        self.app.router.add_post('/api/flow/execute', self._execute_flow)
        self.app.router.add_post('/api/flow/stop', self._stop_flow)
        self.app.router.add_post('/api/flow/pause', self._pause_flow)
        self.app.router.add_post('/api/flow/resume', self._resume_flow)
        self.app.router.add_get('/api/flow/{flow_id}/status', self._get_flow_status)
        self.app.router.add_get('/api/commands', self._get_commands)
        self.app.router.add_post('/api/element/capture', self._capture_element)
        self.app.router.add_post('/api/desktop/element/capture', self._capture_desktop_element)
        self.app.router.add_post('/api/desktop/element/capture/stop', self._stop_capture_desktop_element)
        self.app.router.add_post('/api/desktop/element/validate', self._validate_desktop_element)
        self.app.router.add_post('/api/desktop/element/repair', self._repair_desktop_element)
        self.app.router.add_post('/api/desktop/element/highlight', self._highlight_desktop_element)
        self.app.router.add_get('/api/screenshot', self._take_screenshot)
        
        # AI增强元素捕获API
        self.app.router.add_post('/api/element/ai/locators', self._generate_ai_locators)
        self.app.router.add_post('/api/element/ai/stability', self._evaluate_element_stability)
        self.app.router.add_post('/api/element/ai/similar', self._detect_similar_elements)
        self.app.router.add_post('/api/element/ai/anchor/recommend', self._recommend_anchors)
        self.app.router.add_post('/api/element/ai/anchor/analyze', self._analyze_anchor_necessity)
        
        # CORS设置
        self.app.middlewares.append(self._cors_middleware)
    
    @web.middleware
    async def _cors_middleware(self, request, handler):
        """CORS中间件"""
        if request.method == 'OPTIONS':
            response = web.Response()
        else:
            response = await handler(request)
        
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        
        return response
    
    async def start(self):
        """启动HTTP服务器"""
        logger.info(f"启动HTTP服务器: http://{self.host}:{self.port}")
        
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        
        site = web.TCPSite(self.runner, self.host, self.port)
        await site.start()
    
    async def stop(self):
        """停止HTTP服务器"""
        if self.runner:
            await self.runner.cleanup()
            logger.info("HTTP服务器已停止")
    
    def _json_response(self, data: Dict, status: int = 200) -> web.Response:
        """创建JSON响应"""
        return web.Response(
            text=json.dumps(data, ensure_ascii=False),
            status=status,
            content_type='application/json'
        )
    
    # ==================== 路由处理器 ====================
    
    async def _index(self, request: web.Request) -> web.Response:
        """首页"""
        return self._json_response({
            'name': 'RPA执行引擎',
            'version': '1.0.0',
            'status': 'running'
        })
    
    async def _get_status(self, request: web.Request) -> web.Response:
        """获取服务器状态"""
        return self._json_response({
            'status': 'running',
            'active_flows': len(self.engine.contexts),
            'commands_available': len(self.engine.command_registry.list_commands())
        })
    
    async def _execute_flow(self, request: web.Request) -> web.Response:
        """执行流程"""
        try:
            data = await request.json()
            flow_data = data.get('flow')
            flow_id = data.get('flowId')
            element_library = data.get('elementLibrary', [])
            
            if not flow_data:
                return self._json_response({'error': 'Flow data is required'}, 400)
            
            # 异步执行，传递元素库
            import asyncio
            asyncio.create_task(self.engine.execute_flow(flow_data, flow_id, element_library))
            
            return self._json_response({
                'success': True,
                'flowId': flow_id,
                'message': 'Flow execution started'
            })
        
        except Exception as e:
            logger.error(f"执行流程失败: {e}")
            return self._json_response({'error': str(e)}, 500)
    
    async def _stop_flow(self, request: web.Request) -> web.Response:
        """停止流程"""
        self.engine.stop()
        return self._json_response({'success': True, 'message': 'Flow stopped'})
    
    async def _pause_flow(self, request: web.Request) -> web.Response:
        """暂停流程"""
        self.engine.pause()
        return self._json_response({'success': True, 'message': 'Flow paused'})
    
    async def _resume_flow(self, request: web.Request) -> web.Response:
        """恢复流程"""
        self.engine.resume()
        return self._json_response({'success': True, 'message': 'Flow resumed'})
    
    async def _get_flow_status(self, request: web.Request) -> web.Response:
        """获取流程状态"""
        flow_id = request.match_info.get('flow_id')
        context = self.engine.get_context(flow_id)
        
        if not context:
            return self._json_response({'error': 'Flow not found'}, 404)
        
        return self._json_response({
            'flowId': flow_id,
            'status': context.status.value,
            'currentNodeId': context.current_node_id,
            'variables': context.variables.get_all_values(),
            'startTime': context.start_time,
            'endTime': context.end_time,
            'error': context.error_message
        })
    
    async def _get_commands(self, request: web.Request) -> web.Response:
        """获取可用命令列表"""
        commands = self.engine.command_registry.list_commands()
        return self._json_response({
            'commands': [
                {
                    'name': cmd.name,
                    'description': cmd.description
                }
                for cmd in commands
            ]
        })
    
    async def _capture_element(self, request: web.Request) -> web.Response:
        """
        捕获网页元素
        
        请求体:
        {
            "url": "https://www.baidu.com",  // 可选，要打开的URL
            "timeout": 60                     // 可选，超时时间（秒）
        }
        
        响应:
        {
            "success": true,
            "element": {
                "tag": "input",
                "id": "kw",
                "className": "...",
                "cssSelector": "#kw",
                "xpath": "...",
                "attributes": {...}
            }
        }
        """
        import asyncio
        
        try:
            data = await request.json()
            url = data.get('url', 'https://www.baidu.com')
            timeout = data.get('timeout', 60)
            
            logger.info(f"[元素捕获] 开始捕获，URL: {url}")
            
            # 获取或创建web自动化实例
            if not hasattr(self.engine, 'web_auto'):
                from automation.web_automation import WebAutomation
                self.engine.web_auto = WebAutomation()
            
            web_auto = self.engine.web_auto
            
            # 检查是否已有浏览器打开
            if not web_auto._browser:
                logger.info("[元素捕获] 启动浏览器...")
                await web_auto.open_browser(url=url, headless=False)
                await asyncio.sleep(2)  # 等待页面加载
            else:
                # 已有浏览器，导航到指定URL
                if url and web_auto._page:
                    logger.info(f"[元素捕获] 导航到: {url}")
                    await web_auto._page.goto(url)
                    await asyncio.sleep(2)
            
            # 确保浏览器窗口在最前面（通过JavaScript）
            if web_auto._page:
                await web_auto._page.evaluate('''() => {
                    // 尝试将窗口置于最前
                    window.focus();
                    document.title = '🔴 元素捕获模式 - ' + document.title;
                }''')
            
            logger.info("[元素捕获] 浏览器已就绪，等待用户选择元素...")
            
            # 启动元素捕获
            element_info = await web_auto.capture_element(timeout=timeout)
            
            if element_info:
                logger.info(f"[元素捕获] 成功: {element_info.get('cssSelector')}")
                return self._json_response({
                    'success': True,
                    'element': element_info,
                    'message': '元素捕获成功'
                })
            else:
                logger.info("[元素捕获] 用户取消或超时")
                return self._json_response({
                    'success': False,
                    'error': '用户取消捕获或操作超时',
                    'element': None
                })
        
        except Exception as e:
            logger.error(f"[元素捕获] 出错: {e}")
            import traceback
            traceback.print_exc()
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _capture_desktop_element(self, request: web.Request) -> web.Response:
        """
        捕获Windows桌面程序元素 - 修复版（使用线程池替代多进程）
        """
        import asyncio
        import base64
        import io
        from concurrent.futures import ThreadPoolExecutor

        try:
            data = await request.json() if request.can_read_body else {}
            timeout = data.get('timeout', 60)
            capture_screenshot = data.get('capture_screenshot', False)

            logger.info("[桌面元素捕获] 启动捕获模式")

            # 导入可视化捕获器
            from automation.desktop_capture_visual import capture_desktop_element_visual

            # 使用线程池运行捕获（替代多进程，避免在异步环境中使用 multiprocessing 的问题）
            logger.info("[桌面元素捕获] 开始可视化捕获...")
            logger.info("[桌面元素捕获] 请移动鼠标到目标元素，Ctrl+Shift+点击")

            # 创建线程池执行器
            loop = asyncio.get_event_loop()
            with ThreadPoolExecutor(max_workers=1) as executor:
                try:
                    # 在线程池中运行捕获，设置超时
                    element_info = await asyncio.wait_for(
                        loop.run_in_executor(executor, capture_desktop_element_visual, timeout),
                        timeout=timeout + 10  # 额外 10 秒缓冲
                    )
                except asyncio.TimeoutError:
                    logger.warning("[桌面元素捕获] 捕获超时")
                    return self._json_response({
                        'success': False,
                        'error': '捕获操作超时',
                        'element': None
                    })

            if element_info:
                logger.info(f"[桌面元素捕获] 成功: {element_info.get('name')}")

                # 如果需要截图，捕获元素周围的区域
                screenshot_base64 = None
                if capture_screenshot:
                    try:
                        from PIL import Image
                        import pyautogui

                        rect = element_info.get('bounding_rectangle', {})
                        if rect:
                            # 捕获元素周围区域（包含上下文）
                            left = max(0, rect.get('left', 0) - 50)
                            top = max(0, rect.get('top', 0) - 50)
                            width = rect.get('width', 0) + 100
                            height = rect.get('height', 0) + 100

                            screenshot = pyautogui.screenshot(region=(left, top, width, height))

                            # 转换为 base64
                            buffer = io.BytesIO()
                            screenshot.save(buffer, format='PNG')
                            screenshot_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
                            logger.info("[桌面元素捕获] 截图已生成")
                    except Exception as e:
                        logger.warning(f"[桌面元素捕获] 截图生成失败: {e}")

                response_data = {
                    'success': True,
                    'element': element_info,
                    'type': 'desktop',
                    'message': '桌面元素捕获成功'
                }

                if screenshot_base64:
                    response_data['screenshot'] = f'data:image/png;base64,{screenshot_base64}'

                return self._json_response(response_data)
            else:
                logger.info("[桌面元素捕获] 用户取消或超时")
                return self._json_response({
                    'success': False,
                    'error': '用户取消捕获或操作超时',
                    'element': None
                })

        except ImportError as e:
            logger.error(f"[桌面元素捕获] 依赖缺失: {e}")
            return self._json_response({
                'success': False,
                'error': f'缺少必要的依赖: {str(e)}。请安装: pip install pywin32 uiautomation psutil Pillow pyautogui',
                'message': '依赖缺失'
            }, 500)

        except Exception as e:
            logger.error(f"[桌面元素捕获] 出错: {e}")
            import traceback
            traceback.print_exc()
            return self._json_response({
                'success': False,
                'error': str(e),
                'message': '桌面元素捕获失败'
            }, 500)
    
    async def _stop_capture_desktop_element(self, request: web.Request) -> web.Response:
        """
        停止桌面元素捕获
        
        响应:
        {
            "success": true,
            "message": "捕获已停止"
        }
        """
        try:
            from automation.desktop_element_capturer import get_desktop_capturer
            
            capturer = get_desktop_capturer()
            capturer.stop_capture()
            
            return self._json_response({
                'success': True,
                'message': '捕获已停止'
            })
        
        except Exception as e:
            logger.error(f"[停止桌面捕获] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _validate_desktop_element(self, request: web.Request) -> web.Response:
        """
        校验桌面元素是否可以定位（带红框高亮）
        
        请求:
        {
            "element": {
                "name": "播放",
                "control_type": "Button",
                "automation_id": "",
                "class_name": "",
                "process_name": "QQMusic.exe"
            },
            "highlight": true,  // 是否显示红框高亮
            "highlight_duration": 3,  // 高亮持续时间（秒）
            "highlight_flash": 3  // 闪烁次数
        }
        
        响应:
        {
            "success": true,
            "found": true,
            "message": "元素定位成功",
            "highlighted": true  // 是否成功高亮
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            element_data = data.get('element', {})
            highlight = data.get('highlight', True)  # 默认开启高亮
            highlight_duration = data.get('highlight_duration', 3)
            highlight_flash = data.get('highlight_flash', 3)
            
            if not element_data:
                return self._json_response({
                    'success': False,
                    'found': False,
                    'error': '缺少元素数据'
                }, 400)
            
            # 尝试查找元素
            try:
                import uiautomation as auto
                
                # 构建查找条件
                name = element_data.get('name', '')
                control_type = element_data.get('control_type', '')
                automation_id = element_data.get('automation_id', '')
                
                # 尝试查找
                found = False
                found_element = None
                
                def search_control(control, depth=0):
                    nonlocal found, found_element
                    if depth > 5 or found:
                        return
                    
                    # 检查名称匹配
                    if name and control.Name and name in control.Name:
                        found = True
                        found_element = control
                        return
                    
                    # 检查 AutomationId
                    if automation_id and control.AutomationId == automation_id:
                        found = True
                        found_element = control
                        return
                    
                    # 递归查找
                    for child in control.GetChildren():
                        search_control(child, depth + 1)
                
                search_control(auto.GetRootControl())
                
                highlighted = False
                
                if found and found_element and found_element.Exists():
                    # 如果找到元素且需要高亮，则显示红框
                    if highlight:
                        try:
                            highlighted = await self.engine.desktop_auto.highlight_element(
                                element_data,
                                duration=highlight_duration,
                                flash_count=highlight_flash
                            )
                            logger.info(f"[元素校验] 高亮显示: {name}, 结果: {highlighted}")
                        except Exception as e:
                            logger.warning(f"[元素校验] 高亮失败: {e}")
                    
                    return self._json_response({
                        'success': True,
                        'found': True,
                        'message': '元素校验成功，可以正确定位',
                        'highlighted': highlighted,
                        'element': {
                            'name': found_element.Name,
                            'control_type': found_element.ControlTypeName,
                        }
                    })
                else:
                    return self._json_response({
                        'success': True,
                        'found': False,
                        'highlighted': False,
                        'message': '元素校验失败，无法定位到该元素'
                    })
                    
            except Exception as e:
                logger.error(f"[元素校验] 查找失败: {e}")
                return self._json_response({
                    'success': False,
                    'found': False,
                    'error': f'查找过程出错: {str(e)}'
                }, 500)
        
        except Exception as e:
            logger.error(f"[元素校验] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _repair_desktop_element(self, request: web.Request) -> web.Response:
        """
        AI修复元素 - 当元素无法定位时，尝试找到更稳定的属性
        
        请求:
        {
            "element": {
                "name": "播放",
                "selector": "播放",
                "attributes": { ... }
            }
        }
        
        响应:
        {
            "success": true,
            "element": { ...修复后的元素... }
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            element_data = data.get('element', {})
            
            if not element_data:
                return self._json_response({
                    'success': False,
                    'error': '缺少元素数据'
                }, 400)
            
            # 尝试通过多种方式找到更稳定的属性
            try:
                import uiautomation as auto
                
                original_name = element_data.get('selector', '')
                control_type = element_data.get('tagName', '')
                
                # 查找相似元素
                candidates = []
                
                def find_similar_controls(control, depth=0):
                    if depth > 5:
                        return
                    
                    # 检查是否相似（名称包含关系或相同控件类型）
                    is_similar = False
                    if control.ControlTypeName == control_type:
                        is_similar = True
                    if original_name and control.Name and original_name in control.Name:
                        is_similar = True
                    
                    if is_similar:
                        # 收集该控件的所有属性
                        attrs = {
                            'name': control.Name,
                            'control_type': control.ControlTypeName,
                            'automation_id': control.AutomationId,
                            'class_name': control.ClassName,
                            'bounding_rectangle': {
                                'left': control.BoundingRectangle.left,
                                'top': control.BoundingRectangle.top,
                                'right': control.BoundingRectangle.right,
                                'bottom': control.BoundingRectangle.bottom,
                            } if control.BoundingRectangle else None
                        }
                        candidates.append(attrs)
                    
                    # 递归查找
                    for child in control.GetChildren():
                        find_similar_controls(child, depth + 1)
                
                find_similar_controls(auto.GetRootControl())
                
                if candidates:
                    # 选择最稳定的属性（优先有AutomationId的）
                    best = None
                    for c in candidates:
                        if c.get('automation_id'):
                            best = c
                            break
                    if not best:
                        best = candidates[0]
                    
                    # 构建修复后的元素
                    repaired_element = {
                        **element_data,
                        'selector': best['name'] or original_name,
                        'tagName': best['control_type'],
                        'attributes': {
                            **element_data.get('attributes', {}),
                            'controlType': best['control_type'],
                            'automationId': best['automation_id'],
                            'className': best['class_name'],
                            'repaired': True,
                            'repairTime': int(time.time()),
                        }
                    }
                    
                    if best.get('bounding_rectangle'):
                        repaired_element['boundingRectangle'] = best['bounding_rectangle']
                    
                    return self._json_response({
                        'success': True,
                        'element': repaired_element,
                        'message': '元素修复成功，已生成更稳定的属性'
                    })
                else:
                    return self._json_response({
                        'success': False,
                        'error': '未找到相似的控件，建议重新捕获'
                    })
                    
            except Exception as e:
                logger.error(f"[元素修复] 查找失败: {e}")
                return self._json_response({
                    'success': False,
                    'error': f'修复过程出错: {str(e)}'
                }, 500)
        
        except Exception as e:
            logger.error(f"[元素修复] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _highlight_desktop_element(self, request: web.Request) -> web.Response:
        """
        在屏幕上高亮显示元素（红框闪烁）
        
        请求:
        {
            "element": {
                "name": "播放",
                "control_type": "Button",
                "automation_id": "",
                "class_name": "",
                "process_name": "QQMusic.exe"
            },
            "duration": 3,  // 高亮持续时间（秒）
            "flash_count": 3  // 闪烁次数
        }
        
        响应:
        {
            "success": true,
            "highlighted": true,
            "message": "元素高亮成功"
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            element_data = data.get('element', {})
            duration = data.get('duration', 3)
            flash_count = data.get('flash_count', 3)
            
            if not element_data:
                return self._json_response({
                    'success': False,
                    'error': '缺少元素数据'
                }, 400)
            
            # 调用高亮功能
            highlighted = await self.engine.desktop_auto.highlight_element(
                element_data,
                duration=duration,
                flash_count=flash_count
            )
            
            if highlighted:
                return self._json_response({
                    'success': True,
                    'highlighted': True,
                    'message': f'元素高亮成功，闪烁{flash_count}次，持续{duration}秒'
                })
            else:
                return self._json_response({
                    'success': True,
                    'highlighted': False,
                    'message': '未能找到元素进行高亮'
                })
        
        except Exception as e:
            logger.error(f"[元素高亮] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _take_screenshot(self, request: web.Request) -> web.Response:
        """截图"""
        try:
            import pyautogui
            from io import BytesIO
            
            screenshot = pyautogui.screenshot()
            img_buffer = BytesIO()
            screenshot.save(img_buffer, format='PNG')
            img_buffer.seek(0)
            
            return web.Response(
                body=img_buffer.read(),
                content_type='image/png'
            )
        
        except Exception as e:
            return self._json_response({'error': str(e)}, 500)
    
    # ==================== AI增强元素捕获API ====================
    
    async def _generate_ai_locators(self, request: web.Request) -> web.Response:
        """
        AI智能生成元素定位器建议
        
        请求:
        {
            "element": {
                "control_type": "Button",
                "automation_id": "btnLogin",
                "name": "登录",
                "class_name": "WindowsForms10.Button",
                "path_depth": 4,
                "sibling_count": 3
            }
        }
        
        响应:
        {
            "success": true,
            "locators": [
                {
                    "rank": 1,
                    "type": "automation_id",
                    "strategy": "精确AutomationID",
                    "value": "btnLogin",
                    "stability_score": 0.95,
                    "recommendation": "⭐⭐⭐ 极稳定 - 推荐使用"
                },
                ...
            ],
            "recommended": { ...最佳定位器... }
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            element_data = data.get('element', {})
            
            if not element_data:
                return self._json_response({
                    'success': False,
                    'error': '缺少元素数据'
                }, 400)
            
            # 导入AI定位器引擎
            from automation.ai_locator_engine import generate_smart_locators, recommend_best_locator
            
            # 生成智能定位器建议
            locators = generate_smart_locators(element_data)
            recommended = recommend_best_locator(element_data)
            
            return self._json_response({
                'success': True,
                'locators': locators,
                'recommended': recommended,
                'message': f'成功生成 {len(locators)} 个定位器建议'
            })
        
        except Exception as e:
            logger.error(f"[AI定位器生成] 出错: {e}")
            import traceback
            traceback.print_exc()
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _evaluate_element_stability(self, request: web.Request) -> web.Response:
        """
        评估元素稳定性
        
        请求:
        {
            "element": { ...元素数据... },
            "strategy": "automation_id"  // 可选，当前使用的定位策略
        }
        
        响应:
        {
            "success": true,
            "report": {
                "overall_score": 0.85,
                "level": "good",
                "level_text": "⭐⭐ 很稳定",
                "risk_factors": [...],
                "recommendations": [...],
                "attribute_stability": {...}
            }
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            element_data = data.get('element', {})
            strategy = data.get('strategy')
            
            if not element_data:
                return self._json_response({
                    'success': False,
                    'error': '缺少元素数据'
                }, 400)
            
            # 导入稳定性评估器
            from automation.stability_evaluator import evaluate_element_stability
            
            report = evaluate_element_stability(element_data, strategy)
            
            return self._json_response({
                'success': True,
                'report': report
            })
        
        except Exception as e:
            logger.error(f"[稳定性评估] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _detect_similar_elements(self, request: web.Request) -> web.Response:
        """
        检测相似元素
        
        请求:
        {
            "samples": [
                { ...元素1... },
                { ...元素2... }
            ],
            "candidates": [ ...可选，候选元素列表... ]
        }
        
        响应:
        {
            "success": true,
            "common_features": { ...共同特征... },
            "generic_rule": { ...通用规则... },
            "similar_elements": [ ...匹配的元素... ]
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            samples = data.get('samples', [])
            candidates = data.get('candidates')
            
            if len(samples) < 2:
                return self._json_response({
                    'success': False,
                    'error': '需要至少2个样本元素'
                }, 400)
            
            # 导入相似元素检测器
            from automation.similar_element_detector import detect_similar_elements
            
            result = detect_similar_elements(samples, candidates)
            
            return self._json_response(result)
        
        except Exception as e:
            logger.error(f"[相似元素检测] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _recommend_anchors(self, request: web.Request) -> web.Response:
        """
        推荐锚点元素
        
        请求:
        {
            "target": { ...目标元素... },
            "candidates": [ ...候选锚点列表... ],
            "max_anchors": 3
        }
        
        响应:
        {
            "success": true,
            "anchors": [
                {
                    "element": { ...锚点信息... },
                    "stability_score": 0.9,
                    "relative_position": "left",
                    "distance": 50.5,
                    "confidence": 0.85
                }
            ],
            "suggestion": "建议使用锚点定位"
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            target = data.get('target', {})
            candidates = data.get('candidates', [])
            max_anchors = data.get('max_anchors', 3)
            
            if not target:
                return self._json_response({
                    'success': False,
                    'error': '缺少目标元素'
                }, 400)
            
            # 导入锚点定位器
            from automation.anchor_locator import recommend_anchors_for_element
            
            anchors = recommend_anchors_for_element(target, candidates)
            
            return self._json_response({
                'success': True,
                'anchors': anchors[:max_anchors],
                'count': len(anchors),
                'message': f'推荐 {len(anchors[:max_anchors])} 个锚点'
            })
        
        except Exception as e:
            logger.error(f"[锚点推荐] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
    
    async def _analyze_anchor_necessity(self, request: web.Request) -> web.Response:
        """
        分析是否需要锚点辅助定位
        
        请求:
        {
            "element": { ...元素数据... }
        }
        
        响应:
        {
            "success": true,
            "needs_anchor": true,
            "recommendation_score": 0.75,
            "priority": "high",
            "reasons": [...],
            "suggestion": "建议使用锚点定位"
        }
        """
        try:
            data = await request.json() if request.can_read_body else {}
            element_data = data.get('element', {})
            
            if not element_data:
                return self._json_response({
                    'success': False,
                    'error': '缺少元素数据'
                }, 400)
            
            # 导入锚点定位器
            from automation.anchor_locator import analyze_anchor_necessity
            
            result = analyze_anchor_necessity(element_data)
            
            return self._json_response({
                'success': True,
                **result
            })
        
        except Exception as e:
            logger.error(f"[锚点必要性分析] 出错: {e}")
            return self._json_response({
                'success': False,
                'error': str(e)
            }, 500)
