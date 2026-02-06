# -*- coding: utf-8 -*-
"""
AI智能定位器生成引擎
基于影刀RPA设计理念，实现智能选择器生成与优化

核心功能：
1. 多维度特征提取（结构、语义、视觉）
2. 候选定位器生成（属性组合、XPath、CSS选择器）
3. AI稳定性评估与最优选择器推荐
4. 相似元素抽象
"""

import re
import json
import hashlib
import logging
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
from collections import Counter

logger = logging.getLogger(__name__)


class LocatorType(Enum):
    """定位器类型"""
    AUTOMATION_ID = "automation_id"  # 最稳定
    NAME = "name"                    # 文本名称
    CLASS = "class_name"             # 类名
    CONTROL_TYPE = "control_type"    # 控件类型
    COMPOSITE = "composite"          # 组合属性
    XPATH = "xpath"                  # XPath路径
    CV_IMAGE = "cv_image"            # 图像匹配
    COORDINATE = "coordinate"        # 坐标（最不推荐）


@dataclass
class ElementFeature:
    """元素特征"""
    # 结构特征
    control_type: str = ""
    automation_id: str = ""
    name: str = ""
    class_name: str = ""
    path_depth: int = 0
    sibling_count: int = 0
    sibling_index: int = 0
    parent_type: str = ""
    
    # 语义特征
    text_content: str = ""
    accessibility_name: str = ""
    help_text: str = ""
    
    # 视觉特征
    bounding_box: Dict[str, int] = field(default_factory=dict)
    is_visible: bool = True
    is_enabled: bool = True
    
    # 动态性标记
    has_dynamic_id: bool = False  # ID是否像随机生成的
    has_timestamp: bool = False   # 是否包含时间戳


@dataclass
class LocatorCandidate:
    """候选定位器"""
    locator_type: LocatorType
    strategy: str  # 策略名称
    value: str     # 定位器值
    confidence: float = 0.0   # 置信度 (0-1)
    stability_score: float = 0.0  # 稳定性评分 (0-1)
    priority: int = 0         # 优先级（数字越小越优先）
    attributes_used: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.locator_type.value,
            "strategy": self.strategy,
            "value": self.value,
            "confidence": round(self.confidence, 4),
            "stability_score": round(self.stability_score, 4),
            "priority": self.priority,
            "attributes_used": self.attributes_used,
        }


class AILocatorEngine:
    """
    AI智能定位器生成引擎
    
    实现影刀风格的智能选择器生成：
    - 分析元素多维度特征
    - 生成多种候选定位器
    - AI评估稳定性
    - 推荐最优选择器
    """
    
    # 动态ID模式（包含随机字符、时间戳等）
    DYNAMIC_PATTERNS = [
        r'^[a-f0-9]{8,}$',  # 纯16进制ID
        r'.*\d{10,}.*',      # 包含10位以上数字（可能是时间戳）
        r'.*[a-f0-9]{8}-[a-f0-9]{4}.*',  # UUID格式
        r'.*_\d{6,}.*',      # 下划线+多位数字
        r'.*-[a-z0-9]{10,}', # 后缀随机字符
        r'^dynamic-.*',      # 动态前缀
        r'.*-temp-.*',       # 临时标记
    ]
    
    # 稳定的控件类型
    STABLE_CONTROL_TYPES = [
        'Button', 'Edit', 'ComboBox', 'List', 'Menu', 
        'Tree', 'Tab', 'ToolBar', 'StatusBar', 'Group'
    ]
    
    def __init__(self):
        self._stability_model = StabilityHeuristicModel()
        self._xpath_generator = XPathGenerator()
        
    def analyze_element(self, element_data: Dict[str, Any]) -> ElementFeature:
        """
        分析元素，提取多维度特征
        
        Args:
            element_data: 元素原始数据
            
        Returns:
            ElementFeature: 提取的特征
        """
        feature = ElementFeature()
        
        # 提取结构特征
        feature.control_type = element_data.get('control_type', '')
        feature.automation_id = element_data.get('automation_id', '')
        feature.name = element_data.get('name', '')
        feature.class_name = element_data.get('class_name', '')
        feature.path_depth = element_data.get('path_depth', 0)
        feature.sibling_count = element_data.get('sibling_count', 0)
        feature.sibling_index = element_data.get('sibling_index', 0)
        feature.parent_type = element_data.get('parent_type', '')
        
        # 提取语义特征
        feature.text_content = element_data.get('text', '')
        feature.accessibility_name = element_data.get('accessibility_name', '')
        feature.help_text = element_data.get('help_text', '')
        
        # 提取视觉特征
        rect = element_data.get('bounding_rectangle', {})
        feature.bounding_box = rect if isinstance(rect, dict) else {}
        feature.is_visible = element_data.get('is_visible', True)
        feature.is_enabled = element_data.get('is_enabled', True)
        
        # 检测动态性
        feature.has_dynamic_id = self._is_dynamic_value(feature.automation_id)
        feature.has_timestamp = self._contains_timestamp(feature.automation_id)
        
        return feature
    
    def generate_locators(self, element_data: Dict[str, Any]) -> List[LocatorCandidate]:
        """
        生成候选定位器列表
        
        Args:
            element_data: 元素原始数据
            
        Returns:
            List[LocatorCandidate]: 候选定位器列表（按稳定性排序）
        """
        feature = self.analyze_element(element_data)
        candidates = []
        
        # 1. Automation ID 定位器（最优先，如果稳定）
        if feature.automation_id and not feature.has_dynamic_id:
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.AUTOMATION_ID,
                strategy="精确AutomationID",
                value=feature.automation_id,
                confidence=0.95,
                priority=1,
                attributes_used=["automation_id"]
            ))
        
        # 2. 名称定位器
        if feature.name and len(feature.name) >= 2:
            # 检测名称是否稳定（不是动态生成的）
            name_stability = 0.9 if not self._is_dynamic_value(feature.name) else 0.4
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.NAME,
                strategy="精确名称匹配",
                value=feature.name,
                confidence=name_stability,
                priority=2,
                attributes_used=["name"]
            ))
            
            # 模糊名称匹配（部分匹配）
            if len(feature.name) > 5:
                candidates.append(LocatorCandidate(
                    locator_type=LocatorType.NAME,
                    strategy="模糊名称匹配",
                    value=f"*{feature.name[:10]}*",
                    confidence=name_stability * 0.85,
                    priority=5,
                    attributes_used=["name"]
                ))
        
        # 3. 组合属性定位器
        composite = self._generate_composite_locator(feature)
        if composite:
            candidates.append(composite)
        
        # 4. 控件类型+名称组合
        if feature.control_type and feature.name:
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.COMPOSITE,
                strategy="控件类型+名称",
                value=f"{feature.control_type}[name='{feature.name}']",
                confidence=0.8,
                priority=3,
                attributes_used=["control_type", "name"]
            ))
        
        # 5. XPath生成
        xpath_candidates = self._xpath_generator.generate(feature, element_data)
        candidates.extend(xpath_candidates)
        
        # 6. 类名定位器（如果稳定）
        if feature.class_name and not self._is_dynamic_value(feature.class_name):
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.CLASS,
                strategy="类名定位",
                value=feature.class_name,
                confidence=0.7,
                priority=6,
                attributes_used=["class_name"]
            ))
        
        # 7. 图像匹配（CV模式）
        if element_data.get('screenshot') or element_data.get('cv_template'):
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.CV_IMAGE,
                strategy="图像识别",
                value="cv_template",
                confidence=0.75,
                priority=7,
                attributes_used=["screenshot"]
            ))
        
        # 使用AI模型评估稳定性
        for candidate in candidates:
            candidate.stability_score = self._stability_model.evaluate(feature, candidate)
        
        # 按稳定性评分降序排序
        candidates.sort(key=lambda x: (x.stability_score * -1, x.priority))
        
        return candidates
    
    def recommend_locator(self, element_data: Dict[str, Any]) -> Optional[LocatorCandidate]:
        """
        推荐最优定位器
        
        Args:
            element_data: 元素原始数据
            
        Returns:
            Optional[LocatorCandidate]: 最佳定位器，如果没有合适的返回None
        """
        candidates = self.generate_locators(element_data)
        
        if not candidates:
            return None
        
        # 选择稳定性评分最高的
        best = candidates[0]
        
        # 如果最佳候选稳定性太低，尝试生成XPath
        if best.stability_score < 0.5:
            logger.warning(f"最佳定位器稳定性较低({best.stability_score})，建议使用锚点定位")
        
        return best
    
    def generate_locator_suggestions(self, element_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        生成定位器建议列表（用于前端展示）
        
        Args:
            element_data: 元素原始数据
            
        Returns:
            List[Dict]: 定位器建议列表
        """
        candidates = self.generate_locators(element_data)
        
        suggestions = []
        for i, candidate in enumerate(candidates[:5], 1):  # 只返回前5个
            suggestion = {
                "id": f"locator_{i}",
                "rank": i,
                **candidate.to_dict(),
                "recommendation": self._get_recommendation_text(candidate),
            }
            suggestions.append(suggestion)
        
        return suggestions
    
    def find_similar_elements(self, sample_elements: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        分析相似元素，提取共同特征
        
        Args:
            sample_elements: 样本元素列表（至少2个）
            
        Returns:
            Dict: 相似元素规则和通用定位器
        """
        if len(sample_elements) < 2:
            return {"error": "需要至少2个样本元素"}
        
        # 提取所有元素的共同特征
        features = [self.analyze_element(e) for e in sample_elements]
        
        # 分析共同属性
        common_control_types = set(f.control_type for f in features)
        common_classes = set(f.class_name for f in features if f.class_name)
        common_parents = set(f.parent_type for f in features if f.parent_type)
        
        # 找到最大公共子结构
        common_attrs = {}
        
        # 检查所有元素是否都有相同的控件类型
        if len(common_control_types) == 1:
            common_attrs["control_type"] = list(common_control_types)[0]
        
        # 检查类名模式
        if common_classes:
            # 提取类名的公共部分
            class_patterns = self._extract_common_pattern([f.class_name for f in features])
            if class_patterns:
                common_attrs["class_pattern"] = class_patterns
        
        # 生成通用定位器
        generic_locator = self._generate_generic_locator(features, common_attrs)
        
        return {
            "sample_count": len(sample_elements),
            "common_attributes": common_attrs,
            "generic_locator": generic_locator,
            "can_batch_process": True,
            "confidence": self._calculate_similarity_confidence(features),
        }
    
    def _generate_composite_locator(self, feature: ElementFeature) -> Optional[LocatorCandidate]:
        """生成组合属性定位器"""
        attrs = []
        
        if feature.control_type:
            attrs.append(f"ControlType={feature.control_type}")
        
        if feature.name and len(feature.name) < 50 and not self._is_dynamic_value(feature.name):
            attrs.append(f"Name={feature.name}")
        
        if feature.automation_id and not feature.has_dynamic_id:
            attrs.append(f"AutomationId={feature.automation_id}")
        
        if len(attrs) >= 2:
            return LocatorCandidate(
                locator_type=LocatorType.COMPOSITE,
                strategy="多属性组合",
                value=" & ".join(attrs),
                confidence=0.88,
                priority=2,
                attributes_used=[a.split('=')[0] for a in attrs]
            )
        
        return None
    
    def _is_dynamic_value(self, value: str) -> bool:
        """检测值是否是动态生成的"""
        if not value:
            return False
        
        for pattern in self.DYNAMIC_PATTERNS:
            if re.match(pattern, value, re.IGNORECASE):
                return True
        
        return False
    
    def _contains_timestamp(self, value: str) -> bool:
        """检测值是否包含时间戳"""
        if not value:
            return False
        
        # 检测10-13位数字（Unix时间戳或毫秒时间戳）
        timestamps = re.findall(r'\d{10,13}', value)
        return len(timestamps) > 0
    
    def _get_recommendation_text(self, candidate: LocatorCandidate) -> str:
        """获取推荐文本说明"""
        if candidate.stability_score >= 0.9:
            return "⭐⭐⭐ 极稳定 - 推荐使用"
        elif candidate.stability_score >= 0.7:
            return "⭐⭐ 很稳定 - 推荐使用"
        elif candidate.stability_score >= 0.5:
            return "⭐ 较稳定 - 建议测试"
        else:
            return "⚠️ 稳定性较低 - 建议使用锚点定位"
    
    def _generate_generic_locator(self, features: List[ElementFeature], 
                                   common_attrs: Dict[str, Any]) -> Dict[str, Any]:
        """生成通用定位器（用于批量操作）"""
        locator = {
            "type": "generic",
            "strategy": "相似元素匹配",
        }
        
        if "control_type" in common_attrs:
            locator["control_type"] = common_attrs["control_type"]
        
        if "class_pattern" in common_attrs:
            locator["class_pattern"] = common_attrs["class_pattern"]
        
        # 分析名称模式
        names = [f.name for f in features if f.name]
        if names:
            common_name_part = self._extract_common_pattern(names)
            if common_name_part:
                locator["name_pattern"] = common_name_part
        
        return locator
    
    def _extract_common_pattern(self, values: List[str]) -> Optional[str]:
        """从多个值中提取公共模式"""
        if not values:
            return None
        
        # 简单实现：找到最长的公共前缀
        prefix = values[0]
        for value in values[1:]:
            while not value.startswith(prefix) and prefix:
                prefix = prefix[:-1]
        
        if len(prefix) >= 3:
            return prefix + "*"
        
        return None
    
    def _calculate_similarity_confidence(self, features: List[ElementFeature]) -> float:
        """计算相似元素识别的置信度"""
        if len(features) < 2:
            return 0.0
        
        # 计算控件类型一致性
        control_types = [f.control_type for f in features]
        type_consistency = len(set(control_types)) == 1
        
        # 计算类名相似度
        class_names = [f.class_name for f in features if f.class_name]
        class_similarity = 1.0 if len(set(class_names)) <= 1 else 0.5
        
        if type_consistency:
            return 0.85 + (class_similarity * 0.1)
        else:
            return 0.5


class StabilityHeuristicModel:
    """
    稳定性评估启发式模型
    
    基于规则和经验评估定位器的稳定性
    未来可替换为ML模型
    """
    
    def evaluate(self, feature: ElementFeature, candidate: LocatorCandidate) -> float:
        """
        评估定位器的稳定性
        
        Returns:
            float: 稳定性评分 (0-1)
        """
        score = candidate.confidence  # 基础置信度
        
        # 根据属性调整
        adjustments = []
        
        # 1. 检查是否使用了动态属性
        for attr in candidate.attributes_used:
            if attr == "automation_id" and feature.has_dynamic_id:
                adjustments.append(-0.4)
            if attr == "name" and feature.has_timestamp:
                adjustments.append(-0.3)
        
        # 2. 控件类型加分
        if feature.control_type in ['Button', 'Edit', 'MenuItem']:
            adjustments.append(0.05)
        
        # 3. 路径深度惩罚（太深的路径不稳定）
        if feature.path_depth > 6:
            adjustments.append(-0.1)
        
        # 4. XPath复杂度惩罚
        if candidate.locator_type == LocatorType.XPATH:
            xpath_complexity = candidate.value.count('/') + candidate.value.count('[')
            if xpath_complexity > 5:
                adjustments.append(-0.15)
        
        # 5. 兄弟元素数量（过多兄弟元素可能不稳定）
        if feature.sibling_count > 20:
            adjustments.append(-0.05)
        
        # 应用调整
        final_score = score + sum(adjustments)
        
        # 限制在0-1范围内
        return max(0.0, min(1.0, final_score))


class XPathGenerator:
    """XPath生成器"""
    
    def generate(self, feature: ElementFeature, 
                 element_data: Dict[str, Any]) -> List[LocatorCandidate]:
        """生成XPath候选定位器"""
        candidates = []
        
        # 获取元素路径
        path = element_data.get('path', '')
        
        if not path:
            return candidates
        
        # 1. 完整路径XPath
        if path:
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.XPATH,
                strategy="完整路径XPath",
                value=path,
                confidence=0.75,
                priority=4,
                attributes_used=["path"]
            ))
        
        # 2. 简化XPath（使用关键节点）
        simplified = self._simplify_xpath(path, feature)
        if simplified and simplified != path:
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.XPATH,
                strategy="简化XPath",
                value=simplified,
                confidence=0.65,
                priority=5,
                attributes_used=["path", "key_attributes"]
            ))
        
        # 3. 基于文本的XPath（如果名称稳定）
        if feature.name and not AILocatorEngine._is_dynamic_value_static(feature.name):
            text_xpath = f"//{feature.control_type}[contains(@Name, '{feature.name}')]"
            candidates.append(LocatorCandidate(
                locator_type=LocatorType.XPATH,
                strategy="文本包含XPath",
                value=text_xpath,
                confidence=0.7,
                priority=4,
                attributes_used=["name", "control_type"]
            ))
        
        return candidates
    
    def _simplify_xpath(self, path: str, feature: ElementFeature) -> str:
        """简化XPath路径"""
        # 简单实现：只保留最后3级和关键属性
        parts = path.split('/')
        
        if len(parts) <= 3:
            return path
        
        # 保留最后3级
        simplified = '/'.join(parts[-3:])
        
        return simplified
    
    @staticmethod
    def _is_dynamic_value_static(value: str) -> bool:
        """静态方法：检测动态值"""
        if not value:
            return False
        
        patterns = [
            r'^[a-f0-9]{8,}$',
            r'.*\d{10,}.*',
            r'.*[a-f0-9]{8}-[a-f0-9]{4}.*',
        ]
        
        for pattern in patterns:
            if re.match(pattern, value, re.IGNORECASE):
                return True
        
        return False


# 全局引擎实例
_ai_locator_engine = None

def get_ai_locator_engine() -> AILocatorEngine:
    """获取AI定位器引擎单例"""
    global _ai_locator_engine
    if _ai_locator_engine is None:
        _ai_locator_engine = AILocatorEngine()
    return _ai_locator_engine


# 便捷函数
def generate_smart_locators(element_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """生成智能定位器建议"""
    engine = get_ai_locator_engine()
    return engine.generate_locator_suggestions(element_data)

def recommend_best_locator(element_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """推荐最佳定位器"""
    engine = get_ai_locator_engine()
    locator = engine.recommend_locator(element_data)
    return locator.to_dict() if locator else None

def analyze_similar_elements(elements: List[Dict[str, Any]]) -> Dict[str, Any]:
    """分析相似元素"""
    engine = get_ai_locator_engine()
    return engine.find_similar_elements(elements)


if __name__ == "__main__":
    # 测试
    test_element = {
        "control_type": "Button",
        "automation_id": "btnLogin",
        "name": "登录",
        "class_name": "WindowsForms10.BUTTON.app.0.1394fa9",
        "path_depth": 4,
        "sibling_count": 5,
        "sibling_index": 2,
        "parent_type": "Panel",
        "bounding_rectangle": {"left": 100, "top": 200, "width": 80, "height": 30},
    }
    
    engine = AILocatorEngine()
    suggestions = engine.generate_locator_suggestions(test_element)
    
    print("=" * 60)
    print("AI智能定位器生成测试")
    print("=" * 60)
    print(f"\n元素信息: {test_element['control_type']} - {test_element['name']}")
    print(f"AutomationID: {test_element['automation_id']}")
    
    print("\n生成的定位器建议:")
    for s in suggestions:
        print(f"\n  [{s['rank']}] {s['strategy']}")
        print(f"      类型: {s['type']}")
        print(f"      值: {s['value']}")
        print(f"      稳定性: {s['stability_score']}")
        print(f"      推荐: {s['recommendation']}")
