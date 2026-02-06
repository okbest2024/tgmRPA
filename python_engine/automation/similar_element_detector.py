# -*- coding: utf-8 -*-
"""
相似元素检测器
实现影刀RPA风格的相似元素捕获与批量操作

核心功能：
1. 相似元素识别（基于特征匹配）
2. 通用规则生成（抽象出匹配一组元素的规则）
3. 批量元素列表获取
4. 智能过滤与排序
"""

import re
import json
import logging
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from collections import Counter

logger = logging.getLogger(__name__)


@dataclass
class SimilarityMatch:
    """相似度匹配结果"""
    element: Dict[str, Any]
    similarity_score: float  # 0-1 相似度
    match_reasons: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "element": self.element,
            "similarity_score": round(self.similarity_score, 4),
            "match_reasons": self.match_reasons,
        }


@dataclass
class GenericRule:
    """通用匹配规则"""
    rule_type: str
    pattern: str
    confidence: float
    description: str
    filters: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_type": self.rule_type,
            "pattern": self.pattern,
            "confidence": round(self.confidence, 4),
            "description": self.description,
            "filters": self.filters,
        }


class SimilarElementDetector:
    """
    相似元素检测器
    
    实现影刀风格的相似元素捕获：
    - 通过多个样本元素分析共同特征
    - 生成通用匹配规则
    - 支持批量元素列表获取
    """
    
    def __init__(self):
        self._similarity_threshold = 0.6  # 最小相似度阈值
    
    def detect_similar_elements(self,
                                 sample_elements: List[Dict[str, Any]],
                                 all_elements: Optional[List[Dict[str, Any]]] = None
                                 ) -> Dict[str, Any]:
        """
        检测相似元素
        
        Args:
            sample_elements: 样本元素列表（至少2个）
            all_elements: 所有候选元素（可选，如果不提供只生成规则）
            
        Returns:
            Dict: 包含通用规则和匹配结果
        """
        if len(sample_elements) < 2:
            return {
                "success": False,
                "error": "需要至少2个样本元素来分析相似性",
                "generic_rule": None,
                "similar_elements": [],
            }
        
        # 1. 分析样本特征
        common_features = self._analyze_common_features(sample_elements)
        
        # 2. 生成通用规则
        generic_rules = self._generate_generic_rules(common_features, sample_elements)
        
        # 3. 选择最佳规则
        best_rule = self._select_best_rule(generic_rules)
        
        result = {
            "success": True,
            "sample_count": len(sample_elements),
            "common_features": common_features,
            "generic_rule": best_rule.to_dict() if best_rule else None,
            "all_rules": [r.to_dict() for r in generic_rules],
        }
        
        # 4. 如果提供了候选列表，执行匹配
        if all_elements:
            matches = self._find_matching_elements(best_rule, all_elements)
            result["similar_elements"] = [m.to_dict() for m in matches]
            result["match_count"] = len(matches)
        
        return result
    
    def _analyze_common_features(self, elements: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析样本元素的共同特征"""
        features = {
            "control_types": set(),
            "class_patterns": [],
            "name_patterns": [],
            "parent_types": set(),
            "common_attributes": {},
            "structure_similarity": 0.0,
        }
        
        # 收集所有值
        control_types = [e.get('control_type', '') for e in elements]
        class_names = [e.get('class_name', '') for e in elements if e.get('class_name')]
        names = [e.get('name', '') for e in elements if e.get('name')]
        parent_types = [e.get('parent_type', '') for e in elements if e.get('parent_type')]
        
        # 分析控件类型一致性
        features["control_types"] = list(set(control_types))
        features["same_control_type"] = len(features["control_types"]) == 1
        
        # 分析类名模式
        if class_names:
            class_pattern = self._extract_common_pattern(class_names)
            if class_pattern:
                features["class_patterns"].append(class_pattern)
        
        # 分析名称模式
        if names:
            name_pattern = self._extract_common_pattern(names)
            if name_pattern:
                features["name_patterns"].append(name_pattern)
            
            # 检查是否包含序号
            has_sequence = any(re.search(r'\d+', n) for n in names)
            features["has_sequence_numbers"] = has_sequence
        
        # 分析父节点类型
        features["parent_types"] = list(set(parent_types))
        
        # 计算结构相似度（路径深度、兄弟数量等）
        depths = [e.get('path_depth', 0) for e in elements]
        siblings = [e.get('sibling_count', 0) for e in elements]
        
        features["structure_similarity"] = self._calculate_structure_similarity(depths, siblings)
        features["avg_path_depth"] = sum(depths) / len(depths) if depths else 0
        
        # 找出所有元素都有的属性
        all_keys = [set(e.keys()) for e in elements]
        common_keys = all_keys[0].intersection(*all_keys[1:]) if len(all_keys) > 1 else set()
        
        for key in common_keys:
            values = [e.get(key) for e in elements]
            # 如果值都相同
            if len(set(str(v) for v in values)) == 1:
                features["common_attributes"][key] = values[0]
        
        return features
    
    def _generate_generic_rules(self, common_features: Dict[str, Any],
                                 samples: List[Dict[str, Any]]) -> List[GenericRule]:
        """基于共同特征生成通用规则"""
        rules = []
        
        # 规则1: 控件类型 + 类名模式
        if common_features.get("class_patterns"):
            for pattern in common_features["class_patterns"]:
                if common_features.get("same_control_type"):
                    control_type = common_features["control_types"][0]
                    rules.append(GenericRule(
                        rule_type="control_type_and_class",
                        pattern=f"{control_type}[class~='{pattern}']",
                        confidence=0.85,
                        description=f"匹配控件类型为'{control_type}'且类名包含'{pattern}'的元素",
                        filters={
                            "control_type": control_type,
                            "class_pattern": pattern,
                        }
                    ))
                else:
                    rules.append(GenericRule(
                        rule_type="class_pattern",
                        pattern=f"*[class~='{pattern}']",
                        confidence=0.75,
                        description=f"匹配类名包含'{pattern}'的元素",
                        filters={"class_pattern": pattern}
                    ))
        
        # 规则2: 控件类型 + 父节点类型
        if common_features.get("parent_types") and len(common_features["parent_types"]) == 1:
            parent_type = common_features["parent_types"][0]
            if common_features.get("same_control_type"):
                control_type = common_features["control_types"][0]
                rules.append(GenericRule(
                    rule_type="control_type_and_parent",
                    pattern=f"{parent_type}/{control_type}",
                    confidence=0.7,
                    description=f"匹配父节点为'{parent_type}'的'{control_type}'元素",
                    filters={
                        "control_type": control_type,
                        "parent_type": parent_type,
                    }
                ))
        
        # 规则3: 名称模式匹配
        if common_features.get("name_patterns"):
            for pattern in common_features["name_patterns"]:
                rules.append(GenericRule(
                    rule_type="name_pattern",
                    pattern=f"*[name~='{pattern}']",
                    confidence=0.7,
                    description=f"匹配名称包含'{pattern}'的元素",
                    filters={"name_pattern": pattern}
                ))
        
        # 规则4: 仅控件类型（最宽松）
        if common_features.get("same_control_type"):
            control_type = common_features["control_types"][0]
            rules.append(GenericRule(
                rule_type="control_type_only",
                pattern=f"{control_type}",
                confidence=0.6,
                description=f"匹配所有'{control_type}'类型的元素",
                filters={"control_type": control_type}
            ))
        
        # 规则5: 序列号检测（如果是序列化元素如Item1, Item2...）
        if common_features.get("has_sequence_numbers"):
            rules.append(GenericRule(
                rule_type="sequence_items",
                pattern="*[@sequence]",
                confidence=0.8,
                description="检测为序列化元素（如列表项），按索引匹配",
                filters={"has_sequence": True}
            ))
        
        # 按置信度排序
        rules.sort(key=lambda r: r.confidence, reverse=True)
        
        return rules
    
    def _select_best_rule(self, rules: List[GenericRule]) -> Optional[GenericRule]:
        """选择最佳规则"""
        if not rules:
            return None
        return rules[0]
    
    def _find_matching_elements(self, rule: GenericRule,
                                 candidates: List[Dict[str, Any]]) -> List[SimilarityMatch]:
        """根据规则查找匹配的元素"""
        if not rule:
            return []
        
        matches = []
        
        for element in candidates:
            score, reasons = self._calculate_match_score(element, rule)
            
            if score >= self._similarity_threshold:
                matches.append(SimilarityMatch(
                    element=element,
                    similarity_score=score,
                    match_reasons=reasons
                ))
        
        # 按相似度排序
        matches.sort(key=lambda m: m.similarity_score, reverse=True)
        
        return matches
    
    def _calculate_match_score(self, element: Dict[str, Any],
                                rule: GenericRule) -> Tuple[float, List[str]]:
        """计算元素与规则的匹配分数"""
        score = 0.0
        reasons = []
        filters = rule.filters
        
        # 控件类型匹配
        if "control_type" in filters:
            if element.get('control_type') == filters["control_type"]:
                score += 0.4
                reasons.append(f"控件类型匹配: {filters['control_type']}")
        
        # 类名模式匹配
        if "class_pattern" in filters:
            class_name = element.get('class_name', '')
            if filters["class_pattern"] in class_name:
                score += 0.3
                reasons.append(f"类名匹配模式: {filters['class_pattern']}")
        
        # 父节点类型匹配
        if "parent_type" in filters:
            if element.get('parent_type') == filters["parent_type"]:
                score += 0.2
                reasons.append(f"父节点类型匹配: {filters['parent_type']}")
        
        # 名称模式匹配
        if "name_pattern" in filters:
            name = element.get('name', '')
            if filters["name_pattern"] in name:
                score += 0.25
                reasons.append(f"名称匹配模式: {filters['name_pattern']}")
        
        # 序列号检测
        if "has_sequence" in filters:
            name = element.get('name', '')
            if re.search(r'\d+', name):
                score += 0.15
                reasons.append("包含序号")
        
        return min(1.0, score), reasons
    
    def _extract_common_pattern(self, values: List[str]) -> Optional[str]:
        """从多个字符串中提取共同模式"""
        if not values or len(values) < 2:
            return None
        
        # 找到最长公共前缀
        prefix = values[0]
        for value in values[1:]:
            while not value.startswith(prefix) and prefix:
                prefix = prefix[:-1]
        
        # 找到最长公共后缀
        suffix = values[0]
        for value in values[1:]:
            while not value.endswith(suffix) and suffix:
                suffix = suffix[1:]
        
        # 选择较长的模式
        if len(prefix) >= 4 and len(prefix) >= len(suffix):
            return prefix + "*"
        elif len(suffix) >= 4:
            return "*" + suffix
        
        # 如果没有明显公共前后缀，尝试提取单词模式
        words_list = [re.findall(r'[A-Z][a-z]+|[a-z]+', v) for v in values]
        if words_list and len(words_list) >= 2:
            common_words = set(words_list[0])
            for words in words_list[1:]:
                common_words &= set(words)
            
            if common_words:
                return ",".join(sorted(common_words))
        
        return None
    
    def _calculate_structure_similarity(self, depths: List[int],
                                         siblings: List[int]) -> float:
        """计算结构相似度"""
        if not depths:
            return 0.0
        
        # 深度方差
        avg_depth = sum(depths) / len(depths)
        depth_variance = sum((d - avg_depth) ** 2 for d in depths) / len(depths)
        depth_similarity = max(0, 1 - depth_variance / 10)
        
        # 兄弟数量方差
        if siblings:
            avg_siblings = sum(siblings) / len(siblings)
            sibling_variance = sum((s - avg_siblings) ** 2 for s in siblings) / len(siblings)
            sibling_similarity = max(0, 1 - sibling_variance / 50)
        else:
            sibling_similarity = 1.0
        
        return (depth_similarity + sibling_similarity) / 2
    
    def find_batch_elements(self, container_element: Dict[str, Any],
                            element_type: str = None,
                            filter_pattern: str = None) -> List[Dict[str, Any]]:
        """
        在容器中查找批量元素（如列表项）
        
        Args:
            container_element: 容器元素
            element_type: 目标元素类型
            filter_pattern: 过滤模式
            
        Returns:
            匹配的元素列表
        """
        # 这里需要实际获取子元素，暂时返回结构
        return {
            "container": container_element,
            "target_type": element_type,
            "filter_pattern": filter_pattern,
            "instruction": "请在容器元素中查找所有指定类型的子元素",
        }
    
    def create_batch_locator(self, sample_elements: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        创建批量定位器（用于循环操作）
        
        Args:
            sample_elements: 样本元素列表
            
        Returns:
            批量定位器配置
        """
        result = self.detect_similar_elements(sample_elements)
        
        if not result.get("success"):
            return result
        
        generic_rule = result.get("generic_rule")
        
        if not generic_rule:
            return {
                "success": False,
                "error": "无法生成通用规则",
            }
        
        return {
            "success": True,
            "batch_locator": {
                "type": "similar_elements",
                "rule": generic_rule,
                "description": f"批量匹配: {generic_rule.get('description')}",
                "usage": {
                    "loop_type": "for_each",
                    "index_variable": "current_index",
                    "element_variable": "current_element",
                },
            },
            "estimated_count": result.get("match_count", "unknown"),
        }


# 便捷函数
def detect_similar_elements(samples: List[Dict[str, Any]],
                            candidates: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """检测相似元素"""
    detector = SimilarElementDetector()
    return detector.detect_similar_elements(samples, candidates)


def create_batch_locator(samples: List[Dict[str, Any]]) -> Dict[str, Any]:
    """创建批量定位器"""
    detector = SimilarElementDetector()
    return detector.create_batch_locator(samples)


def analyze_element_group(elements: List[Dict[str, Any]]) -> Dict[str, Any]:
    """分析元素组特征"""
    detector = SimilarElementDetector()
    
    # 提取共同特征
    features = detector._analyze_common_features(elements)
    
    return {
        "element_count": len(elements),
        "is_similar_group": features.get("structure_similarity", 0) > 0.7,
        "common_control_type": features.get("same_control_type", False),
        "control_types": features.get("control_types", []),
        "avg_depth": features.get("avg_path_depth", 0),
        "has_sequence": features.get("has_sequence_numbers", False),
        "class_patterns": features.get("class_patterns", []),
        "name_patterns": features.get("name_patterns", []),
    }


if __name__ == "__main__":
    # 测试数据
    test_samples = [
        {
            "control_type": "ListItem",
            "name": "订单 #1001",
            "class_name": "WindowsForms10.ListItem",
            "automation_id": "order_1001",
            "path_depth": 5,
            "sibling_count": 10,
            "parent_type": "List",
        },
        {
            "control_type": "ListItem",
            "name": "订单 #1002",
            "class_name": "WindowsForms10.ListItem",
            "automation_id": "order_1002",
            "path_depth": 5,
            "sibling_count": 10,
            "parent_type": "List",
        },
        {
            "control_type": "ListItem",
            "name": "订单 #1003",
            "class_name": "WindowsForms10.ListItem",
            "automation_id": "order_1003",
            "path_depth": 5,
            "sibling_count": 10,
            "parent_type": "List",
        },
    ]
    
    print("=" * 70)
    print("相似元素检测测试")
    print("=" * 70)
    
    detector = SimilarElementDetector()
    result = detector.detect_similar_elements(test_samples)
    
    print(f"\n样本数量: {result['sample_count']}")
    print(f"共同特征:")
    
    features = result['common_features']
    print(f"  控件类型一致: {features.get('same_control_type')}")
    print(f"  控件类型: {features.get('control_types')}")
    print(f"  类名模式: {features.get('class_patterns')}")
    print(f"  名称模式: {features.get('name_patterns')}")
    print(f"  结构相似度: {features.get('structure_similarity'):.2f}")
    print(f"  包含序号: {features.get('has_sequence_numbers')}")
    
    print(f"\n生成的规则:")
    for rule in result['all_rules']:
        print(f"  [{rule['rule_type']}] {rule['description']}")
        print(f"    置信度: {rule['confidence']}")
        print(f"    模式: {rule['pattern']}")
    
    # 批量定位器测试
    print("\n" + "=" * 70)
    batch_result = create_batch_locator(test_samples)
    if batch_result.get('success'):
        print("批量定位器:")
        print(f"  {batch_result['batch_locator']['description']}")
