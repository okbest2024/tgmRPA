# -*- coding: utf-8 -*-
"""
核心模块
包含RPA执行引擎和变量管理
"""

from .engine import RPAEngine, ExecutionContext, FlowStatus
from .variables import VariableManager, Variable
from .commands import CommandRegistry, Command, CommandContext
from .recorder import ActionRecorder, RecordedAction, ActionType

__all__ = [
    'RPAEngine', 'ExecutionContext', 'FlowStatus',
    'VariableManager', 'Variable',
    'CommandRegistry', 'Command', 'CommandContext',
    'ActionRecorder', 'RecordedAction', 'ActionType'
]
