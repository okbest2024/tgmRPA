# -*- coding: utf-8 -*-
"""
RPA 执行引擎核心
负责解析和执行RPA流程
"""

import asyncio
import json
import logging
import time
import traceback
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

from core.variables import VariableManager
from core.commands import CommandRegistry, CommandContext
from automation.web_automation import WebAutomation
from automation.desktop_automation import DesktopAutomation
from automation.mouse_keyboard import MouseKeyboardController

logger = logging.getLogger(__name__)


class FlowStatus(Enum):
    """流程状态"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ERROR = "error"
    STOPPED = "stopped"


@dataclass
class ExecutionContext:
    """执行上下文"""
    flow_id: str
    variables: VariableManager = field(default_factory=VariableManager)
    current_node_id: Optional[str] = None
    status: FlowStatus = FlowStatus.IDLE
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class RPAEngine:
    """RPA执行引擎"""
    
    def __init__(self):
        self.command_registry = CommandRegistry()
        self.web_auto = WebAutomation()
        self.desktop_auto = DesktopAutomation()
        self.mk_controller = MouseKeyboardController()
        
        # 执行状态
        self.contexts: Dict[str, ExecutionContext] = {}
        self.current_context: Optional[ExecutionContext] = None
        self._stop_requested = False
        self._pause_requested = False
        
        # 回调函数
        self.on_node_start: Optional[Callable] = None
        self.on_node_complete: Optional[Callable] = None
        self.on_flow_complete: Optional[Callable] = None
        self.on_error: Optional[Callable] = None
        self.on_log: Optional[Callable] = None
        
        self._register_builtin_commands()
    
    def _register_builtin_commands(self):
        """注册内置命令"""
        from .commands import (
            WebCommands, DesktopCommands, ControlCommands,
            DataCommands, ExcelCommands, SystemCommands
        )
        
        # 注册各类命令
        WebCommands.register(self.command_registry, self.web_auto)
        DesktopCommands.register(self.command_registry, self.desktop_auto, self.mk_controller)
        ControlCommands.register(self.command_registry)
        DataCommands.register(self.command_registry)
        ExcelCommands.register(self.command_registry)
        SystemCommands.register(self.command_registry)
    
    async def execute_flow(self, flow_data: Dict[str, Any], 
                          flow_id: str = None,
                          element_library: List[Dict] = None) -> ExecutionContext:
        """执行流程"""
        flow_id = flow_id or f"flow_{int(time.time())}"
        
        # 创建执行上下文
        context = ExecutionContext(
            flow_id=flow_id,
            status=FlowStatus.RUNNING,
            start_time=time.time()
        )
        self.contexts[flow_id] = context
        self.current_context = context
        self._stop_requested = False
        
        # 存储元素库
        self.element_library = element_library or []
        self._pause_requested = False
        
        self._log(flow_id, "INFO", f"开始执行流程: {flow_data.get('name', 'Unnamed')}")
        self._log(flow_id, "INFO", f"元素库数量: {len(self.element_library)}")
        for el in self.element_library:
            self._log(flow_id, "INFO", f"  元素: {el.get('id')} - {el.get('name', 'Unknown')}")
        
        try:
            # 支持新的steps格式和旧的nodes格式
            steps = flow_data.get('steps', [])
            nodes = flow_data.get('nodes', [])
            edges = flow_data.get('edges', [])
            
            # 如果使用的是新的steps格式
            if steps:
                await self._execute_steps_flow(steps, context)
            else:
                # 旧的nodes/edges格式
                await self._execute_nodes_flow(nodes, edges, context)
            
            if self._stop_requested:
                context.status = FlowStatus.STOPPED
                self._log(flow_id, "INFO", "流程被手动停止")
            else:
                context.status = FlowStatus.COMPLETED
                context.end_time = time.time()
                duration = context.end_time - context.start_time
                self._log(flow_id, "INFO", f"流程执行完成，耗时: {duration:.2f}秒")
                
                if self.on_flow_complete:
                    await self._call_callback(self.on_flow_complete, context)
        
        except Exception as e:
            context.status = FlowStatus.ERROR
            context.error_message = str(e)
            context.end_time = time.time()
            self._log(flow_id, "ERROR", f"流程执行出错: {e}")
            logger.error(traceback.format_exc())
            
            if self.on_error:
                await self._call_callback(self.on_error, context, e)
        
        return context
    
    async def _execute_steps_flow(self, steps: List[Dict], context: ExecutionContext):
        """执行新的steps格式流程"""
        if not steps:
            raise ValueError("流程步骤为空")
        
        # 检查是否有开始节点
        start_step = None
        for step in steps:
            if step.get('type') == 'start':
                start_step = step
                break
        
        if not start_step:
            # 如果没有明确的start节点，就从第一个开始
            self._log(context.flow_id, "WARN", "流程缺少开始节点，从第一个步骤开始执行")
        
        # 按顺序执行步骤
        for step in steps:
            if self._stop_requested:
                break
            
            # 检查暂停
            while self._pause_requested:
                await asyncio.sleep(0.1)
            
            step_type = step.get('type', '')
            
            # 跳过开始和结束节点的实际执行
            if step_type in ['start', 'end']:
                continue
            
            context.current_node_id = step.get('id')
            await self._execute_step(step, context)
    
    async def _execute_step(self, step: Dict[str, Any], context: ExecutionContext):
        """执行单个步骤"""
        step_id = step.get('id', 'unknown')
        step_type = step.get('type', '')
        step_label = step.get('label', step_id)
        step_params = step.get('params', {})
        
        self._log(context.flow_id, "INFO", f"执行步骤: {step_label}")
        
        if self.on_node_start:
            await self._call_callback(self.on_node_start, step_id, step)
        
        try:
            # 创建命令上下文
            cmd_context = CommandContext(
                variables=context.variables,
                web_auto=self.web_auto,
                desktop_auto=self.desktop_auto,
                mk_controller=self.mk_controller,
                flow_id=context.flow_id,
                element_library=getattr(self, 'element_library', [])
            )
            
            # 根据步骤类型执行
            if step_type.startswith('web.'):
                await self._execute_web_command(step_type, step_params, cmd_context)
            elif step_type.startswith('desktop.'):
                await self._execute_desktop_command(step_type, step_params, cmd_context)
            elif step_type.startswith('mouse.'):
                await self._execute_mouse_command(step_type, step_params, cmd_context)
            elif step_type.startswith('keyboard.'):
                await self._execute_keyboard_command(step_type, step_params, cmd_context)
            elif step_type.startswith('data.'):
                await self._execute_data_command(step_type, step_params, cmd_context)
            elif step_type.startswith('control.'):
                await self._execute_control_command(step_type, step_params, cmd_context)
            elif step_type == 'condition':
                result = await self._execute_condition_step(step_params, cmd_context)
                context.metadata[f"condition_{step_id}"] = result
            elif step_type == 'loop':
                await self._execute_loop_step(step, context)
            else:
                # 尝试从注册表执行
                command = self.command_registry.get_command(step_type)
                if command:
                    resolved_params = self._resolve_variables(step_params, context.variables)
                    await command.execute(resolved_params, cmd_context)
                else:
                    logger.warning(f"未知步骤类型: {step_type}")
            
            if self.on_node_complete:
                await self._call_callback(self.on_node_complete, step_id, step, None)
        
        except Exception as e:
            if self.on_node_complete:
                await self._call_callback(self.on_node_complete, step_id, step, e)
            raise
    
    async def _execute_web_command(self, command_type: str, params: Dict, context: CommandContext):
        """执行网页命令"""
        if command_type == 'web.open':
            url = params.get('url', '')
            browser = params.get('browser', 'chrome')
            if not url:
                raise ValueError("打开网页命令缺少URL参数")
            await self.web_auto.open_browser(url)
        elif command_type == 'web.click':
            selector = params.get('selector', '')
            await self.web_auto.click_element(selector)
        elif command_type == 'web.type':
            selector = params.get('selector', '')
            text = params.get('text', '')
            clear_first = params.get('clear_first', True)
            await self.web_auto.type_text(selector, text, clear_first)
        elif command_type == 'web.getText':
            selector = params.get('selector', '')
            variable = params.get('variable', 'text_result')
            text = await self.web_auto.get_element_text(selector)
            context.variables.set(variable, text)
        elif command_type == 'web.close':
            await self.web_auto.close_browser()
    
    async def _execute_desktop_command(self, command_type: str, params: Dict, context: CommandContext):
        """执行桌面命令"""
        if command_type == 'desktop.launch':
            app_path = params.get('app_path', '')
            wait_time = params.get('wait_time', 5)
            await self.desktop_auto.launch_application(app_path, wait_time=wait_time)
        elif command_type == 'desktop.click':
            # 从注册表获取点击命令并执行
            command = self.command_registry.get_command('desktop.click')
            if command:
                await command.execute(params, context)
            else:
                raise RuntimeError("desktop.click 命令未注册")
    
    async def _execute_mouse_command(self, command_type: str, params: Dict, context: CommandContext):
        """执行鼠标命令"""
        if command_type == 'mouse.click':
            x = params.get('x')
            y = params.get('y')
            button = params.get('button', 'left')
            clicks = params.get('clicks', 1)
            if x is not None and y is not None:
                await self.mk_controller.click(x, y, button, clicks)
            else:
                await self.mk_controller.click_current(button, clicks)
    
    async def _execute_keyboard_command(self, command_type: str, params: Dict, context: CommandContext):
        """执行键盘命令"""
        if command_type == 'keyboard.key':
            key = params.get('key', '')
            await self.mk_controller.press_key(key)
        elif command_type == 'keyboard.hotkey':
            keys = params.get('keys', '').split('+')
            await self.mk_controller.hotkey(*keys)
    
    async def _execute_data_command(self, command_type: str, params: Dict, context: CommandContext):
        """执行数据命令"""
        if command_type == 'data.setVariable':
            name = params.get('name', '')
            value = params.get('value', '')
            context.variables.set(name, value)
    
    async def _execute_control_command(self, command_type: str, params: Dict, context: CommandContext):
        """执行控制命令"""
        if command_type == 'control.wait':
            seconds = params.get('seconds', 1)
            await asyncio.sleep(seconds)
        elif command_type == 'control.log':
            message = params.get('message', '')
            level = params.get('level', 'info')
            self._log(context.flow_id, level.upper(), message)
    
    async def _execute_condition_step(self, params: Dict, context: CommandContext) -> bool:
        """执行条件步骤"""
        condition_type = params.get('condition_type', 'variable')
        
        if condition_type == 'variable':
            variable = params.get('variable', '')
            operator = params.get('operator', 'eq')
            value = params.get('value', '')
            
            var_value = context.variables.get(variable, '')
            
            if operator == 'eq':
                return var_value == value
            elif operator == 'ne':
                return var_value != value
            elif operator == 'gt':
                return float(var_value) > float(value)
            elif operator == 'lt':
                return float(var_value) < float(value)
            elif operator == 'contains':
                return value in str(var_value)
        
        return False
    
    async def _execute_loop_step(self, step: Dict, context: ExecutionContext):
        """执行循环步骤"""
        params = step.get('params', {})
        loop_type = params.get('loop_type', 'count')
        children = step.get('children', [])
        
        if loop_type == 'count':
            count = int(params.get('count', 10))
            for i in range(count):
                if self._stop_requested:
                    break
                context.variables.set('loop_index', i)
                for child_step in children:
                    await self._execute_step(child_step, context)
        elif loop_type == 'list':
            list_var = params.get('list_variable', '')
            item_var = params.get('item_variable', 'item')
            items = context.variables.get(list_var, [])
            for item in items:
                if self._stop_requested:
                    break
                context.variables.set(item_var, item)
                for child_step in children:
                    await self._execute_step(child_step, context)
    
    async def _execute_nodes_flow(self, nodes: List[Dict], edges: List[Dict], context: ExecutionContext):
        """执行旧的nodes/edges格式流程"""
        # 构建节点连接图
        node_map = {node['id']: node for node in nodes}
        connection_map = self._build_connection_map(edges)
        
        # 找到开始节点
        start_nodes = [n for n in nodes if n.get('type') == 'start']
        if not start_nodes:
            raise ValueError("流程缺少开始节点")
        
        current_node_id = start_nodes[0]['id']
        
        # 执行流程
        while current_node_id and not self._stop_requested:
            # 检查暂停
            while self._pause_requested:
                await asyncio.sleep(0.1)
            
            node = node_map.get(current_node_id)
            if not node:
                break
            
            # 执行节点
            context.current_node_id = current_node_id
            await self._execute_node(node, context)
            
            # 获取下一个节点
            current_node_id = self._get_next_node(current_node_id, connection_map, context)
    
    async def _execute_node(self, node: Dict[str, Any], context: ExecutionContext):
        """执行单个节点"""
        node_id = node['id']
        node_type = node.get('type', '')
        node_data = node.get('data', {})
        
        self._log(context.flow_id, "INFO", f"执行节点: {node_data.get('label', node_id)}")
        
        if self.on_node_start:
            await self._call_callback(self.on_node_start, node_id, node)
        
        try:
            # 创建命令上下文
            cmd_context = CommandContext(
                variables=context.variables,
                web_auto=self.web_auto,
                desktop_auto=self.desktop_auto,
                mk_controller=self.mk_controller,
                flow_id=context.flow_id
            )
            
            # 根据节点类型执行
            if node_type == 'start':
                pass  # 开始节点无需执行
            elif node_type == 'end':
                pass  # 结束节点无需执行
            elif node_type == 'command':
                await self._execute_command_node(node_data, cmd_context)
            elif node_type == 'condition':
                result = await self._execute_condition_node(node_data, cmd_context)
                context.metadata[f"condition_{node_id}"] = result
            elif node_type == 'loop':
                await self._execute_loop_node(node_data, cmd_context)
            else:
                logger.warning(f"未知节点类型: {node_type}")
            
            if self.on_node_complete:
                await self._call_callback(self.on_node_complete, node_id, node, None)
        
        except Exception as e:
            if self.on_node_complete:
                await self._call_callback(self.on_node_complete, node_id, node, e)
            raise
    
    async def _execute_command_node(self, node_data: Dict[str, Any], 
                                    context: CommandContext):
        """执行命令节点"""
        command_type = node_data.get('commandType')
        params = node_data.get('params', {})
        
        # 解析变量
        resolved_params = self._resolve_variables(params, context.variables)
        
        # 执行命令
        command = self.command_registry.get_command(command_type)
        if command:
            await command.execute(resolved_params, context)
        else:
            raise ValueError(f"未知命令类型: {command_type}")
    
    async def _execute_condition_node(self, node_data: Dict[str, Any],
                                      context: CommandContext) -> bool:
        """执行条件节点"""
        condition_type = node_data.get('conditionType', 'equal')
        left_value = node_data.get('leftValue', '')
        right_value = node_data.get('rightValue', '')
        
        # 解析变量
        left = self._resolve_value(left_value, context.variables)
        right = self._resolve_value(right_value, context.variables)
        
        # 评估条件
        if condition_type == 'equal':
            return left == right
        elif condition_type == 'not_equal':
            return left != right
        elif condition_type == 'greater':
            return left > right
        elif condition_type == 'less':
            return left < right
        elif condition_type == 'contains':
            return right in left
        elif condition_type == 'starts_with':
            return str(left).startswith(str(right))
        else:
            return False
    
    async def _execute_loop_node(self, node_data: Dict[str, Any],
                                 context: CommandContext):
        """执行循环节点"""
        loop_type = node_data.get('loopType', 'for_each')
        loop_count = node_data.get('count', 0)
        loop_var = node_data.get('variableName', 'loop_item')
        loop_items = node_data.get('items', [])
        
        if loop_type == 'for_each':
            items = self._resolve_value(loop_items, context.variables)
            if isinstance(items, (list, tuple)):
                for i, item in enumerate(items):
                    context.variables.set(loop_var, item)
                    context.variables.set(f"{loop_var}_index", i)
        elif loop_type == 'for_range':
            count = int(self._resolve_value(loop_count, context.variables))
            for i in range(count):
                context.variables.set(loop_var, i)
    
    def _build_connection_map(self, edges: List[Dict]) -> Dict[str, List[Dict]]:
        """构建节点连接图"""
        connection_map = {}
        for edge in edges:
            source = edge.get('source')
            target = edge.get('target')
            if source not in connection_map:
                connection_map[source] = []
            connection_map[source].append({
                'target': target,
                'sourceHandle': edge.get('sourceHandle', ''),
                'condition': edge.get('data', {}).get('condition')
            })
        return connection_map
    
    def _get_next_node(self, current_id: str, connection_map: Dict,
                       context: ExecutionContext) -> Optional[str]:
        """获取下一个要执行的节点"""
        connections = connection_map.get(current_id, [])
        if not connections:
            return None
        
        # 如果有多个连接（条件分支），根据条件选择
        if len(connections) > 1:
            for conn in connections:
                condition = conn.get('condition')
                if condition == 'true' and context.metadata.get(f"condition_{current_id}", False):
                    return conn['target']
                elif condition == 'false' and not context.metadata.get(f"condition_{current_id}", False):
                    return conn['target']
            return None
        
        return connections[0]['target']
    
    def _resolve_variables(self, params: Dict[str, Any], 
                           variables: VariableManager) -> Dict[str, Any]:
        """解析参数中的变量"""
        resolved = {}
        for key, value in params.items():
            resolved[key] = self._resolve_value(value, variables)
        return resolved
    
    def _resolve_value(self, value: Any, variables: VariableManager) -> Any:
        """解析单个值中的变量引用"""
        if isinstance(value, str):
            # 处理变量引用 {{variable_name}}
            import re
            pattern = r'\{\{(\w+)\}\}'
            
            def replace_var(match):
                var_name = match.group(1)
                return str(variables.get(var_name, match.group(0)))
            
            return re.sub(pattern, replace_var, value)
        return value
    
    def _log(self, flow_id: str, level: str, message: str):
        """记录日志"""
        log_entry = {
            'flow_id': flow_id,
            'level': level,
            'message': message,
            'timestamp': time.time()
        }
        logger.log(getattr(logging, level), message)
        
        if self.on_log:
            asyncio.create_task(self._call_callback(self.on_log, log_entry))
    
    async def _call_callback(self, callback: Callable, *args):
        """安全调用回调函数"""
        try:
            result = callback(*args)
            if asyncio.iscoroutine(result):
                await result
        except Exception as e:
            logger.error(f"回调函数执行出错: {e}")
    
    def pause(self):
        """暂停执行"""
        self._pause_requested = True
        if self.current_context:
            self.current_context.status = FlowStatus.PAUSED
    
    def resume(self):
        """恢复执行"""
        self._pause_requested = False
        if self.current_context:
            self.current_context.status = FlowStatus.RUNNING
    
    def stop(self):
        """停止执行"""
        self._stop_requested = True
    
    def get_context(self, flow_id: str) -> Optional[ExecutionContext]:
        """获取执行上下文"""
        return self.contexts.get(flow_id)
