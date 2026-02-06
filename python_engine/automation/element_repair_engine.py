# -*- coding: utf-8 -*-
"""
AI元素修复引擎
实现影刀RPA风格的智能元素修复功能

核心功能：
1. 元素失效分析 - 分析为什么元素找不到了
2. 智能匹配修复 - 基于相似度找到新元素
3. 属性学习优化 - 从修复中学习，生成更稳定的定位规则
4. 自动修复建议 - 提供多种修复方案

修复策略：
- 属性模糊化：将精确匹配改为包含匹配
- 层级简化：减少路径深度依赖
- 锚点补充：添加锚点辅助定位
- CV后备：添加图像识别作为后备
"""

import re
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


@dataclass
class RepairStrategy:
    """修复策略"""
    name: str
    description: str
    confidence: float
    apply_func: callable = None
    requires_user_input: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "confidence": round(self.confidence, 4),
            "requires_user_input": self.requires_user_input,
        }


@dataclass
class RepairResult:
    """修复结果"""
    success: bool
    repaired_element: Optional[Dict[str, Any]]
    strategy_used: str
    confidence: float
    changes: List[Dict[str, Any]] = field(default_factory=list)
    alternative_strategies: List[RepairStrategy] = field(default_factory=list)
    message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "repaired_element": self.repaired_element,
            "strategy_used": self.strategy_used,
            "confidence": round(self.confidence, 4),
            "changes": self.changes,
            "alternative_strategies": [s.to_dict() for s in self.alternative_strategies],
            "message": self.message,
        }


class ElementRepairEngine:
    """
    AI元素修复引擎
    
    当元素无法定位时，自动分析原因并尝试修复
    """
    
    def __init__(self):
        self._repair_history: List[Dict[str, Any]] = []
        self._change_patterns: Dict[str, List[str]] = {}  # 属性变化模式
    
    def analyze_failure(self, original_element: Dict[str, Any],
                        search_context: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        分析元素失效原因
        
        Args:
            original_element: 原始元素定义
            search_context: 搜索范围内的元素（可选）
            
        Returns:
            Dict: 失效分析报告
        """
        analysis = {
            "element_name": original_element.get('name', 'Unknown'),
            "failure_reasons": [],
            "suspected_issues": [],
            "repair_difficulty": "unknown",
        }
        
        # 分析属性稳定性
        attributes = original_element.get('attributes', {})
        
        # 检查1: 是否使用了动态ID
        automation_id = attributes.get('automationId', '')
        if automation_id:
            if self._is_likely_dynamic(automation_id):
                analysis["failure_reasons"].append({
                    "type": "dynamic_id",
                    "attribute": "automationId",
                    "value": automation_id,
                    "description": "AutomationID可能是动态生成的，每次会话会变化",
                    "severity": "high"
                })
        
        # 检查2: 名称是否包含可变内容
        name = original_element.get('name', '')
        if name and self._contains_variable_content(name):
            analysis["failure_reasons"].append({
                "type": "variable_content",
                "attribute": "name",
                "value": name,
                "description": "元素名称包含可变内容（如时间、编号等）",
                "severity": "medium"
            })
        
        # 检查3: 路径深度
        path = attributes.get('path', '')
        if path:
            depth = path.count('/')
            if depth > 8:
                analysis["failure_reasons"].append({
                    "type": "deep_path",
                    "attribute": "path",
                    "value": f"{depth} layers",
                    "description": f"元素路径较深({depth}层)，容易受UI结构调整影响",
                    "severity": "medium"
                })
        
        # 检查4: 过于具体的定位器
        selector = original_element.get('selector', '')
        if selector and len(selector) > 100:
            analysis["failure_reasons"].append({
                "type": "overly_specific",
                "attribute": "selector",
                "description": "定位器过于具体，容错性差",
                "severity": "low"
            })
        
        # 评估修复难度
        high_severity = sum(1 for r in analysis["failure_reasons"] if r["severity"] == "high")
        medium_severity = sum(1 for r in analysis["failure_reasons"] if r["severity"] == "medium")
        
        if high_severity > 0:
            analysis["repair_difficulty"] = "hard"
        elif medium_severity > 1:
            analysis["repair_difficulty"] = "medium"
        else:
            analysis["repair_difficulty"] = "easy"
        
        # 生成可疑问题列表
        analysis["suspected_issues"] = self._generate_suspected_issues(analysis["failure_reasons"])
        
        return analysis
    
    def attempt_repair(self, original_element: Dict[str, Any],
                       search_context: Optional[List[Dict[str, Any]]] = None) -> RepairResult:
        """
        尝试自动修复元素
        
        Args:
            original_element: 原始元素定义
            search_context: 搜索范围内的元素（可选）
            
        Returns:
            RepairResult: 修复结果
        """
        # 首先分析失效原因
        analysis = self.analyze_failure(original_element, search_context)
        
        # 根据分析结果选择修复策略
        strategies = self._generate_repair_strategies(original_element, analysis)
        
        # 尝试应用策略
        for strategy in strategies:
            result = self._apply_strategy(strategy, original_element, search_context)
            if result.success:
                result.alternative_strategies = [s for s in strategies if s != strategy]
                return result
        
        # 所有策略都失败
        return RepairResult(
            success=False,
            repaired_element=None,
            strategy_used="none",
            confidence=0.0,
            alternative_strategies=strategies,
            message="自动修复失败，建议手动重新捕获或使用CV模式"
        )
    
    def repair_with_user_hint(self, original_element: Dict[str, Any],
                              user_hint: Dict[str, Any]) -> RepairResult:
        """
        使用用户提示修复元素
        
        Args:
            original_element: 原始元素
            user_hint: 用户提示（如新元素的属性、位置等）
            
        Returns:
            RepairResult: 修复结果
        """
        repaired = original_element.copy()
        changes = []
        
        # 应用用户提示更新属性
        for key, value in user_hint.items():
            if key in repaired:
                old_value = repaired[key]
                repaired[key] = value
                changes.append({
                    "attribute": key,
                    "old_value": old_value,
                    "new_value": value,
                    "reason": "用户指定"
                })
            elif key == 'attributes':
                # 更新嵌套属性
                attrs = repaired.get('attributes', {})
                for attr_key, attr_value in value.items():
                    old_value = attrs.get(attr_key)
                    attrs[attr_key] = attr_value
                    changes.append({
                        "attribute": f"attributes.{attr_key}",
                        "old_value": old_value,
                        "new_value": attr_value,
                        "reason": "用户指定"
                    })
                repaired['attributes'] = attrs
        
        # 记录修复历史
        self._record_repair(original_element, repaired, changes)
        
        return RepairResult(
            success=True,
            repaired_element=repaired,
            strategy_used="user_guided",
            confidence=0.9,
            changes=changes,
            message="基于用户提示成功修复元素"
        )
    
    def generate_repair_suggestions(self, original_element: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        生成修复建议列表
        
        Args:
            original_element: 原始元素
            
        Returns:
            修复建议列表
        """
        suggestions = []
        attributes = original_element.get('attributes', {})
        
        # 建议1: 模糊化AutomationID
        automation_id = attributes.get('automationId', '')
        if automation_id and len(automation_id) > 5:
            # 提取前缀作为模糊匹配
            prefix = automation_id[:5]
            suggestions.append({
                "id": "fuzzy_automation_id",
                "title": "使用模糊AutomationID匹配",
                "description": f"将精确匹配改为前缀匹配: '{prefix}*'",
                "confidence": 0.75,
                "auto_applicable": True,
                "changes": {
                    "selector_type": "fuzzy",
                    "selector": f"automationId.startswith('{prefix}')"
                }
            })
        
        # 建议2: 使用控件类型+名称组合
        control_type = attributes.get('controlType', '')
        name = original_element.get('name', '')
        if control_type and name:
            suggestions.append({
                "id": "type_and_name",
                "title": "使用控件类型+名称组合",
                "description": f"通过 '{control_type}' 类型和 '{name}' 名称双重定位",
                "confidence": 0.8,
                "auto_applicable": True,
                "changes": {
                    "selector_type": "composite",
                    "selector": f"{control_type}[name='{name}']"
                }
            })
        
        # 建议3: 简化XPath
        path = attributes.get('path', '')
        if path and len(path) > 50:
            simplified = self._simplify_path(path)
            if simplified != path:
                suggestions.append({
                    "id": "simplify_xpath",
                    "title": "简化元素路径",
                    "description": "减少路径层级依赖，提高容错性",
                    "confidence": 0.7,
                    "auto_applicable": True,
                    "changes": {
                        "attributes.path": simplified
                    }
                })
        
        # 建议4: 启用CV后备模式
        suggestions.append({
            "id": "enable_cv_fallback",
            "title": "启用图像识别后备模式",
            "description": "当属性定位失败时，使用图像识别",
            "confidence": 0.85,
            "auto_applicable": True,
            "changes": {
                "fallback_mode": "cv",
                "requires_screenshot": True
            }
        })
        
        # 建议5: 使用锚点定位
        suggestions.append({
            "id": "use_anchor",
            "title": "启用锚点辅助定位",
            "description": "通过稳定的邻近元素辅助定位",
            "confidence": 0.8,
            "auto_applicable": False,
            "requires_user_input": True,
            "changes": {
                "locator_type": "anchor_based",
                "requires_anchor_selection": True
            }
        })
        
        # 按置信度排序
        suggestions.sort(key=lambda x: x["confidence"], reverse=True)
        
        return suggestions
    
    def learn_from_repair(self, original: Dict[str, Any],
                          repaired: Dict[str, Any],
                          success: bool = True):
        """
        从修复中学习，优化未来策略
        
        Args:
            original: 原始元素
            repaired: 修复后的元素
            success: 是否成功
        """
        if not success:
            return
        
        # 分析属性变化
        orig_attrs = original.get('attributes', {})
        repaired_attrs = repaired.get('attributes', {})
        
        for key in set(orig_attrs.keys()) & set(repaired_attrs.keys()):
            old_val = str(orig_attrs[key])
            new_val = str(repaired_attrs[key])
            
            if old_val != new_val:
                # 记录变化模式
                if key not in self._change_patterns:
                    self._change_patterns[key] = []
                self._change_patterns[key].append(f"{old_val} -> {new_val}")
        
        logger.info(f"[修复学习] 记录属性变化模式，当前已学习 {len(self._change_patterns)} 种属性")
    
    def _generate_repair_strategies(self, element: Dict[str, Any],
                                     analysis: Dict[str, Any]) -> List[RepairStrategy]:
        """生成修复策略列表"""
        strategies = []
        
        # 策略1: 模糊化匹配
        if any(r["type"] == "dynamic_id" for r in analysis.get("failure_reasons", [])):
            strategies.append(RepairStrategy(
                name="fuzzy_matching",
                description="将精确匹配改为模糊匹配（前缀/包含）",
                confidence=0.75,
                requires_user_input=False
            ))
        
        # 策略2: 组合属性定位
        strategies.append(RepairStrategy(
            name="composite_attributes",
            description="使用多个属性组合定位，降低单一属性依赖",
            confidence=0.8,
            requires_user_input=False
        ))
        
        # 策略3: 简化路径
        if any(r["type"] == "deep_path" for r in analysis.get("failure_reasons", [])):
            strategies.append(RepairStrategy(
                name="simplify_path",
                description="简化元素路径，减少层级依赖",
                confidence=0.7,
                requires_user_input=False
            ))
        
        # 策略4: 启用CV后备
        strategies.append(RepairStrategy(
            name="cv_fallback",
            description="添加图像识别作为后备定位方案",
            confidence=0.85,
            requires_user_input=False
        ))
        
        # 按置信度排序
        strategies.sort(key=lambda s: s.confidence, reverse=True)
        
        return strategies
    
    def _apply_strategy(self, strategy: RepairStrategy,
                        element: Dict[str, Any],
                        search_context: Optional[List[Dict[str, Any]]]) -> RepairResult:
        """应用修复策略"""
        repaired = element.copy()
        changes = []
        
        try:
            if strategy.name == "fuzzy_matching":
                # 模糊化AutomationID
                attrs = repaired.get('attributes', {})
                automation_id = attrs.get('automationId', '')
                if automation_id and len(automation_id) > 5:
                    # 使用前缀匹配
                    prefix = automation_id[:5]
                    attrs['automationIdPattern'] = f"{prefix}*"
                    repaired['selectorType'] = 'fuzzy'
                    changes.append({
                        "attribute": "automationId",
                        "change": "prefix_matching",
                        "pattern": f"{prefix}*"
                    })
            
            elif strategy.name == "composite_attributes":
                # 使用控件类型+名称组合
                attrs = repaired.get('attributes', {})
                control_type = attrs.get('controlType', '')
                name = repaired.get('name', '')
                
                if control_type and name:
                    repaired['selectorType'] = 'composite'
                    repaired['selector'] = f"{control_type}[name='{name}']"
                    changes.append({
                        "attribute": "selector",
                        "change": "composite",
                        "value": repaired['selector']
                    })
            
            elif strategy.name == "simplify_path":
                # 简化路径
                attrs = repaired.get('attributes', {})
                path = attrs.get('path', '')
                if path:
                    simplified = self._simplify_path(path)
                    if simplified != path:
                        attrs['path'] = simplified
                        attrs['path_simplified'] = True
                        changes.append({
                            "attribute": "path",
                            "change": "simplified",
                            "old": path,
                            "new": simplified
                        })
            
            elif strategy.name == "cv_fallback":
                # 启用CV后备
                repaired['fallbackMode'] = 'cv'
                repaired['requiresScreenshot'] = True
                changes.append({
                    "attribute": "fallbackMode",
                    "change": "enabled_cv"
                })
            
            if changes:
                return RepairResult(
                    success=True,
                    repaired_element=repaired,
                    strategy_used=strategy.name,
                    confidence=strategy.confidence,
                    changes=changes,
                    message=f"成功应用修复策略: {strategy.description}"
                )
            
        except Exception as e:
            logger.warning(f"[修复策略] {strategy.name} 应用失败: {e}")
        
        return RepairResult(
            success=False,
            repaired_element=None,
            strategy_used=strategy.name,
            confidence=0.0,
            message=f"策略 {strategy.name} 未能应用"
        )
    
    def _is_likely_dynamic(self, value: str) -> bool:
        """检测值是否可能是动态生成的"""
        if not value:
            return False
        
        patterns = [
            r'^[a-f0-9]{8,}$',      # 16进制哈希
            r'\d{10,}',              # 时间戳
            r'id_\d{6,}',            # id_+数字
            r'guid|uuid',            # GUID
            r'random|temp|dynamic',  # 动态标记
        ]
        
        for pattern in patterns:
            if re.search(pattern, str(value), re.IGNORECASE):
                return True
        
        return False
    
    def _contains_variable_content(self, value: str) -> bool:
        """检测是否包含可变内容"""
        if not value:
            return False
        
        patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',  # 日期
            r'\d{1,2}:\d{2}',                    # 时间
            r'#\d+',                              # 编号
            r'\$[\d,.]+',                         # 金额
        ]
        
        for pattern in patterns:
            if re.search(pattern, str(value)):
                return True
        
        return False
    
    def _generate_suspected_issues(self, failure_reasons: List[Dict]) -> List[str]:
        """生成可疑问题列表"""
        issues = []
        
        reason_types = [r["type"] for r in failure_reasons]
        
        if "dynamic_id" in reason_types:
            issues.append("应用程序可能使用了动态生成的ID")
        
        if "variable_content" in reason_types:
            issues.append("元素文本内容可能随时间变化")
        
        if "deep_path" in reason_types:
            issues.append("界面结构可能已调整")
        
        if "overly_specific" in reason_types:
            issues.append("定位规则过于具体，容错性差")
        
        if not issues:
            issues.append("可能是应用程序版本更新导致界面变化")
        
        return issues
    
    def _simplify_path(self, path: str) -> str:
        """简化元素路径"""
        parts = path.split('/')
        
        if len(parts) <= 3:
            return path
        
        # 保留最后3级
        simplified = '/'.join(parts[-3:])
        
        return simplified
    
    def _record_repair(self, original: Dict[str, Any],
                       repaired: Dict[str, Any],
                       changes: List[Dict[str, Any]]):
        """记录修复历史"""
        self._repair_history.append({
            "timestamp": json.dumps({}),
            "original": original,
            "repaired": repaired,
            "changes": changes
        })


# 便捷函数
def repair_element(element_data: Dict[str, Any],
                   search_context: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """
    修复元素
    
    便捷函数，尝试自动修复元素
    """
    engine = ElementRepairEngine()
    result = engine.attempt_repair(element_data, search_context)
    return result.to_dict()


def analyze_element_failure(element_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    分析元素失效原因
    
    便捷函数，分析元素为什么找不到
    """
    engine = ElementRepairEngine()
    return engine.analyze_failure(element_data)


def get_repair_suggestions(element_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    获取修复建议
    
    便捷函数，获取修复建议列表
    """
    engine = ElementRepairEngine()
    return engine.generate_repair_suggestions(element_data)


if __name__ == "__main__":
    # 测试
    test_element = {
        "name": "订单详情",
        "selector": "order_1689834567",
        "selectorType": "automation_id",
        "attributes": {
            "controlType": "Button",
            "automationId": "order_1689834567",
            "className": "WindowsForms10.Button",
            "path": "Window/Form/Panel/Group/Container/Button[3]",
        }
    }
    
    print("=" * 70)
    print("AI元素修复引擎测试")
    print("=" * 70)
    
    # 测试失效分析
    print("\n1. 失效原因分析:")
    analysis = analyze_element_failure(test_element)
    print(f"   元素: {analysis['element_name']}")
    print(f"   修复难度: {analysis['repair_difficulty']}")
    print(f"   失效原因:")
    for reason in analysis['failure_reasons']:
        print(f"      - [{reason['severity']}] {reason['description']}")
    
    # 测试修复建议
    print("\n2. 修复建议:")
    suggestions = get_repair_suggestions(test_element)
    for i, s in enumerate(suggestions, 1):
        print(f"   [{i}] {s['title']}")
        print(f"       描述: {s['description']}")
        print(f"       置信度: {s['confidence']}")
        print(f"       可自动应用: {s['auto_applicable']}")
    
    # 测试自动修复
    print("\n3. 自动修复尝试:")
    result = repair_element(test_element)
    print(f"   修复成功: {result['success']}")
    if result['success']:
        print(f"   使用策略: {result['strategy_used']}")
        print(f"   置信度: {result['confidence']}")
        print(f"   变更:")
        for change in result['changes']:
            print(f"      - {change}")
    else:
        print(f"   消息: {result['message']}")
