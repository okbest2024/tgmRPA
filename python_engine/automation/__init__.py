# -*- coding: utf-8 -*-
"""
RPA自动化模块
提供桌面自动化、元素捕获、AI增强定位等功能
"""

# 基础自动化
from .desktop_automation import DesktopAutomation, WindowInfo

# 元素捕获
from .desktop_element_capturer import DesktopElementCapturer, DesktopElementInfo

# AI增强功能
from .ai_locator_engine import (
    AILocatorEngine,
    LocatorCandidate,
    LocatorType,
    ElementFeature,
    generate_smart_locators,
    recommend_best_locator,
    analyze_similar_elements,
)

from .stability_evaluator import (
    ElementStabilityEvaluator,
    StabilityReport,
    StabilityLevel,
    evaluate_element_stability,
    compare_stability,
)

from .similar_element_detector import (
    SimilarElementDetector,
    SimilarityMatch,
    GenericRule,
    detect_similar_elements,
    create_batch_locator,
    analyze_element_group,
)

from .anchor_locator import (
    AnchorLocator,
    AnchorInfo,
    AnchorLocatorConfig,
    RelativePosition,
    recommend_anchors_for_element,
    analyze_anchor_necessity,
    create_anchor_based_locator,
)

from .element_repair_engine import (
    ElementRepairEngine,
    RepairResult,
    RepairStrategy,
    repair_element,
    analyze_element_failure,
    get_repair_suggestions,
)

__all__ = [
    # 基础自动化
    'DesktopAutomation',
    'WindowInfo',
    
    # 元素捕获
    'DesktopElementCapturer',
    'DesktopElementInfo',
    
    # AI定位器
    'AILocatorEngine',
    'LocatorCandidate',
    'LocatorType',
    'ElementFeature',
    'generate_smart_locators',
    'recommend_best_locator',
    'analyze_similar_elements',
    
    # 稳定性评估
    'ElementStabilityEvaluator',
    'StabilityReport',
    'StabilityLevel',
    'evaluate_element_stability',
    'compare_stability',
    
    # 相似元素
    'SimilarElementDetector',
    'SimilarityMatch',
    'GenericRule',
    'detect_similar_elements',
    'create_batch_locator',
    'analyze_element_group',
    
    # 锚点定位
    'AnchorLocator',
    'AnchorInfo',
    'AnchorLocatorConfig',
    'RelativePosition',
    'recommend_anchors_for_element',
    'analyze_anchor_necessity',
    'create_anchor_based_locator',
    
    # 元素修复
    'ElementRepairEngine',
    'RepairResult',
    'RepairStrategy',
    'repair_element',
    'analyze_element_failure',
    'get_repair_suggestions',
]
