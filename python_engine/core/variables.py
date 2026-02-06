# -*- coding: utf-8 -*-
"""
变量管理器
负责RPA流程中的变量存储和管理
"""

import json
import copy
from typing import Any, Dict, Optional, List, Union
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Variable:
    """变量定义"""
    name: str
    value: Any
    var_type: str = "string"  # string, number, boolean, list, dict, object
    description: str = ""
    is_global: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)


class VariableManager:
    """变量管理器"""
    
    # 支持的数据类型
    TYPE_STRING = "string"
    TYPE_NUMBER = "number"
    TYPE_BOOLEAN = "boolean"
    TYPE_LIST = "list"
    TYPE_DICT = "dict"
    TYPE_OBJECT = "object"
    TYPE_DATATABLE = "datatable"
    
    def __init__(self):
        self._variables: Dict[str, Variable] = {}
        self._global_variables: Dict[str, Variable] = {}
    
    def set(self, name: str, value: Any, var_type: str = None, 
            description: str = "", is_global: bool = False) -> Variable:
        """
        设置变量值
        
        Args:
            name: 变量名
            value: 变量值
            var_type: 变量类型，自动检测
            description: 变量描述
            is_global: 是否为全局变量
        """
        # 自动检测类型
        if var_type is None:
            var_type = self._detect_type(value)
        
        # 类型转换
        value = self._convert_type(value, var_type)
        
        var = Variable(
            name=name,
            value=value,
            var_type=var_type,
            description=description,
            is_global=is_global,
            modified_at=datetime.now()
        )
        
        if is_global:
            self._global_variables[name] = var
        else:
            self._variables[name] = var
        
        return var
    
    def get(self, name: str, default: Any = None) -> Any:
        """获取变量值"""
        # 先查找局部变量
        if name in self._variables:
            return self._variables[name].value
        
        # 再查找全局变量
        if name in self._global_variables:
            return self._global_variables[name].value
        
        return default
    
    def get_variable(self, name: str) -> Optional[Variable]:
        """获取变量对象"""
        if name in self._variables:
            return self._variables[name]
        if name in self._global_variables:
            return self._global_variables[name]
        return None
    
    def delete(self, name: str) -> bool:
        """删除变量"""
        if name in self._variables:
            del self._variables[name]
            return True
        if name in self._global_variables:
            del self._global_variables[name]
            return True
        return False
    
    def exists(self, name: str) -> bool:
        """检查变量是否存在"""
        return name in self._variables or name in self._global_variables
    
    def clear(self, clear_global: bool = False):
        """清空变量"""
        self._variables.clear()
        if clear_global:
            self._global_variables.clear()
    
    def list_variables(self, include_global: bool = True) -> List[Variable]:
        """列出所有变量"""
        variables = list(self._variables.values())
        if include_global:
            variables.extend(self._global_variables.values())
        return variables
    
    def get_all_values(self) -> Dict[str, Any]:
        """获取所有变量值（字典形式）"""
        result = {}
        for name, var in self._variables.items():
            result[name] = var.value
        for name, var in self._global_variables.items():
            result[name] = var.value
        return result
    
    def import_from_dict(self, data: Dict[str, Any], clear_existing: bool = False):
        """从字典导入变量"""
        if clear_existing:
            self.clear()
        
        for name, value in data.items():
            self.set(name, value)
    
    def export_to_dict(self) -> Dict[str, Any]:
        """导出所有变量到字典"""
        return self.get_all_values()
    
    def _detect_type(self, value: Any) -> str:
        """自动检测数据类型"""
        if value is None:
            return self.TYPE_STRING
        
        if isinstance(value, bool):
            return self.TYPE_BOOLEAN
        elif isinstance(value, (int, float)):
            return self.TYPE_NUMBER
        elif isinstance(value, (list, tuple)):
            return self.TYPE_LIST
        elif isinstance(value, dict):
            return self.TYPE_DICT
        else:
            return self.TYPE_STRING
    
    def _convert_type(self, value: Any, var_type: str) -> Any:
        """转换数据类型"""
        if value is None:
            if var_type == self.TYPE_LIST:
                return []
            elif var_type == self.TYPE_DICT:
                return {}
            elif var_type == self.TYPE_NUMBER:
                return 0
            elif var_type == self.TYPE_BOOLEAN:
                return False
            return ""
        
        try:
            if var_type == self.TYPE_STRING:
                return str(value)
            elif var_type == self.TYPE_NUMBER:
                if isinstance(value, str):
                    # 尝试解析为整数或浮点数
                    if '.' in value:
                        return float(value)
                    return int(value)
                return float(value) if isinstance(value, (int, float)) else 0
            elif var_type == self.TYPE_BOOLEAN:
                if isinstance(value, str):
                    return value.lower() in ('true', '1', 'yes', 'on')
                return bool(value)
            elif var_type == self.TYPE_LIST:
                if isinstance(value, str):
                    try:
                        return json.loads(value)
                    except:
                        return [value]
                return list(value) if not isinstance(value, list) else value
            elif var_type == self.TYPE_DICT:
                if isinstance(value, str):
                    try:
                        return json.loads(value)
                    except:
                        return {}
                return dict(value) if not isinstance(value, dict) else value
        except:
            pass
        
        return value
    
    # 快捷操作方法
    def append_to_list(self, name: str, value: Any) -> bool:
        """追加到列表变量"""
        var = self.get_variable(name)
        if var and var.var_type == self.TYPE_LIST:
            var.value.append(value)
            var.modified_at = datetime.now()
            return True
        return False
    
    def set_dict_key(self, name: str, key: str, value: Any) -> bool:
        """设置字典变量的键值"""
        var = self.get_variable(name)
        if var and var.var_type == self.TYPE_DICT:
            var.value[key] = value
            var.modified_at = datetime.now()
            return True
        return False
    
    def increment(self, name: str, amount: float = 1) -> bool:
        """数值变量自增"""
        var = self.get_variable(name)
        if var and var.var_type == self.TYPE_NUMBER:
            var.value += amount
            var.modified_at = datetime.now()
            return True
        return False
