# -*- coding: utf-8 -*-
"""
元素稳定性评估器
评估元素定位规则在未来运行中的稳定程度

基于影刀RPA设计理念，实现：
1. 多维度稳定性评估
2. 动态属性检测
3. 历史失效模式学习
4. 稳定性评分与预警
"""

import re
import json
import hashlib
import logging
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class StabilityLevel(Enum):
    """稳定性等级"""
    EXCELLENT = "excellent"    # >= 0.9 极稳定
    GOOD = "good"              # 0.8-0.9 很稳定
    MODERATE = "moderate"      # 0.6-0.8 较稳定
    POOR = "poor"              # 0.4-0.6 稳定性低
    UNSTABLE = "unstable"      # < 0.4 极不稳定


@dataclass
class StabilityReport:
    """稳定性评估报告"""
    overall_score: float = 0.0  # 总体稳定性评分 (0-1)
    level: StabilityLevel = StabilityLevel.UNSTABLE
    risk_factors: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    attribute_stability: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": round(self.overall_score, 4),
            "level": self.level.value,
            "level_text": self._get_level_text(),
            "risk_factors": self.risk_factors,
            "recommendations": self.recommendations,
            "attribute_stability": self.attribute_stability,
        }
    
    def _get_level_text(self) -> str:
        """获取等级中文描述"""
        texts = {
            StabilityLevel.EXCELLENT: "⭐⭐⭐ 极稳定",
            StabilityLevel.GOOD: "⭐⭐ 很稳定",
            StabilityLevel.MODERATE: "⭐ 较稳定",
            StabilityLevel.POOR: "⚠️ 稳定性低",
            StabilityLevel.UNSTABLE: "❌ 极不稳定",
        }
        return texts.get(self.level, "未知")


class ElementStabilityEvaluator:
    """
    元素稳定性评估器
    
    评估维度：
    1. 属性稳定性 - 各属性值是否容易变化
    2. 结构稳定性 - 路径深度、层级关系
    3. 环境稳定性 - 分辨率、缩放、主题影响
    4. 历史稳定性 - 基于过往失效记录
    """
    
    # 高风险属性模式
    HIGH_RISK_PATTERNS = {
        "dynamic_id": [
            r'^[a-f0-9]{8,}$',  # 纯16进制
            r'id_\d{6,}',       # id_+数字
            r'\d{10,}',         # 时间戳
            r'^[a-z0-9]{16,}$', # 随机字符串
            r'guid|uuid',       # GUID/UUID
            r'temp|tmp|random', # 临时/随机标记
        ],
        "position_dependent": [
            r'index_\d+',       # 索引依赖
            r'pos-\d+',         # 位置标记
        ],
        "session_based": [
            r'session',
            r'token',
            r'auth',
        ]
    }
    
    # 属性权重（越靠前的越稳定）
    ATTRIBUTE_WEIGHTS = {
        "automation_id": 1.0,
        "name": 0.9,
        "control_type": 0.85,
        "class_name": 0.7,
        "help_text": 0.6,
        "accessibility_id": 0.95,
        "framework_id": 0.8,
        "index": 0.3,
        "position": 0.2,
    }
    
    def __init__(self):
        self._failure_history: Dict[str, List[datetime]] = {}  # 失效历史
        self._element_stats: Dict[str, Dict[str, Any]] = {}    # 元素统计
    
    def evaluate_element(self, element_data: Dict[str, Any],
                         locator_strategy: Optional[str] = None) -> StabilityReport:
        """
        评估元素的稳定性
        
        Args:
            element_data: 元素数据
            locator_strategy: 使用的定位策略（可选）
            
        Returns:
            StabilityReport: 稳定性评估报告
        """
        report = StabilityReport()
        scores = []
        
        # 1. 评估各属性的稳定性
        attr_scores = self._evaluate_attributes(element_data)
        report.attribute_stability = attr_scores
        
        # 2. 评估结构稳定性
        structure_score = self._evaluate_structure(element_data)
        scores.append(("结构稳定性", structure_score, 0.25))
        
        # 3. 评估动态性风险
        dynamic_score = self._evaluate_dynamic_risk(element_data, report)
        scores.append(("动态性风险", dynamic_score, 0.25))
        
        # 4. 评估环境稳定性
        environment_score = self._evaluate_environment(element_data)
        scores.append(("环境稳定性", environment_score, 0.15))
        
        # 5. 评估定位策略稳定性
        strategy_score = self._evaluate_strategy(element_data, locator_strategy)
        scores.append(("策略稳定性", strategy_score, 0.2))
        
        # 6. 检查历史失效记录
        history_score = self._evaluate_history(element_data)
        scores.append(("历史稳定性", history_score, 0.15))
        
        # 计算总体评分
        report.overall_score = sum(score * weight for _, score, weight in scores)
        
        # 确定等级
        report.level = self._get_stability_level(report.overall_score)
        
        # 生成建议
        report.recommendations = self._generate_recommendations(report, element_data)
        
        return report
    
    def _evaluate_attributes(self, element_data: Dict[str, Any]) -> Dict[str, float]:
        """评估各属性的稳定性"""
        scores = {}
        
        for attr_name, weight in self.ATTRIBUTE_WEIGHTS.items():
            value = element_data.get(attr_name, '')
            if not value:
                continue
            
            # 基础分数
            base_score = weight
            
            # 检查是否动态
            if self._is_dynamic_value(value):
                base_score *= 0.3  # 动态属性大幅降权
            
            # 检查值长度（太短的值可能不稳定）
            if len(str(value)) < 3:
                base_score *= 0.8
            
            # 检查是否包含特殊字符
            if re.search(r'[^\w\s\-\_]', str(value)):
                base_score *= 0.9
            
            scores[attr_name] = round(base_score, 4)
        
        return scores
    
    def _evaluate_structure(self, element_data: Dict[str, Any]) -> float:
        """评估结构稳定性"""
        scores = []
        
        # 路径深度评估
        path_depth = element_data.get('path_depth', 0)
        if path_depth <= 3:
            scores.append(1.0)
        elif path_depth <= 6:
            scores.append(0.8)
        elif path_depth <= 10:
            scores.append(0.6)
        else:
            scores.append(0.4)
        
        # 兄弟元素数量评估
        sibling_count = element_data.get('sibling_count', 0)
        if sibling_count <= 3:
            scores.append(1.0)
        elif sibling_count <= 10:
            scores.append(0.85)
        elif sibling_count <= 30:
            scores.append(0.7)
        else:
            scores.append(0.5)
        
        # 父节点稳定性
        parent_type = element_data.get('parent_type', '')
        stable_parents = ['Window', 'Panel', 'Group', 'Tab', 'Form']
        if parent_type in stable_parents:
            scores.append(0.9)
        else:
            scores.append(0.7)
        
        return sum(scores) / len(scores) if scores else 0.5
    
    def _evaluate_dynamic_risk(self, element_data: Dict[str, Any],
                                report: StabilityReport) -> float:
        """评估动态性风险"""
        risks = []
        
        # 检查各属性的动态性
        for attr_name in ['automation_id', 'name', 'class_name']:
            value = element_data.get(attr_name, '')
            if not value:
                continue
            
            risk_level = self._get_dynamic_risk_level(value)
            if risk_level > 0:
                risks.append({
                    "attribute": attr_name,
                    "value": value[:50],  # 截断
                    "risk_level": risk_level,
                    "reason": self._get_risk_reason(value)
                })
        
        report.risk_factors.extend(risks)
        
        # 计算风险分数（越高越好）
        if not risks:
            return 1.0
        
        avg_risk = sum(r["risk_level"] for r in risks) / len(risks)
        return max(0.0, 1.0 - avg_risk)
    
    def _evaluate_environment(self, element_data: Dict[str, Any]) -> float:
        """评估环境稳定性"""
        score = 1.0
        
        # 检查是否有截图支持CV模式（作为后备）
        if element_data.get('screenshot') or element_data.get('cv_template'):
            score += 0.1  # 有CV后备更稳定
        
        # 检查控件类型
        control_type = element_data.get('control_type', '')
        if control_type in ['Window', 'Pane', 'Group']:
            score -= 0.1  # 大容器容易受布局影响
        
        # 检查是否是可见元素
        if not element_data.get('is_visible', True):
            score -= 0.2
        
        return min(1.0, score)
    
    def _evaluate_strategy(self, element_data: Dict[str, Any],
                           strategy: Optional[str]) -> float:
        """评估定位策略稳定性"""
        if not strategy:
            return 0.7  # 默认策略
        
        # 不同策略的稳定性
        strategy_scores = {
            "automation_id": 0.95,
            "name": 0.85,
            "composite": 0.8,
            "xpath_short": 0.7,
            "xpath_full": 0.5,
            "class_name": 0.6,
            "index": 0.3,
            "cv_image": 0.75,
            "coordinate": 0.2,
        }
        
        return strategy_scores.get(strategy, 0.5)
    
    def _evaluate_history(self, element_data: Dict[str, Any]) -> float:
        """评估历史稳定性"""
        # 生成元素唯一标识
        element_id = self._get_element_id(element_data)
        
        if element_id not in self._failure_history:
            return 1.0  # 无历史记录，默认稳定
        
        failures = self._failure_history[element_id]
        
        # 计算最近30天的失败率
        recent_failures = len(failures)
        
        if recent_failures == 0:
            return 1.0
        elif recent_failures <= 2:
            return 0.8
        elif recent_failures <= 5:
            return 0.6
        else:
            return 0.3
    
    def _is_dynamic_value(self, value: str) -> bool:
        """检测值是否是动态的"""
        if not value:
            return False
        
        value_str = str(value).lower()
        
        # 检查所有高风险模式
        for category, patterns in self.HIGH_RISK_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, value_str, re.IGNORECASE):
                    return True
        
        return False
    
    def _get_dynamic_risk_level(self, value: str) -> float:
        """
        获取动态风险等级
        
        Returns:
            float: 风险等级 (0-1)，越高风险越大
        """
        if not value:
            return 0.0
        
        value_str = str(value).lower()
        
        # 检查动态ID模式（高风险）
        for pattern in self.HIGH_RISK_PATTERNS["dynamic_id"]:
            if re.search(pattern, value_str, re.IGNORECASE):
                return 0.8
        
        # 检查位置依赖（中风险）
        for pattern in self.HIGH_RISK_PATTERNS["position_dependent"]:
            if re.search(pattern, value_str, re.IGNORECASE):
                return 0.5
        
        # 检查会话相关（中低风险）
        for pattern in self.HIGH_RISK_PATTERNS["session_based"]:
            if re.search(pattern, value_str, re.IGNORECASE):
                return 0.4
        
        return 0.0
    
    def _get_risk_reason(self, value: str) -> str:
        """获取风险原因说明"""
        value_str = str(value).lower()
        
        if re.search(r'\d{10,}', value_str):
            return "可能包含时间戳"
        if re.search(r'^[a-f0-9]{8,}$', value_str):
            return "可能是随机生成的哈希值"
        if re.search(r'guid|uuid', value_str):
            return "GUID/UUID每次会话都会变化"
        if re.search(r'temp|tmp|random', value_str):
            return "临时/随机标记"
        if re.search(r'index_\d+|pos-\d+', value_str):
            return "依赖位置索引，布局变化时会失效"
        
        return "动态生成内容"
    
    def _get_stability_level(self, score: float) -> StabilityLevel:
        """根据分数确定稳定性等级"""
        if score >= 0.9:
            return StabilityLevel.EXCELLENT
        elif score >= 0.8:
            return StabilityLevel.GOOD
        elif score >= 0.6:
            return StabilityLevel.MODERATE
        elif score >= 0.4:
            return StabilityLevel.POOR
        else:
            return StabilityLevel.UNSTABLE
    
    def _generate_recommendations(self, report: StabilityReport,
                                   element_data: Dict[str, Any]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        # 基于风险因子的建议
        for risk in report.risk_factors:
            attr = risk["attribute"]
            if attr == "automation_id" and risk["risk_level"] > 0.5:
                recommendations.append(
                    f"⚠️ AutomationID '{risk['value']}' 是动态生成的，建议启用'锚点定位'模式"
                )
            elif attr == "name" and risk["risk_level"] > 0.5:
                recommendations.append(
                    f"⚠️ 元素名称可能动态变化，建议使用部分文本匹配或图像识别作为后备"
                )
        
        # 基于评分的建议
        if report.overall_score < 0.4:
            recommendations.append(
                "❌ 元素稳定性极低，强烈建议使用'锚点辅助定位'或'CV图像识别'模式"
            )
        elif report.overall_score < 0.6:
            recommendations.append(
                "⚠️ 元素稳定性较低，建议启用多属性组合定位器以提高容错能力"
            )
        
        # 基于结构稳定性的建议
        path_depth = element_data.get('path_depth', 0)
        if path_depth > 8:
            recommendations.append(
                f"📍 元素路径较深({path_depth}层)，建议使用'锚点元素'减少路径依赖"
            )
        
        # 基于环境稳定性的建议
        if not element_data.get('screenshot'):
            recommendations.append(
                "💡 建议捕获元素截图，启用CV模式作为后备定位方案"
            )
        
        # 如果没有问题，给出正面反馈
        if not recommendations and report.overall_score >= 0.8:
            recommendations.append(
                "✅ 元素稳定性良好，当前定位策略适合长期使用"
            )
        
        return recommendations[:5]  # 最多返回5条建议
    
    def _get_element_id(self, element_data: Dict[str, Any]) -> str:
        """生成元素唯一标识"""
        # 使用多个属性组合生成ID
        key_parts = [
            element_data.get('control_type', ''),
            element_data.get('automation_id', ''),
            element_data.get('name', '')[:20],
            str(element_data.get('class_name', '')),
        ]
        key_string = "|".join(key_parts)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def record_failure(self, element_data: Dict[str, Any],
                       failure_reason: str = ""):
        """
        记录元素失效
        
        Args:
            element_data: 元素数据
            failure_reason: 失效原因
        """
        element_id = self._get_element_id(element_data)
        
        if element_id not in self._failure_history:
            self._failure_history[element_id] = []
        
        self._failure_history[element_id].append(datetime.now())
        
        # 记录统计信息
        if element_id not in self._element_stats:
            self._element_stats[element_id] = {
                "total_failures": 0,
                "failure_reasons": [],
                "last_failure": None,
            }
        
        self._element_stats[element_id]["total_failures"] += 1
        if failure_reason:
            self._element_stats[element_id]["failure_reasons"].append(failure_reason)
        self._element_stats[element_id]["last_failure"] = datetime.now().isoformat()
        
        logger.warning(f"记录元素失效: {element_data.get('name', 'Unknown')}, 原因: {failure_reason}")
    
    def get_element_stats(self, element_data: Dict[str, Any]) -> Dict[str, Any]:
        """获取元素统计信息"""
        element_id = self._get_element_id(element_data)
        return self._element_stats.get(element_id, {
            "total_failures": 0,
            "failure_reasons": [],
            "last_failure": None,
        })


# 便捷函数
def evaluate_element_stability(element_data: Dict[str, Any],
                                strategy: Optional[str] = None) -> Dict[str, Any]:
    """
    评估元素稳定性
    
    便捷函数，快速获取稳定性报告
    """
    evaluator = ElementStabilityEvaluator()
    report = evaluator.evaluate_element(element_data, strategy)
    return report.to_dict()


def compare_stability(elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    比较多个元素的稳定性
    
    Args:
        elements: 元素列表
        
    Returns:
        按稳定性排序的元素列表
    """
    evaluator = ElementStabilityEvaluator()
    results = []
    
    for elem in elements:
        report = evaluator.evaluate_element(elem)
        results.append({
            "element": elem.get('name', 'Unknown'),
            "stability_score": report.overall_score,
            "level": report.level.value,
            **report.to_dict()
        })
    
    # 按稳定性降序排序
    results.sort(key=lambda x: x["stability_score"], reverse=True)
    return results


if __name__ == "__main__":
    # 测试
    test_elements = [
        {
            "control_type": "Button",
            "automation_id": "btnLogin",
            "name": "登录",
            "class_name": "Button",
            "path_depth": 4,
            "sibling_count": 3,
        },
        {
            "control_type": "Button",
            "automation_id": "btn_a7f3d9e2c1b5",
            "name": "提交",
            "class_name": "WindowsForms10.Button",
            "path_depth": 8,
            "sibling_count": 25,
        },
        {
            "control_type": "Edit",
            "automation_id": "",
            "name": "",
            "class_name": "Edit",
            "path_depth": 12,
            "sibling_count": 50,
        }
    ]
    
    print("=" * 70)
    print("元素稳定性评估测试")
    print("=" * 70)
    
    for i, elem in enumerate(test_elements, 1):
        print(f"\n测试元素 {i}:")
        print(f"  类型: {elem['control_type']}")
        print(f"  名称: {elem.get('name', 'N/A')}")
        print(f"  ID: {elem.get('automation_id', 'N/A')}")
        
        report = evaluate_element_stability(elem)
        
        print(f"\n  稳定性评分: {report['overall_score']}")
        print(f"  等级: {report['level_text']}")
        
        if report['risk_factors']:
            print(f"\n  风险因子:")
            for risk in report['risk_factors']:
                print(f"    - {risk['attribute']}: {risk['reason']}")
        
        print(f"\n  建议:")
        for rec in report['recommendations']:
            print(f"    {rec}")
        
        print("-" * 70)
