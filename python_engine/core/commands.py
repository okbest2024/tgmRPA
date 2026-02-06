# -*- coding: utf-8 -*-
"""
RPA 命令系统
定义和实现各类自动化命令
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass

from core.variables import VariableManager

logger = logging.getLogger(__name__)


@dataclass
class CommandContext:
    """命令执行上下文"""
    variables: VariableManager
    web_auto: Any  # WebAutomation实例
    desktop_auto: Any  # DesktopAutomation实例
    mk_controller: Any  # MouseKeyboardController实例
    flow_id: str
    element_library: List[Dict] = None  # 元素库
    
    def __post_init__(self):
        if self.element_library is None:
            self.element_library = []


class Command(ABC):
    """命令基类"""
    
    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
    
    @abstractmethod
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        """执行命令"""
        pass


class CommandRegistry:
    """命令注册表"""
    
    def __init__(self):
        self._commands: Dict[str, Command] = {}
    
    def register(self, command: Command):
        """注册命令"""
        self._commands[command.name] = command
        logger.debug(f"注册命令: {command.name}")
    
    def get_command(self, name: str) -> Optional[Command]:
        """获取命令"""
        return self._commands.get(name)
    
    def list_commands(self) -> List[Command]:
        """列出所有命令"""
        return list(self._commands.values())
    
    def unregister(self, name: str) -> bool:
        """注销命令"""
        if name in self._commands:
            del self._commands[name]
            return True
        return False


# ==================== 网页自动化命令 ====================

class WebOpenCommand(Command):
    """打开网页命令"""
    
    def __init__(self, web_auto):
        super().__init__("web.open", "打开浏览器并访问网页")
        self.web_auto = web_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        url = params.get('url', '')
        browser = params.get('browser', 'chromium')
        headless = params.get('headless', False)
        
        await self.web_auto.open_browser(url, browser, headless)
        
        # 保存网页对象到变量
        page = self.web_auto.get_page()
        context.variables.set(params.get('outputVar', 'web_page'), page, 'object')


class WebClickCommand(Command):
    """网页点击命令"""
    
    def __init__(self, web_auto):
        super().__init__("web.click", "点击网页元素")
        self.web_auto = web_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        selector = params.get('selector', '')
        selector_type = params.get('selectorType', 'css')
        
        await self.web_auto.click_element(selector, selector_type)


class WebTypeCommand(Command):
    """网页输入命令"""
    
    def __init__(self, web_auto):
        super().__init__("web.type", "在网页输入框中输入文本")
        self.web_auto = web_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        selector = params.get('selector', '')
        text = params.get('text', '')
        selector_type = params.get('selectorType', 'css')
        clear_first = params.get('clear', True)
        
        await self.web_auto.type_text(selector, text, selector_type, clear_first)


class WebGetTextCommand(Command):
    """获取网页文本命令"""
    
    def __init__(self, web_auto):
        super().__init__("web.getText", "获取网页元素文本")
        self.web_auto = web_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        selector = params.get('selector', '')
        selector_type = params.get('selectorType', 'css')
        output_var = params.get('outputVar', 'text_result')
        
        text = await self.web_auto.get_element_text(selector, selector_type)
        context.variables.set(output_var, text, 'string')


class WebGetAttributeCommand(Command):
    """获取网页属性命令"""
    
    def __init__(self, web_auto):
        super().__init__("web.getAttribute", "获取网页元素属性")
        self.web_auto = web_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        selector = params.get('selector', '')
        attribute = params.get('attribute', 'href')
        selector_type = params.get('selectorType', 'css')
        output_var = params.get('outputVar', 'attr_result')
        
        value = await self.web_auto.get_attribute(selector, attribute, selector_type)
        context.variables.set(output_var, value, 'string')


class WebWaitCommand(Command):
    """等待元素命令"""
    
    def __init__(self, web_auto):
        super().__init__("web.wait", "等待网页元素出现")
        self.web_auto = web_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        selector = params.get('selector', '')
        selector_type = params.get('selectorType', 'css')
        timeout = params.get('timeout', 10000)
        condition = params.get('condition', 'visible')  # visible, hidden, present
        
        await self.web_auto.wait_for_element(selector, selector_type, timeout, condition)


class WebCloseCommand(Command):
    """关闭浏览器命令"""
    
    def __init__(self, web_auto):
        super().__init__("web.close", "关闭浏览器")
        self.web_auto = web_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        await self.web_auto.close_browser()


# ==================== 桌面自动化命令 ====================

class DesktopClickCommand(Command):
    """桌面点击命令 - 影刀风格"""
    
    def __init__(self, desktop_auto, mk_controller, element_library=None):
        super().__init__("desktop.click", "点击桌面应用元素")
        self.desktop_auto = desktop_auto
        self.mk_controller = mk_controller
        self.element_library = element_library or {}
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        # 获取参数（使用新的影刀风格参数名）
        element_id = params.get('element_id', '')
        window_obj = params.get('window_obj', 'auto')
        simulate_human = params.get('simulate_human', True)
        show_mouse_track = params.get('show_mouse_track', False)
        click_method = params.get('click_method', 'single')  # single, double
        mouse_button = params.get('mouse_button', 'left')  # left, right, middle
        modifier_key = params.get('modifier_key', 'none')  # none, alt, ctrl, shift, win
        click_position = params.get('click_position', 'center')  # center, random, custom
        wait_timeout = params.get('wait_timeout', 10)
        delay_after = params.get('delay_after', 0)
        
        logger.info(f"DesktopClickCommand 开始执行，element_id: {element_id}")
        logger.info(f"上下文 element_library 数量: {len(context.element_library) if context.element_library else 0}")
        
        # 从元素库查找元素信息
        element_info = None
        element_name = element_id
        
        # 尝试从上下文的 element_library 获取
        if context.element_library:
            logger.info(f"在 element_library 中查找 ID: {element_id}")
            for el in context.element_library:
                logger.info(f"  检查元素: {el.get('id')} == {element_id}")
                if el.get('id') == element_id:
                    element_info = el
                    break
        
        # 如果找到元素信息，使用元素的多个属性来精确定位
        element_attrs = {}
        if element_info:
            element_name = element_info.get('name', '').split('(')[0]  # 去掉 (ButtonControl) 后缀
            element_attrs = element_info.get('attributes', {})
            control_type = element_attrs.get('controlType', '')
            automation_id = element_attrs.get('automationId', '')
            class_name = element_attrs.get('className', '')
            process_name = element_attrs.get('processName', '')
            
            logger.info(f"从元素库找到元素: {element_name}")
            logger.info(f"  控件类型: {control_type}")
            logger.info(f"  AutomationId: {automation_id}")
            logger.info(f"  类名: {class_name}")
            logger.info(f"  进程名: {process_name}")
        else:
            logger.warning(f"未在元素库中找到元素: {element_id}")
            # 尝试从变量获取
            if element_id and context.variables.exists(element_id):
                element_data = context.variables.get(element_id)
                if isinstance(element_data, dict):
                    element_name = element_data.get('name', element_id)
                    element_attrs = element_data.get('attributes', {})
            logger.info(f"使用元素ID作为名称: {element_name}")
        
        # 构建窗口对象参数
        window_obj_param = None if window_obj == 'auto' else window_obj
        
        # 执行点击
        try:
            logger.info(f"准备点击元素: {element_name}, 窗口: {window_obj_param}")
            
            # 获取元素的额外属性用于精确定位
            automation_id = element_attrs.get('automationId', '')
            class_name = element_attrs.get('className', '')
            control_type = element_attrs.get('controlType', '')
            
            # 根据点击方式执行不同操作
            if click_method == 'double':
                # 双击
                result = await self.desktop_auto.double_click_element(
                    element_name=element_name,
                    window_obj=window_obj_param,
                    wait_time=0
                )
            else:
                # 单击 - 使用更精确的定位
                result = await self.desktop_auto.click_element(
                    element_name=element_name,
                    element_automation_id=automation_id,
                    element_class=class_name,
                    window_obj=window_obj_param,
                    click_type='simulate' if simulate_human else 'invoke',
                    wait_time=0
                )
            
            if not result:
                raise Exception(f"点击元素失败: {element_name}")
            
            logger.info(f"点击元素成功: {element_name}")
            
            # 执行后延迟
            if delay_after > 0:
                import asyncio
                await asyncio.sleep(delay_after)
                
        except Exception as e:
            logger.error(f"点击元素失败: {e}")
            raise


class DesktopHoverCommand(Command):
    """桌面悬停命令 - 影刀风格"""
    
    def __init__(self, desktop_auto, mk_controller, element_library=None):
        super().__init__("desktop.hover", "悬停在桌面应用元素上")
        self.desktop_auto = desktop_auto
        self.mk_controller = mk_controller
        self.element_library = element_library or {}
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        # 获取参数（使用影刀风格参数名）
        element_id = params.get('element_id', '')
        window_obj = params.get('window_obj', 'auto')
        simulate_human = params.get('simulate_human', True)
        show_mouse_track = params.get('show_mouse_track', False)
        hover_position = params.get('hover_position', 'center')  # center, random, custom
        wait_timeout = params.get('wait_timeout', 10)
        delay_after = params.get('delay_after', 0)
        
        logger.info(f"DesktopHoverCommand 开始执行，element_id: {element_id}")
        logger.info(f"上下文 element_library 数量: {len(context.element_library) if context.element_library else 0}")
        
        # 从元素库查找元素信息
        element_info = None
        element_name = element_id
        
        # 尝试从上下文的 element_library 获取
        if context.element_library:
            logger.info(f"在 element_library 中查找 ID: {element_id}")
            for el in context.element_library:
                logger.info(f"  检查元素: {el.get('id')} == {element_id}")
                if el.get('id') == element_id:
                    element_info = el
                    break
        
        # 如果找到元素信息，使用元素的多个属性来精确定位
        element_attrs = {}
        if element_info:
            element_name = element_info.get('name', '').split('(')[0]
            element_attrs = element_info.get('attributes', {})
            control_type = element_attrs.get('controlType', '')
            automation_id = element_attrs.get('automationId', '')
            class_name = element_attrs.get('className', '')
            process_name = element_attrs.get('processName', '')
            
            logger.info(f"从元素库找到元素: {element_name}")
            logger.info(f"  控件类型: {control_type}")
            logger.info(f"  AutomationId: {automation_id}")
            logger.info(f"  类名: {class_name}")
            logger.info(f"  进程名: {process_name}")
        else:
            logger.warning(f"未在元素库中找到元素: {element_id}")
            # 尝试从变量获取
            if element_id and context.variables.exists(element_id):
                element_data = context.variables.get(element_id)
                if isinstance(element_data, dict):
                    element_name = element_data.get('name', element_id)
                    element_attrs = element_data.get('attributes', {})
            logger.info(f"使用元素ID作为名称: {element_name}")
        
        # 构建窗口对象参数
        window_obj_param = None if window_obj == 'auto' else window_obj
        
        # 执行悬停
        try:
            logger.info(f"准备悬停在元素: {element_name}, 窗口: {window_obj_param}")
            
            # 获取元素的额外属性用于精确定位
            automation_id = element_attrs.get('automationId', '')
            class_name = element_attrs.get('className', '')
            control_type = element_attrs.get('controlType', '')
            
            # 执行悬停
            result = await self.desktop_auto.hover_element(
                element_name=element_name,
                element_automation_id=automation_id,
                element_class=class_name,
                window_obj=window_obj_param,
                hover_type='simulate' if simulate_human else 'direct',
                wait_time=0.5  # 悬停后等待以触发悬停效果
            )
            
            if not result:
                raise Exception(f"悬停元素失败: {element_name}")
            
            logger.info(f"悬停元素成功: {element_name}")
            
            # 执行后延迟
            if delay_after > 0:
                import asyncio
                await asyncio.sleep(delay_after)
                
        except Exception as e:
            logger.error(f"悬停元素失败: {e}")
            raise


class DesktopTypeCommand(Command):
    """桌面输入命令"""
    
    def __init__(self, desktop_auto, mk_controller):
        super().__init__("desktop.type", "在桌面应用输入文本")
        self.desktop_auto = desktop_auto
        self.mk_controller = mk_controller
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        text = params.get('text', '')
        selector = params.get('selector', '')
        interval = params.get('interval', 0.01)
        
        if selector:
            await self.desktop_auto.type_text(selector, text)
        else:
            self.mk_controller.type_text(text, interval)


class DesktopKeyCommand(Command):
    """键盘按键命令"""
    
    def __init__(self, mk_controller):
        super().__init__("desktop.key", "模拟键盘按键")
        self.mk_controller = mk_controller
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        key = params.get('key', '')
        key_combination = params.get('keyCombination', [])
        
        if key_combination:
            self.mk_controller.hotkey(*key_combination)
        else:
            self.mk_controller.press_key(key)


class DesktopGetTextCommand(Command):
    """获取元素文本命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.getText", "获取桌面元素文本")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        selector = params.get('selector', '')
        output_var = params.get('outputVar', 'text_result')
        
        text = await self.desktop_auto.get_element_text(selector)
        context.variables.set(output_var, text, 'string')


class DesktopLaunchCommand(Command):
    """启动应用命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.launch", "启动桌面应用程序")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        # 支持多种参数名格式（前端用 app_path，流程文件可能用 appPath）
        app_path = params.get('app_path') or params.get('appPath', '')
        arguments = params.get('arguments', '')
        wait_time = params.get('wait_time', 5)
        
        await self.desktop_auto.launch_application(app_path, arguments, wait_time)


class DesktopWaitCommand(Command):
    """等待元素命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.wait", "等待桌面元素出现")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        selector = params.get('selector', '')
        timeout = params.get('timeout', 10)
        
        await self.desktop_auto.wait_for_element(selector, timeout)


# ==================== 控制流命令 ====================

class WaitCommand(Command):
    """等待命令"""
    
    def __init__(self):
        super().__init__("control.wait", "等待指定时间")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        seconds = params.get('seconds', 1)
        await asyncio.sleep(seconds)


class LogCommand(Command):
    """日志命令"""
    
    def __init__(self):
        super().__init__("control.log", "打印日志")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        message = params.get('message', '')
        level = params.get('level', 'INFO')
        logger.log(getattr(logging, level), f"[Flow {context.flow_id}] {message}")


class StopCommand(Command):
    """停止命令"""
    
    def __init__(self):
        super().__init__("control.stop", "停止流程执行")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        raise InterruptedError("流程被停止命令中断")


# ==================== 数据处理命令 ====================

class SetVariableCommand(Command):
    """设置变量命令"""
    
    def __init__(self):
        super().__init__("data.setVariable", "设置变量值")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        name = params.get('name', '')
        value = params.get('value', '')
        var_type = params.get('varType', 'string')
        
        context.variables.set(name, value, var_type)


class GetVariableCommand(Command):
    """获取变量命令"""
    
    def __init__(self):
        super().__init__("data.getVariable", "获取变量值")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        name = params.get('name', '')
        output_var = params.get('outputVar', 'var_value')
        
        value = context.variables.get(name)
        context.variables.set(output_var, value)


class StringConcatCommand(Command):
    """字符串拼接命令"""
    
    def __init__(self):
        super().__init__("data.concat", "拼接字符串")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        strings = params.get('strings', [])
        separator = params.get('separator', '')
        output_var = params.get('outputVar', 'concat_result')
        
        result = separator.join(str(s) for s in strings)
        context.variables.set(output_var, result, 'string')


class ListAppendCommand(Command):
    """列表追加命令"""
    
    def __init__(self):
        super().__init__("data.listAppend", "向列表追加元素")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        list_name = params.get('listName', '')
        value = params.get('value', '')
        
        if not context.variables.exists(list_name):
            context.variables.set(list_name, [], 'list')
        
        context.variables.append_to_list(list_name, value)


class ParseJSONCommand(Command):
    """解析JSON命令"""
    
    def __init__(self):
        super().__init__("data.parseJSON", "解析JSON字符串")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        json_str = params.get('jsonString', '')
        output_var = params.get('outputVar', 'json_data')
        
        import json
        data = json.loads(json_str)
        context.variables.set(output_var, data, 'dict')


# ==================== Excel命令 ====================

class ExcelOpenCommand(Command):
    """打开Excel命令"""
    
    def __init__(self):
        super().__init__("excel.open", "打开Excel文件")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        file_path = params.get('filePath', '')
        output_var = params.get('outputVar', 'excel_workbook')
        
        from openpyxl import load_workbook
        wb = load_workbook(file_path)
        context.variables.set(output_var, wb, 'object')


class ExcelReadCellCommand(Command):
    """读取单元格命令"""
    
    def __init__(self):
        super().__init__("excel.readCell", "读取Excel单元格")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        workbook_var = params.get('workbookVar', 'excel_workbook')
        sheet_name = params.get('sheetName', 'Sheet1')
        cell = params.get('cell', 'A1')
        output_var = params.get('outputVar', 'cell_value')
        
        wb = context.variables.get(workbook_var)
        sheet = wb[sheet_name]
        value = sheet[cell].value
        context.variables.set(output_var, value)


class ExcelWriteCellCommand(Command):
    """写入单元格命令"""
    
    def __init__(self):
        super().__init__("excel.writeCell", "写入Excel单元格")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        workbook_var = params.get('workbookVar', 'excel_workbook')
        sheet_name = params.get('sheetName', 'Sheet1')
        cell = params.get('cell', 'A1')
        value = params.get('value', '')
        
        wb = context.variables.get(workbook_var)
        sheet = wb[sheet_name]
        sheet[cell] = value


class ExcelSaveCommand(Command):
    """保存Excel命令"""
    
    def __init__(self):
        super().__init__("excel.save", "保存Excel文件")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        workbook_var = params.get('workbookVar', 'excel_workbook')
        file_path = params.get('filePath', '')
        
        wb = context.variables.get(workbook_var)
        wb.save(file_path)


# ==================== 系统命令 ====================

class ScreenshotCommand(Command):
    """截图命令"""
    
    def __init__(self):
        super().__init__("system.screenshot", "屏幕截图")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        save_path = params.get('savePath', '')
        region = params.get('region', None)  # [x, y, width, height]
        
        import pyautogui
        screenshot = pyautogui.screenshot(region=region)
        
        if save_path:
            screenshot.save(save_path)
        
        output_var = params.get('outputVar', 'screenshot')
        context.variables.set(output_var, screenshot, 'object')


class ExecuteScriptCommand(Command):
    """执行脚本命令"""
    
    def __init__(self):
        super().__init__("system.executeScript", "执行Python脚本")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        script = params.get('script', '')
        script_file = params.get('scriptFile', '')
        output_var = params.get('outputVar', 'script_result')
        
        if script_file:
            with open(script_file, 'r', encoding='utf-8') as f:
                script = f.read()
        
        # 创建局部变量环境
        local_vars = context.variables.get_all_values()
        local_vars['__variables'] = context.variables
        
        result = exec(script, {}, local_vars)
        context.variables.set(output_var, local_vars.get('result'))


class RunProgramCommand(Command):
    """运行程序命令"""
    
    def __init__(self):
        super().__init__("system.runProgram", "运行系统程序")
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        program = params.get('program', '')
        arguments = params.get('arguments', [])
        wait = params.get('wait', False)
        
        import subprocess
        if wait:
            result = subprocess.run([program] + arguments, capture_output=True, text=True)
            output_var = params.get('outputVar', 'program_output')
            context.variables.set(output_var, {
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }, 'dict')
        else:
            subprocess.Popen([program] + arguments)


# ==================== 命令组注册 ====================

class WebCommands:
    """网页命令组"""
    
    @staticmethod
    def register(registry: CommandRegistry, web_auto):
        registry.register(WebOpenCommand(web_auto))
        registry.register(WebClickCommand(web_auto))
        registry.register(WebTypeCommand(web_auto))
        registry.register(WebGetTextCommand(web_auto))
        registry.register(WebGetAttributeCommand(web_auto))
        registry.register(WebWaitCommand(web_auto))
        registry.register(WebCloseCommand(web_auto))


# ==================== 更多桌面自动化命令 ====================

class DesktopCloseCommand(Command):
    """关闭应用命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.close", "关闭桌面应用程序")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_title = params.get('window_title', '')
        process_name = params.get('process_name', '')
        force_kill = params.get('force_kill', False)
        
        await self.desktop_auto.close_application(
            window_title, process_name, force_kill
        )


class DesktopAttachCommand(Command):
    """绑定窗口命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.attach", "绑定桌面窗口")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_title = params.get('window_title', '')
        match_mode = params.get('match_mode', 'contains')
        wait_time = params.get('wait_time', 5)
        output_window = params.get('output_window', 'window_obj')
        
        window_info = await self.desktop_auto.attach_window(
            window_title, match_mode, wait_time
        )
        
        if window_info:
            context.variables.set(output_window, window_info.to_dict(), 'dict')


class DesktopDoubleClickCommand(Command):
    """双击元素命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.doubleClick", "双击桌面元素")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        element_name = params.get('element_name', '')
        window_obj = params.get('window_obj', None)
        wait_time = params.get('wait_time', 0.5)
        
        await self.desktop_auto.double_click_element(
            element_name, window_obj, wait_time
        )


class DesktopRightClickCommand(Command):
    """右键点击命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.rightClick", "右键点击桌面元素")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        element_name = params.get('element_name', '')
        window_obj = params.get('window_obj', None)
        wait_time = params.get('wait_time', 0.5)
        
        await self.desktop_auto.right_click_element(
            element_name, window_obj, wait_time
        )


class DesktopClearCommand(Command):
    """清空输入框命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.clear", "清空桌面应用输入框")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        element_name = params.get('element_name', '')
        window_obj = params.get('window_obj', None)
        
        await self.desktop_auto.clear_input(element_name, window_obj)


class DesktopGetAttributeCommand(Command):
    """获取元素属性命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.getAttribute", "获取桌面元素属性")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        element_name = params.get('element_name', '')
        attribute_name = params.get('attribute_name', 'IsEnabled')
        window_obj = params.get('window_obj', None)
        variable = params.get('variable', 'attr_result')
        
        value = await self.desktop_auto.get_element_attribute(
            element_name, attribute_name, window_obj
        )
        context.variables.set(variable, value)


class DesktopExistsCommand(Command):
    """判断元素存在命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.exists", "判断桌面元素是否存在")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        element_name = params.get('element_name', '')
        window_obj = params.get('window_obj', None)
        wait_time = params.get('wait_time', 0)
        variable = params.get('variable', 'element_exists')
        
        exists = await self.desktop_auto.element_exists(
            element_name, window_obj, wait_time
        )
        context.variables.set(variable, exists, 'boolean')


class DesktopWaitElementCommand(Command):
    """等待元素命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.wait", "等待桌面元素")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        element_name = params.get('element_name', '')
        timeout = params.get('timeout', 10)
        window_obj = params.get('window_obj', None)
        wait_disappear = params.get('wait_disappear', False)
        
        await self.desktop_auto.wait_for_element(
            element_name, timeout, window_obj, wait_disappear
        )


class DesktopActivateCommand(Command):
    """激活窗口命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.activate", "激活桌面窗口")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_obj = params.get('window_obj', None)
        window_title = params.get('window_title', '')
        bring_to_front = params.get('bring_to_front', True)
        
        await self.desktop_auto.activate_window(
            window_obj, window_title, bring_to_front
        )


class DesktopMaximizeCommand(Command):
    """最大化窗口命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.maximize", "最大化桌面窗口")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_obj = params.get('window_obj', None)
        window_title = params.get('window_title', '')
        
        await self.desktop_auto.maximize_window(window_obj, window_title)


class DesktopMinimizeCommand(Command):
    """最小化窗口命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.minimize", "最小化桌面窗口")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_obj = params.get('window_obj', None)
        window_title = params.get('window_title', '')
        
        await self.desktop_auto.minimize_window(window_obj, window_title)


class DesktopRestoreCommand(Command):
    """恢复窗口命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.restore", "恢复桌面窗口")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_obj = params.get('window_obj', None)
        window_title = params.get('window_title', '')
        
        await self.desktop_auto.restore_window(window_obj, window_title)


class DesktopGetWindowInfoCommand(Command):
    """获取窗口信息命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.getWindowInfo", "获取桌面窗口信息")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_obj = params.get('window_obj', None)
        window_title = params.get('window_title', '')
        info_type = params.get('info_type', 'all')
        variable = params.get('variable', 'window_info')
        
        info = await self.desktop_auto.get_window_info(
            window_obj, window_title, info_type
        )
        context.variables.set(variable, info)


class DesktopScreenshotCommand(Command):
    """窗口截图命令"""
    
    def __init__(self, desktop_auto):
        super().__init__("desktop.screenshot", "桌面窗口截图")
        self.desktop_auto = desktop_auto
    
    async def execute(self, params: Dict[str, Any], context: CommandContext):
        window_obj = params.get('window_obj', None)
        filename = params.get('filename', None)
        save_path = params.get('save_path', None)
        variable = params.get('variable', 'screenshot_path')
        
        path = await self.desktop_auto.capture_screenshot(
            window_obj, filename, save_path
        )
        context.variables.set(variable, path, 'string')


class DesktopCommands:
    """桌面命令组"""
    
    @staticmethod
    def register(registry: CommandRegistry, desktop_auto, mk_controller):
        # 基础命令
        registry.register(DesktopLaunchCommand(desktop_auto))
        registry.register(DesktopCloseCommand(desktop_auto))
        registry.register(DesktopAttachCommand(desktop_auto))
        
        # 元素操作
        registry.register(DesktopClickCommand(desktop_auto, mk_controller))
        registry.register(DesktopDoubleClickCommand(desktop_auto))
        registry.register(DesktopRightClickCommand(desktop_auto))
        registry.register(DesktopHoverCommand(desktop_auto, mk_controller))
        registry.register(DesktopTypeCommand(desktop_auto, mk_controller))
        registry.register(DesktopClearCommand(desktop_auto))
        registry.register(DesktopGetTextCommand(desktop_auto))
        registry.register(DesktopGetAttributeCommand(desktop_auto))
        
        # 判断和等待
        registry.register(DesktopExistsCommand(desktop_auto))
        registry.register(DesktopWaitElementCommand(desktop_auto))
        
        # 窗口操作
        registry.register(DesktopActivateCommand(desktop_auto))
        registry.register(DesktopMaximizeCommand(desktop_auto))
        registry.register(DesktopMinimizeCommand(desktop_auto))
        registry.register(DesktopRestoreCommand(desktop_auto))
        registry.register(DesktopGetWindowInfoCommand(desktop_auto))
        registry.register(DesktopScreenshotCommand(desktop_auto))
        
        # 键盘命令
        registry.register(DesktopKeyCommand(mk_controller))


class ControlCommands:
    """控制流命令组"""
    
    @staticmethod
    def register(registry: CommandRegistry):
        registry.register(WaitCommand())
        registry.register(LogCommand())
        registry.register(StopCommand())


class DataCommands:
    """数据处理命令组"""
    
    @staticmethod
    def register(registry: CommandRegistry):
        registry.register(SetVariableCommand())
        registry.register(GetVariableCommand())
        registry.register(StringConcatCommand())
        registry.register(ListAppendCommand())
        registry.register(ParseJSONCommand())


class ExcelCommands:
    """Excel命令组"""
    
    @staticmethod
    def register(registry: CommandRegistry):
        registry.register(ExcelOpenCommand())
        registry.register(ExcelReadCellCommand())
        registry.register(ExcelWriteCellCommand())
        registry.register(ExcelSaveCommand())


class SystemCommands:
    """系统命令组"""
    
    @staticmethod
    def register(registry: CommandRegistry):
        registry.register(ScreenshotCommand())
        registry.register(ExecuteScriptCommand())
        registry.register(RunProgramCommand())
