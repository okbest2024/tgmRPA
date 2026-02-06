# -*- coding: utf-8 -*-
"""
锚点辅助定位系统
实现影刀RPA风格的锚点定位功能

核心概念：
- 锚点（Anchor）：一个相对稳定的邻近元素，用于辅助定位目标
- 相对位置：目标元素与锚点的相对关系（位置、距离、层级）
- 容错能力：当目标元素属性变化时，通过锚点+相对位置仍可找到

应用场景：
1. 目标元素自身属性不稳定（如动态ID）
2. 目标元素难以唯一标识
3. 目标元素文本内容经常变化
"""

import math
import json
import logging
import re
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class RelativePosition(Enum):
    """相对位置关系"""
    LEFT = "left"           # 锚点在目标左侧
    RIGHT = "right"         # 锚点在目标右侧
    ABOVE = "above"         # 锚点在目标上方
    BELOW = "below"         # 锚点在目标下方
    NEARBY = "nearby"       # 附近（距离较近）
    CONTAINER = "container" # 锚点是目标容器
    CHILD = "child"         # 目标是锚点的子元素
    SIBLING = "sibling"     # 同级元素


@dataclass
class AnchorInfo:
    """锚点信息"""
    element: Dict[str, Any]           # 锚点元素数据
    stability_score: float = 0.0      # 锚点稳定性评分
    distance_to_target: float = 0.0   # 与目标距离
    relative_pos: RelativePosition = RelativePosition.NEARBY
    confidence: float = 0.0           # 定位置信度
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "element": {
                "name": self.element.get('name', ''),
                "control_type": self.element.get('control_type', ''),
                "automation_id": self.element.get('automation_id', ''),
            },
            "stability_score": round(self.stability_score, 4),
            "distance": round(self.distance_to_target, 2),
            "relative_position": self.relative_pos.value,
            "confidence": round(self.confidence, 4),
        }


@dataclass
class AnchorLocatorConfig:
    """锚点定位器配置"""
    anchor: Dict[str, Any]            # 锚点元素
    target_relative_pos: RelativePosition  # 目标相对锚点的位置
    offset_x: int = 0                 # X方向偏移（像素）
    offset_y: int = 0                 # Y方向偏移（像素）
    max_search_distance: int = 200    # 最大搜索距离
    use_hierarchy: bool = True        # 是否使用层级关系
    fallback_to_cv: bool = True       # 失败时是否使用CV模式
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "anchor": self.anchor,
            "target_relative_position": self.target_relative_pos.value,
            "offset_x": self.offset_x,
            "offset_y": self.offset_y,
            "max_search_distance": self.max_search_distance,
            "use_hierarchy": self.use_hierarchy,
            "fallback_to_cv": self.fallback_to_cv,
        }


class AnchorLocator:
    """
    锚点辅助定位器
    
    功能：
    1. 智能推荐锚点
    2. 计算相对位置关系
    3. 基于锚点定位目标
    4. 多锚点融合定位
    """
    
    # 稳定锚点控件类型（优先级排序）
    STABLE_ANCHOR_TYPES = [
        "Window", "Pane", "Group", "Tab", "MenuBar",
        "ToolBar", "StatusBar", "Header", "Label",
    ]
    
    # 不稳定目标类型（需要锚点辅助）
    UNSTABLE_TARGET_INDICATORS = [
        "dynamic_id", "no_id", "frequently_changed",
    ]
    
    def __init__(self):
        self._min_anchor_stability = 0.7  # 锚点最小稳定性
    
    def recommend_anchors(self, target_element: Dict[str, Any],
                          candidate_elements: List[Dict[str, Any]],
                          max_anchors: int = 3) -> List[AnchorInfo]:
        """
        为目标元素推荐锚点
        
        Args:
            target_element: 目标元素
            candidate_elements: 候选锚点元素列表
            max_anchors: 返回的锚点数量
            
        Returns:
            List[AnchorInfo]: 推荐的锚点列表
        """
        anchors = []
        target_rect = target_element.get('bounding_rectangle', {})
        
        for candidate in candidate_elements:
            # 跳过目标元素自身
            if candidate == target_element:
                continue
            
            # 计算稳定性
            stability = self._calculate_anchor_stability(candidate)
            
            # 跳过不稳定的候选
            if stability < self._min_anchor_stability:
                continue
            
            # 计算相对位置
            relative_pos = self._calculate_relative_position(
                candidate.get('bounding_rectangle', {}),
                target_rect
            )
            
            # 计算距离
            distance = self._calculate_distance(
                candidate.get('bounding_rectangle', {}),
                target_rect
            )
            
            # 计算置信度
            confidence = self._calculate_anchor_confidence(
                stability, distance, relative_pos
            )
            
            anchor_info = AnchorInfo(
                element=candidate,
                stability_score=stability,
                distance_to_target=distance,
                relative_pos=relative_pos,
                confidence=confidence
            )
            
            anchors.append(anchor_info)
        
        # 按置信度排序
        anchors.sort(key=lambda a: a.confidence, reverse=True)
        
        return anchors[:max_anchors]
    
    def create_anchor_locator(self, target_element: Dict[str, Any],
                              anchor_element: Dict[str, Any]) -> AnchorLocatorConfig:
        """
        创建锚点定位器配置
        
        Args:
            target_element: 目标元素
            anchor_element: 锚点元素
            
        Returns:
            AnchorLocatorConfig: 定位器配置
        """
        # 计算相对位置
        relative_pos = self._calculate_relative_position(
            anchor_element.get('bounding_rectangle', {}),
            target_element.get('bounding_rectangle', {})
        )
        
        # 计算偏移量
        offset_x, offset_y = self._calculate_offset(
            anchor_element.get('bounding_rectangle', {}),
            target_element.get('bounding_rectangle', {})
        )
        
        # 分析是否需要层级关系
        use_hierarchy = self._should_use_hierarchy(target_element, anchor_element)
        
        return AnchorLocatorConfig(
            anchor=anchor_element,
            target_relative_pos=relative_pos,
            offset_x=offset_x,
            offset_y=offset_y,
            use_hierarchy=use_hierarchy
        )
    
    def locate_by_anchor(self, anchor_locator: AnchorLocatorConfig,
                         found_anchors: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        使用锚点定位目标元素
        
        Args:
            anchor_locator: 锚点定位器配置
            found_anchors: 找到的锚点元素列表（可能多个匹配）
            
        Returns:
            Optional[Dict]: 目标元素位置信息
        """
        if not found_anchors:
            return None
        
        # 使用第一个锚点（最匹配的）
        anchor = found_anchors[0]
        anchor_rect = anchor.get('bounding_rectangle', {})
        
        # 根据相对位置计算目标区域
        target_rect = self._calculate_target_rect(
            anchor_rect,
            anchor_locator.target_relative_pos,
            anchor_locator.offset_x,
            anchor_locator.offset_y
        )
        
        return {
            "found": True,
            "search_area": target_rect,
            "anchor_matched": anchor.get('name', ''),
            "relative_position": anchor_locator.target_relative_pos.value,
            "method": "anchor_based",
        }
    
    def analyze_anchor_necessity(self, target_element: Dict[str, Any]) -> Dict[str, Any]:
        """
        分析是否需要锚点辅助
        
        Args:
            target_element: 目标元素
            
        Returns:
            Dict: 分析结果和建议
        """
        reasons = []
        recommendation_score = 0.0
        
        # 检查1: 是否有稳定ID
        automation_id = target_element.get('automation_id', '')
        if not automation_id:
            reasons.append("元素没有AutomationID，建议启用锚点定位")
            recommendation_score += 0.3
        elif self._is_dynamic_id(automation_id):
            reasons.append(f"AutomationID '{automation_id}' 可能是动态生成的")
            recommendation_score += 0.4
        
        # 检查2: 控件类型
        control_type = target_element.get('control_type', '')
        if control_type in ['Pane', 'Custom', 'Group']:
            reasons.append(f"控件类型 '{control_type}' 较通用，难以唯一标识")
            recommendation_score += 0.2
        
        # 检查3: 路径深度
        path_depth = target_element.get('path_depth', 0)
        if path_depth > 8:
            reasons.append(f"元素路径较深({path_depth}层)，建议使用锚点减少路径依赖")
            recommendation_score += 0.2
        
        # 检查4: 名称稳定性
        name = target_element.get('name', '')
        if not name:
            reasons.append("元素没有名称/文本")
            recommendation_score += 0.2
        elif self._contains_variable_content(name):
            reasons.append(f"名称 '{name}' 可能包含可变内容")
            recommendation_score += 0.15
        
        # 检查5: 兄弟元素数量
        sibling_count = target_element.get('sibling_count', 0)
        if sibling_count > 20:
            reasons.append(f"同级元素较多({sibling_count}个)，索引定位不稳定")
            recommendation_score += 0.15
        
        # 判断是否需要锚点
        needs_anchor = recommendation_score >= 0.5
        
        return {
            "needs_anchor": needs_anchor,
            "recommendation_score": round(min(1.0, recommendation_score), 4),
            "reasons": reasons,
            "priority": "high" if recommendation_score >= 0.7 else (
                "medium" if recommendation_score >= 0.5 else "low"
            ),
            "suggestion": self._generate_suggestion(needs_anchor, reasons),
        }
    
    def find_multi_anchor_path(self, target_element: Dict[str, Any],
                                available_anchors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        构建多锚点定位路径
        
        从多个锚点到目标元素的定位链
        
        Args:
            target_element: 目标元素
            available_anchors: 可用锚点列表
            
        Returns:
            List[Dict]: 锚点定位链
        """
        # 筛选高质量锚点
        quality_anchors = [
            a for a in available_anchors
            if self._calculate_anchor_stability(a) >= 0.8
        ]
        
        if len(quality_anchors) < 2:
            # 锚点不足，返回单锚点方案
            return [{
                "type": "single_anchor",
                "anchors": quality_anchors[:1] if quality_anchors else [],
            }]
        
        # 按与目标的距离排序
        target_rect = target_element.get('bounding_rectangle', {})
        quality_anchors.sort(key=lambda a: self._calculate_distance(
            a.get('bounding_rectangle', {}), target_rect
        ))
        
        # 选择最近的两个锚点
        primary_anchor = quality_anchors[0]
        secondary_anchor = quality_anchors[1]
        
        # 计算三角定位
        anchor_chain = [
            {
                "step": 1,
                "type": "primary_anchor",
                "element": primary_anchor,
                "role": "主锚点 - 确定大致区域",
            },
            {
                "step": 2,
                "type": "secondary_anchor",
                "element": secondary_anchor,
                "role": "辅助锚点 - 精确定位",
            },
            {
                "step": 3,
                "type": "target",
                "element": target_element,
                "role": "目标元素",
                "location_method": "基于双锚点三角定位",
            }
        ]
        
        return anchor_chain
    
    def _calculate_anchor_stability(self, element: Dict[str, Any]) -> float:
        """计算锚点稳定性"""
        score = 0.5
        
        # 控件类型加分
        control_type = element.get('control_type', '')
        if control_type in self.STABLE_ANCHOR_TYPES:
            score += 0.3
        
        # 有稳定ID
        automation_id = element.get('automation_id', '')
        if automation_id and not self._is_dynamic_id(automation_id):
            score += 0.2
        
        # 有明确的名称
        name = element.get('name', '')
        if name and len(name) >= 3:
            score += 0.1
        
        return min(1.0, score)
    
    def _calculate_relative_position(self, anchor_rect: Dict[str, int],
                                      target_rect: Dict[str, int]) -> RelativePosition:
        """计算相对位置关系"""
        if not anchor_rect or not target_rect:
            return RelativePosition.NEARBY
        
        ax = anchor_rect.get('left', 0) + anchor_rect.get('width', 0) / 2
        ay = anchor_rect.get('top', 0) + anchor_rect.get('height', 0) / 2
        tx = target_rect.get('left', 0) + target_rect.get('width', 0) / 2
        ty = target_rect.get('top', 0) + target_rect.get('height', 0) / 2
        
        dx = tx - ax
        dy = ty - ay
        
        # 判断主要方向
        if abs(dx) > abs(dy):
            # 水平方向为主
            return RelativePosition.RIGHT if dx > 0 else RelativePosition.LEFT
        else:
            # 垂直方向为主
            return RelativePosition.BELOW if dy > 0 else RelativePosition.ABOVE
    
    def _calculate_distance(self, rect1: Dict[str, int], rect2: Dict[str, int]) -> float:
        """计算两个元素中心点的距离"""
        if not rect1 or not rect2:
            return float('inf')
        
        x1 = rect1.get('left', 0) + rect1.get('width', 0) / 2
        y1 = rect1.get('top', 0) + rect1.get('height', 0) / 2
        x2 = rect2.get('left', 0) + rect2.get('width', 0) / 2
        y2 = rect2.get('top', 0) + rect2.get('height', 0) / 2
        
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    
    def _calculate_offset(self, anchor_rect: Dict[str, int],
                          target_rect: Dict[str, int]) -> Tuple[int, int]:
        """计算偏移量"""
        if not anchor_rect or not target_rect:
            return (0, 0)
        
        offset_x = target_rect.get('left', 0) - anchor_rect.get('left', 0)
        offset_y = target_rect.get('top', 0) - anchor_rect.get('top', 0)
        
        return (offset_x, offset_y)
    
    def _calculate_anchor_confidence(self, stability: float,
                                      distance: float,
                                      relative_pos: RelativePosition) -> float:
        """计算锚点定位置信度"""
        # 稳定性权重
        stability_weight = stability * 0.5
        
        # 距离权重（越近越好）
        distance_score = max(0, 1 - distance / 300) * 0.3
        
        # 位置清晰度权重
        position_weight = 0.2 if relative_pos != RelativePosition.NEARBY else 0.1
        
        return stability_weight + distance_score + position_weight
    
    def _calculate_target_rect(self, anchor_rect: Dict[str, int],
                                relative_pos: RelativePosition,
                                offset_x: int, offset_y: int) -> Dict[str, int]:
        """根据锚点计算目标区域"""
        if not anchor_rect:
            return {}
        
        anchor_left = anchor_rect.get('left', 0)
        anchor_top = anchor_rect.get('top', 0)
        anchor_width = anchor_rect.get('width', 100)
        anchor_height = anchor_rect.get('height', 30)
        
        # 基于相对位置估算目标区域
        if relative_pos == RelativePosition.RIGHT:
            search_left = anchor_left + anchor_width
            search_top = anchor_top
        elif relative_pos == RelativePosition.LEFT:
            search_left = anchor_left - 150  # 假设目标宽度
            search_top = anchor_top
        elif relative_pos == RelativePosition.BELOW:
            search_left = anchor_left
            search_top = anchor_top + anchor_height
        elif relative_pos == RelativePosition.ABOVE:
            search_left = anchor_left
            search_top = anchor_top - 50
        else:
            search_left = anchor_left + offset_x
            search_top = anchor_top + offset_y
        
        return {
            "left": int(search_left),
            "top": int(search_top),
            "width": 200,  # 默认搜索宽度
            "height": 50,  # 默认搜索高度
        }
    
    def _should_use_hierarchy(self, target: Dict[str, Any],
                               anchor: Dict[str, Any]) -> bool:
        """判断是否使用层级关系"""
        target_path = target.get('path', '')
        anchor_path = anchor.get('path', '')
        
        if not target_path or not anchor_path:
            return False
        
        # 如果路径有公共前缀，说明有层级关系
        target_parts = target_path.split('/')
        anchor_parts = anchor_path.split('/')
        
        common_prefix_len = 0
        for i in range(min(len(target_parts), len(anchor_parts))):
            if target_parts[i] == anchor_parts[i]:
                common_prefix_len += 1
            else:
                break
        
        # 如果公共前缀超过2层，使用层级关系
        return common_prefix_len >= 2
    
    def _is_dynamic_id(self, value: str) -> bool:
        """检测ID是否是动态的"""
        if not value:
            return False
        
        # 检测动态模式
        patterns = [
            r'^[a-f0-9]{8,}$',
            r'\d{10,}',
            r'id_\d{6,}',
            r'guid|uuid',
            r'random|temp|dynamic',
        ]
        
        for pattern in patterns:
            if re.search(pattern, str(value), re.IGNORECASE):
                return True
        
        return False
    
    def _contains_variable_content(self, value: str) -> bool:
        """检测是否包含可变内容"""
        if not value:
            return False
        
        # 检测可能变化的数字、日期等
        patterns = [
            r'\d{1,2}/\d{1,2}/\d{2,4}',  # 日期
            r'\d{1,2}:\d{2}',             # 时间
            r'#\d+',                       # 编号
            r'\$[\d,.]+',                  # 金额
            r'\(\d+\)',                   # 数量
        ]
        
        for pattern in patterns:
            if re.search(pattern, str(value)):
                return True
        
        return False
    
    def _generate_suggestion(self, needs_anchor: bool, reasons: List[str]) -> str:
        """生成建议文本"""
        if not needs_anchor:
            return "✅ 元素自身稳定性较好，可直接使用标准定位器"
        
        if len(reasons) >= 3:
            return "❌ 元素稳定性较差，强烈建议使用锚点辅助定位"
        elif len(reasons) >= 2:
            return "⚠️ 元素存在一定不稳定性，建议使用锚点辅助定位"
        else:
            return "💡 可以考虑启用锚点定位以提高稳定性"


# 便捷函数
def recommend_anchors_for_element(target: Dict[str, Any],
                                   candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """为目标元素推荐锚点"""
    locator = AnchorLocator()
    anchors = locator.recommend_anchors(target, candidates)
    return [a.to_dict() for a in anchors]


def analyze_anchor_necessity(element: Dict[str, Any]) -> Dict[str, Any]:
    """分析是否需要锚点"""
    locator = AnchorLocator()
    return locator.analyze_anchor_necessity(element)


def create_anchor_based_locator(target: Dict[str, Any],
                                 anchor: Dict[str, Any]) -> Dict[str, Any]:
    """创建基于锚点的定位器"""
    locator = AnchorLocator()
    config = locator.create_anchor_locator(target, anchor)
    return config.to_dict()


if __name__ == "__main__":
    # 测试数据
    target = {
        "control_type": "Edit",
        "automation_id": "input_7f3a9c2e1b5d",
        "name": "",
        "class_name": "WindowsForms10.Edit",
        "bounding_rectangle": {"left": 300, "top": 200, "width": 150, "height": 25},
        "path_depth": 6,
        "sibling_count": 15,
    }
    
    candidates = [
        {
            "control_type": "Label",
            "automation_id": "lblUsername",
            "name": "用户名:",
            "class_name": "WindowsForms10.Label",
            "bounding_rectangle": {"left": 150, "top": 200, "width": 60, "height": 20},
        },
        {
            "control_type": "Group",
            "automation_id": "grpLogin",
            "name": "登录信息",
            "class_name": "WindowsForms10.Group",
            "bounding_rectangle": {"left": 100, "top": 150, "width": 400, "height": 150},
        },
        {
            "control_type": "Button",
            "automation_id": "btnSubmit",
            "name": "提交",
            "class_name": "WindowsForms10.Button",
            "bounding_rectangle": {"left": 300, "top": 280, "width": 80, "height": 30},
        },
    ]
    
    print("=" * 70)
    print("锚点辅助定位系统测试")
    print("=" * 70)
    
    # 分析是否需要锚点
    print("\n1. 分析锚点必要性:")
    necessity = analyze_anchor_necessity(target)
    print(f"   需要锚点: {necessity['needs_anchor']}")
    print(f"   推荐分数: {necessity['recommendation_score']}")
    print(f"   优先级: {necessity['priority']}")
    print(f"   原因:")
    for reason in necessity['reasons']:
        print(f"      - {reason}")
    print(f"   建议: {necessity['suggestion']}")
    
    # 推荐锚点
    print("\n2. 推荐锚点:")
    anchors = recommend_anchors_for_element(target, candidates)
    for i, anchor in enumerate(anchors, 1):
        print(f"   [{i}] {anchor['element']['name']} ({anchor['element']['control_type']})")
        print(f"       稳定性: {anchor['stability_score']}")
        print(f"       相对位置: {anchor['relative_position']}")
        print(f"       距离: {anchor['distance']}px")
        print(f"       置信度: {anchor['confidence']}")
    
    # 创建锚点定位器
    if anchors:
        print("\n3. 创建锚点定位器:")
        anchor_element = candidates[0]  # 使用第一个候选
        locator_config = create_anchor_based_locator(target, anchor_element)
        print(f"   相对位置: {locator_config['target_relative_position']}")
        print(f"   偏移: ({locator_config['offset_x']}, {locator_config['offset_y']})")
        print(f"   使用层级: {locator_config['use_hierarchy']}")
