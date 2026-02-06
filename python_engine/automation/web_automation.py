# -*- coding: utf-8 -*-
"""
网页自动化模块
基于 Playwright 实现网页自动化操作
"""

import asyncio
import logging
from typing import Optional, Dict, Any, List
from playwright.async_api import async_playwright, Page, Browser, BrowserContext

logger = logging.getLogger(__name__)


class WebAutomation:
    """网页自动化控制器"""
    
    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._pages: List[Page] = []
    
    async def open_browser(self, url: str = None, browser_type: str = 'chromium',
                          headless: bool = False, **kwargs) -> Page:
        """
        打开浏览器
        
        Args:
            url: 初始URL
            browser_type: 浏览器类型 (chromium, firefox, webkit)
            headless: 是否无头模式
        """
        try:
            self._playwright = await async_playwright().start()
            
            # 选择浏览器类型
            if browser_type == 'firefox':
                browser_launcher = self._playwright.firefox
            elif browser_type == 'webkit':
                browser_launcher = self._playwright.webkit
            else:
                browser_launcher = self._playwright.chromium
            
            # 启动浏览器
            launch_options = {
                'headless': headless,
                'args': ['--disable-blink-features=AutomationControlled']
            }
            launch_options.update(kwargs)
            
            self._browser = await browser_launcher.launch(**launch_options)
            
            # 创建上下文
            context_options = {
                'viewport': {'width': 1920, 'height': 1080},
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            self._context = await self._browser.new_context(**context_options)
            
            # 创建页面
            self._page = await self._context.new_page()
            self._pages.append(self._page)
            
            # 访问URL
            if url:
                await self._page.goto(url, wait_until='networkidle')
                logger.info(f"已打开网页: {url}")
            
            return self._page
        
        except Exception as e:
            logger.error(f"打开浏览器失败: {e}")
            raise
    
    def get_page(self) -> Optional[Page]:
        """获取当前页面"""
        return self._page
    
    async def new_page(self, url: str = None) -> Page:
        """创建新页面"""
        if not self._context:
            raise RuntimeError("浏览器未启动")
        
        page = await self._context.new_page()
        self._pages.append(page)
        
        if url:
            await page.goto(url, wait_until='networkidle')
        
        self._page = page
        return page
    
    async def switch_page(self, index: int = 0):
        """切换到指定页面"""
        if 0 <= index < len(self._pages):
            self._page = self._pages[index]
        else:
            raise IndexError(f"页面索引 {index} 超出范围")
    
    async def click_element(self, selector: str, selector_type: str = 'css',
                           wait: bool = True, timeout: int = 10000):
        """
        点击元素
        
        Args:
            selector: 选择器
            selector_type: 选择器类型 (css, xpath, text, id)
            wait: 是否等待元素
            timeout: 超时时间(毫秒)
        """
        page = self._get_page()
        
        try:
            # 使用JavaScript点击，更可靠
            clicked = await page.evaluate(f'''
                (selector) => {{
                    const el = document.querySelector(selector);
                    if (el) {{
                        el.click();
                        el.dispatchEvent(new MouseEvent('click', {{ bubbles: true }}));
                        return true;
                    }}
                    return false;
                }}
            ''', selector)
            
            if not clicked:
                raise RuntimeError(f"元素未找到: {selector}")
            
            logger.info(f"点击元素: {selector}")
        
        except Exception as e:
            logger.error(f"点击元素失败 {selector}: {e}")
            raise
    
    async def type_text(self, selector: str, text: str, 
                       selector_type: str = 'css', clear: bool = True,
                       use_simulation: bool = True):
        """
        输入文本
        
        Args:
            selector: 选择器
            text: 要输入的文本
            selector_type: 选择器类型
            clear: 是否先清空输入框
            use_simulation: 是否使用模拟鼠标键盘方式（True=模拟输入，False=JS直接设置）
        """
        page = self._get_page()
        
        try:
            if use_simulation:
                # ========== 模拟鼠标键盘方式 ==========
                # 使用JavaScript获取元素位置并点击，然后键盘输入
                result = await page.evaluate('''(data) => {
                    const el = document.querySelector(data.selector);
                    if (!el) return {success: false, error: "元素未找到"};
                    
                    // 获取元素位置
                    const rect = el.getBoundingClientRect();
                    const centerX = rect.left + rect.width / 2 + window.scrollX;
                    const centerY = rect.top + rect.height / 2 + window.scrollY;
                    
                    // 聚焦元素
                    el.focus();
                    el.click();
                    
                    return {
                        success: true, 
                        x: centerX, 
                        y: centerY,
                        width: rect.width,
                        height: rect.height
                    };
                }''', {'selector': selector})
                
                if not result.get('success'):
                    raise RuntimeError(result.get('error', '未知错误'))
                
                # 使用Playwright的mouse API在元素中心点击
                await page.mouse.click(result['x'], result['y'])
                await asyncio.sleep(0.2)
                
                # 如果需要清空，先全选删除
                if clear:
                    await page.keyboard.press('Control+a')
                    await asyncio.sleep(0.1)
                    await page.keyboard.press('Delete')
                    await asyncio.sleep(0.1)
                
                # 模拟键盘输入文字（逐个字符输入，更真实）
                await page.keyboard.type(text, delay=80)  # 每个字符间隔80ms
                
                logger.info(f"[模拟输入] 输入文本到 {selector}: {text[:50]}...")
            else:
                # ========== JavaScript直接设置方式（备用）==========
                await page.evaluate(f'''
                    (data) => {{
                        const el = document.querySelector(data.selector);
                        if (el) {{
                            el.value = data.text;
                            el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                            el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                            return true;
                        }}
                        return false;
                    }}
                ''', {'selector': selector, 'text': text})
                
                logger.info(f"[JS设置] 输入文本到 {selector}: {text[:50]}...")
        
        except Exception as e:
            logger.error(f"输入文本失败 {selector}: {e}")
            raise
    
    async def click_element_simulated(self, selector: str, 
                                       selector_type: str = 'css'):
        """
        使用模拟鼠标方式点击元素
        
        Args:
            selector: 元素选择器
            selector_type: 选择器类型
        """
        page = self._get_page()
        
        try:
            # 使用JavaScript获取元素位置并点击
            result = await page.evaluate('''(data) => {
                const el = document.querySelector(data.selector);
                if (!el) return {success: false, error: "元素未找到"};
                
                // 获取元素位置
                const rect = el.getBoundingClientRect();
                const centerX = rect.left + rect.width / 2 + window.scrollX;
                const centerY = rect.top + rect.height / 2 + window.scrollY;
                
                return {
                    success: true, 
                    x: centerX, 
                    y: centerY,
                    width: rect.width,
                    height: rect.height
                };
            }''', {'selector': selector})
            
            if not result.get('success'):
                raise RuntimeError(result.get('error', '未知错误'))
            
            center_x = result['x']
            center_y = result['y']
            
            # 模拟鼠标移动并点击
            await page.mouse.move(center_x, center_y)
            await asyncio.sleep(0.1)
            await page.mouse.click(center_x, center_y)
            
            logger.info(f"[模拟点击] 点击元素: {selector} (位置: {center_x:.1f}, {center_y:.1f})")
        
        except Exception as e:
            logger.error(f"模拟点击元素失败 {selector}: {e}")
            raise
    
    async def get_element_text(self, selector: str, 
                               selector_type: str = 'css') -> str:
        """获取元素文本内容"""
        page = self._get_page()
        playwright_selector = self._convert_selector(selector, selector_type)
        
        try:
            element = await page.query_selector(playwright_selector)
            if element:
                text = await element.text_content()
                return text or ""
            return ""
        except Exception as e:
            logger.error(f"获取元素文本失败 {selector}: {e}")
            return ""
    
    async def get_attribute(self, selector: str, attribute: str,
                           selector_type: str = 'css') -> str:
        """获取元素属性值"""
        page = self._get_page()
        playwright_selector = self._convert_selector(selector, selector_type)
        
        try:
            element = await page.query_selector(playwright_selector)
            if element:
                value = await element.get_attribute(attribute)
                return value or ""
            return ""
        except Exception as e:
            logger.error(f"获取属性失败 {selector}: {e}")
            return ""
    
    async def wait_for_element(self, selector: str, 
                               selector_type: str = 'css',
                               timeout: int = 10000,
                               condition: str = 'visible'):
        """
        等待元素
        
        Args:
            selector: 选择器
            selector_type: 选择器类型
            timeout: 超时时间
            condition: 等待条件 (visible, hidden, present)
        """
        page = self._get_page()
        playwright_selector = self._convert_selector(selector, selector_type)
        
        try:
            state = 'visible' if condition == 'visible' else 'hidden'
            await page.wait_for_selector(playwright_selector, 
                                         state=state, 
                                         timeout=timeout)
        except Exception as e:
            logger.error(f"等待元素超时 {selector}: {e}")
            raise
    
    async def scroll_to_element(self, selector: str, 
                                selector_type: str = 'css'):
        """滚动到元素"""
        page = self._get_page()
        playwright_selector = self._convert_selector(selector, selector_type)
        
        try:
            await page.evaluate(f'''
                element = document.querySelector("{playwright_selector}")
                if (element) element.scrollIntoView()
            ''')
        except Exception as e:
            logger.error(f"滚动到元素失败 {selector}: {e}")
    
    async def scroll_page(self, direction: str = 'down', amount: int = 500):
        """
        滚动页面
        
        Args:
            direction: 方向 (up, down, left, right)
            amount: 滚动距离
        """
        page = self._get_page()
        
        direction_map = {
            'down': (0, amount),
            'up': (0, -amount),
            'right': (amount, 0),
            'left': (-amount, 0)
        }
        
        dx, dy = direction_map.get(direction, (0, amount))
        await page.mouse.wheel(dx, dy)
    
    async def extract_data(self, selector: str, 
                          selector_type: str = 'css',
                          extract_type: str = 'text') -> List[Dict]:
        """
        批量提取数据
        
        Args:
            selector: 列表容器选择器
            selector_type: 选择器类型
            extract_type: 提取类型 (text, html, attributes)
        """
        page = self._get_page()
        playwright_selector = self._convert_selector(selector, selector_type)
        
        try:
            elements = await page.query_selector_all(playwright_selector)
            results = []
            
            for element in elements:
                if extract_type == 'text':
                    text = await element.text_content()
                    results.append({'text': text})
                elif extract_type == 'html':
                    html = await element.inner_html()
                    results.append({'html': html})
                else:
                    results.append({'element': element})
            
            return results
        
        except Exception as e:
            logger.error(f"提取数据失败: {e}")
            return []
    
    async def take_screenshot(self, path: str = None, 
                              full_page: bool = False) -> bytes:
        """截图"""
        page = self._get_page()
        
        try:
            screenshot = await page.screenshot(path=path, full_page=full_page)
            return screenshot
        except Exception as e:
            logger.error(f"截图失败: {e}")
            raise
    
    async def execute_javascript(self, script: str) -> Any:
        """执行JavaScript代码"""
        page = self._get_page()
        
        try:
            result = await page.evaluate(script)
            return result
        except Exception as e:
            logger.error(f"执行JavaScript失败: {e}")
            raise
    
    async def set_cookie(self, name: str, value: str, **kwargs):
        """设置Cookie"""
        if self._context:
            await self._context.add_cookies([{
                'name': name,
                'value': value,
                **kwargs
            }])
    
    async def get_cookies(self) -> List[Dict]:
        """获取所有Cookie"""
        if self._context:
            return await self._context.cookies()
        return []
    
    async def close_browser(self):
        """关闭浏览器"""
        try:
            if self._browser:
                await self._browser.close()
            if self._playwright:
                await self._playwright.stop()
            
            self._browser = None
            self._context = None
            self._page = None
            self._pages = []
            
            logger.info("浏览器已关闭")
        except Exception as e:
            logger.error(f"关闭浏览器失败: {e}")
    
    def _get_page(self) -> Page:
        """获取当前页面实例"""
        if not self._page:
            raise RuntimeError("浏览器未启动")
        return self._page
    
    def _convert_selector(self, selector: str, selector_type: str) -> str:
        """转换为Playwright选择器"""
        if selector_type == 'xpath':
            return f"xpath={selector}"
        elif selector_type == 'text':
            return f"text={selector}"
        elif selector_type == 'id':
            return f"id={selector}"
        else:  # css
            return selector
    
    async def capture_element(self, timeout: float = 60.0) -> Optional[Dict[str, Any]]:
        """
        可视化捕获页面元素（类似影刀的元素捕获功能）
        
        启动后：
        - 鼠标悬停时元素会被红色边框高亮
        - 按 Ctrl + Shift + 点击 捕获元素
        - 按 ESC 退出捕获模式
        
        Args:
            timeout: 捕获超时时间（秒）
            
        Returns:
            元素信息字典，包含以下字段：
            - id: 元素ID
            - tag: 标签名
            - className: 类名
            - name: name属性
            - text: 文本内容
            - cssSelector: CSS选择器
            - cssPath: 完整CSS路径
            - xpath: XPath路径
            - attributes: 所有属性
            
        Example:
            >>> info = await web_auto.capture_element()
            >>> print(info['cssSelector'])  # 例如: '#kw'
            >>> await web_auto.click_element(info['cssSelector'])
        """
        from .element_capturer import capture_element
        
        page = self._get_page()
        result = await capture_element(page, timeout)
        
        if result:
            logger.info(f"[元素捕获] 成功捕获元素: {result.get('tag')} "
                       f"{result.get('id', '')} - {result.get('cssSelector', '')}")
        else:
            logger.info("[元素捕获] 未捕获到元素")
        
        return result
