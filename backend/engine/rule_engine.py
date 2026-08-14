"""规则引擎核心：加载规则、按优先级评分、返回排序后的候选设备"""
import json
from typing import List, Tuple

from models import RuleConfig


class RuleEngine:
    """可配置规则引擎

    从 RuleConfig 表加载所有 enabled=True 的规则，按 priority 降序排列。
    对候选设备列表逐个评分，返回排序后的 [(equipment_id, score), ...]。
    """

    def __init__(self, db):
        # 从数据库加载所有启用规则，按优先级降序
        self.rules = (
            db.query(RuleConfig)
            .filter(RuleConfig.enabled == True)  # noqa: E712
            .order_by(RuleConfig.priority.desc())
            .all()
        )

    def _load_params(self, rule: RuleConfig) -> dict:
        if not rule.params:
            return {}
        if isinstance(rule.params, dict):
            return rule.params
        try:
            return json.loads(rule.params)
        except (json.JSONDecodeError, TypeError):
            return {}

    def evaluate(self, order_info: dict, candidates: list) -> List[Tuple[int, float]]:
        """对候选设备列表逐个评分，返回按分数降序排列的 [(equipment_id, score), ...]

        order_info 字段约定：
            - customer_level: 客户等级
            - workshop: 订单所属车间（用于就近规则）
        candidates 元素为 Equipment ORM 对象。
        """
        scored = []
        for eq in candidates:
            score = self._score_equipment(eq, order_info)
            scored.append((eq.id, score))
        # 按分数降序；分数相同按设备 id 升序保证稳定
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored

    def _score_equipment(self, equipment, order_info: dict) -> float:
        """对单台设备按规则链累计评分（基础分 50，满足加分，不满足减分/过滤）"""
        score = 50.0
        for rule in self.rules:
            params = self._load_params(rule)
            code = rule.rule_code

            # R02 设备优选：候选设备类型匹配 -> 加分
            if code == "R02":
                if equipment.type == order_info.get("required_equipment_type"):
                    score += 20 * params.get("type_weight", 0.5)

            # R07 负荷均衡：当前负荷低 -> 加分
            elif code == "R07":
                load = order_info.get("equipment_load", {}).get(equipment.id, 0)
                upper = params.get("load_upper_pct", 80)
                if load < upper:
                    score += (upper - load) * 0.3
                else:
                    score -= 10  # 超过负荷上限减分

            # R12 设备维护避让：维护/维修中 -> 减分（严重）
            elif code == "R12":
                if equipment.status in ("维修", "停用"):
                    score -= 40

            # R20 客户等级：VIP 客户优先分配 -> 加分
            elif code == "R20":
                level_weight = params.get("level_weight", {})
                score += 10 * level_weight.get(order_info.get("customer_level", "普通"), 0.5)

            # R21 设备就近：同车间 -> 加分
            elif code == "R21":
                if equipment.workshop == order_info.get("workshop"):
                    score += 10 * params.get("workshop_distance_weight", 0.2)

            # R22 历史绩效：以产能近似绩效 -> 加分
            elif code == "R22":
                score += equipment.capacity * params.get("perf_weight", 0.3) * 0.1

        return max(0.0, min(100.0, score))
