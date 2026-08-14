"""R01~R22 排产规则默认配置（seed 数据来源）"""
import json
from datetime import datetime

from database import SessionLocal
from models import RuleConfig


def _jsonify(v):
    """将 dict/list 序列化为 JSON 字符串，其他类型原样返回"""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v

# R01~R22 默认规则定义
# rule_type: constraint(约束) / sorting(排序) / resource(资源) / optimization(优化)
RULES_DEFAULT = [
    {"rule_code": "R01", "rule_name": "订单优先级规则", "rule_type": "sorting",
     "params": {"priority_weight": 0.6, "due_tolerance_days": 3}, "priority": 95, "enabled": True},
    {"rule_code": "R02", "rule_name": "设备优选规则", "rule_type": "resource",
     "params": {"type_weight": 0.5}, "priority": 90, "enabled": True},
    {"rule_code": "R03", "rule_name": "工序顺序约束", "rule_type": "constraint",
     "params": {"min_gap_minutes": 0}, "priority": 88, "enabled": True},
    {"rule_code": "R04", "rule_name": "换型/换模时间规则", "rule_type": "constraint",
     "params": {"base_changeover_min": 30}, "priority": 70, "enabled": True},
    {"rule_code": "R05", "rule_name": "批量合并规则", "rule_type": "optimization",
     "params": {"merge_same_product": True}, "priority": 60, "enabled": False},
    {"rule_code": "R06", "rule_name": "齐套优先规则", "rule_type": "constraint",
     "params": {"kit_ratio_threshold": 0.9}, "priority": 85, "enabled": True},
    {"rule_code": "R07", "rule_name": "瓶颈设备均衡规则", "rule_type": "optimization",
     "params": {"load_upper_pct": 80}, "priority": 75, "enabled": True},
    {"rule_code": "R08", "rule_name": "班次约束规则", "rule_type": "constraint",
     "params": {"shift_hours": [["08:00", "20:00"]]}, "priority": 65, "enabled": True},
    {"rule_code": "R09", "rule_name": "人员技能约束", "rule_type": "constraint",
     "params": {"require_skill": False}, "priority": 55, "enabled": False},
    {"rule_code": "R10", "rule_name": "外协委外规则", "rule_type": "resource",
     "params": {"outsource_process_types": []}, "priority": 40, "enabled": False},
    {"rule_code": "R11", "rule_name": "交期倒排规则", "rule_type": "sorting",
     "params": {"buffer_factor": 0.1}, "priority": 80, "enabled": True},
    {"rule_code": "R12", "rule_name": "设备维护避让", "rule_type": "constraint",
     "params": {"avoid_maintain": True}, "priority": 78, "enabled": True},
    {"rule_code": "R13", "rule_name": "最小准备时间", "rule_type": "constraint",
     "params": {"min_prep_min": 10}, "priority": 68, "enabled": True},
    {"rule_code": "R14", "rule_name": "并行工序规则", "rule_type": "optimization",
     "params": {"parallel_groups": []}, "priority": 50, "enabled": False},
    {"rule_code": "R15", "rule_name": "成本优先规则", "rule_type": "optimization",
     "params": {"cost_weight": 0.3}, "priority": 45, "enabled": False},
    {"rule_code": "R16", "rule_name": "能耗约束", "rule_type": "constraint",
     "params": {"energy_upper": 100}, "priority": 42, "enabled": False},
    {"rule_code": "R17", "rule_name": "质量锁定", "rule_type": "constraint",
     "params": {"quality_map": {}}, "priority": 48, "enabled": False},
    {"rule_code": "R18", "rule_name": "插单优先级", "rule_type": "sorting",
     "params": {"preempt_threshold": 9}, "priority": 92, "enabled": True},
    {"rule_code": "R19", "rule_name": "库存缓冲规则", "rule_type": "optimization",
     "params": {"buffer_days": 2}, "priority": 38, "enabled": False},
    {"rule_code": "R20", "rule_name": "客户等级规则", "rule_type": "sorting",
     "params": {"level_weight": {"VIP": 1.0, "普通": 0.5}}, "priority": 82, "enabled": True},
    {"rule_code": "R21", "rule_name": "设备就近规则", "rule_type": "resource",
     "params": {"workshop_distance_weight": 0.2}, "priority": 58, "enabled": True},
    {"rule_code": "R22", "rule_name": "历史绩效规则", "rule_type": "optimization",
     "params": {"perf_weight": 0.3}, "priority": 52, "enabled": False},
]


def seed_rules():
    """首次初始化 22 项规则配置（已存在则跳过）"""
    db = SessionLocal()
    try:
        if db.query(RuleConfig).count() > 0:
            return
        for r in RULES_DEFAULT:
            db.add(RuleConfig(
                rule_code=r["rule_code"],
                rule_name=r["rule_name"],
                rule_type=r["rule_type"],
                params=_jsonify(r["params"]),
                priority=r["priority"],
                enabled=r["enabled"],
                version=1,
                updated_at=datetime.now(),
            ))
        db.commit()
    finally:
        db.close()
