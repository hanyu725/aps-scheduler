"""示例数据种子：设备 / 工序 / 物料 / 人员 / 订单"""
import json
from datetime import datetime, timedelta

from database import SessionLocal
from models import (
    Equipment,
    Process,
    Material,
    Personnel,
    ProductionOrder,
    OrderBOM,
)
from engine.rules_config import seed_rules


def _jsonify(v):
    """将 dict/list 序列化为 JSON 字符串，其他类型原样返回"""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v


def seed_demo_data():
    """插入示例数据（已存在则跳过）"""
    db = SessionLocal()
    try:
        if db.query(Equipment).count() > 0:
            return

        # ---- 5 台设备 ----
        equipments = [
            Equipment(code="EQ-001", name="冲压机01", type="冲压机", status="运行",
                      capacity=100.0, workshop="冲压车间",
                      maintain_schedule=json.dumps([]),
                      available_hours=json.dumps([["08:00", "20:00"]])),
            Equipment(code="EQ-002", name="冲压机02", type="冲压机", status="运行",
                      capacity=100.0, workshop="冲压车间",
                      maintain_schedule=json.dumps([]),
                      available_hours=json.dumps([["08:00", "20:00"]])),
            Equipment(code="EQ-003", name="CNC01", type="CNC", status="运行",
                      capacity=80.0, workshop="机加车间",
                      maintain_schedule=json.dumps([]),
                      available_hours=json.dumps([["08:00", "20:00"]])),
            Equipment(code="EQ-004", name="CNC02", type="CNC", status="运行",
                      capacity=80.0, workshop="机加车间",
                      maintain_schedule=json.dumps([]),
                      available_hours=json.dumps([["08:00", "20:00"]])),
            Equipment(code="EQ-005", name="注塑机01", type="注塑机", status="运行",
                      capacity=120.0, workshop="注塑车间",
                      maintain_schedule=json.dumps([]),
                      available_hours=json.dumps([["08:00", "20:00"]])),
        ]
        db.add_all(equipments)
        db.flush()

        # ---- 6 个工序（带依赖关系）----
        processes = [
            Process(code="PR-001", name="下料", sequence=1, required_equipment_type="冲压机",
                    prep_time=10.0, process_time=30.0, dependencies=json.dumps([]),
                    is_parallel=False),
            Process(code="PR-002", name="冲压", sequence=2, required_equipment_type="冲压机",
                    prep_time=15.0, process_time=45.0, dependencies=json.dumps(["PR-001"]),
                    is_parallel=False),
            Process(code="PR-003", name="CNC加工", sequence=3, required_equipment_type="CNC",
                    prep_time=20.0, process_time=50.0, dependencies=json.dumps(["PR-002"]),
                    is_parallel=False),
            Process(code="PR-004", name="热处理", sequence=4, required_equipment_type="CNC",
                    prep_time=10.0, process_time=40.0, dependencies=json.dumps(["PR-003"]),
                    is_parallel=False),
            Process(code="PR-005", name="注塑", sequence=5, required_equipment_type="注塑机",
                    prep_time=15.0, process_time=35.0, dependencies=json.dumps(["PR-004"]),
                    is_parallel=False),
            Process(code="PR-006", name="质检", sequence=6, required_equipment_type="注塑机",
                    prep_time=5.0, process_time=20.0, dependencies=json.dumps(["PR-005"]),
                    is_parallel=False),
        ]
        db.add_all(processes)
        db.flush()

        # ---- 8 个物料（带库存和替代料）----
        materials = [
            Material(code="MT-001", name="钢材", unit="kg", stock_qty=500.0,
                     safety_stock=100.0, min_batch=50.0, max_batch=1000.0,
                     substitutes=json.dumps(["MT-002"])),
            Material(code="MT-002", name="铝材", unit="kg", stock_qty=300.0,
                     safety_stock=80.0, min_batch=50.0, max_batch=800.0,
                     substitutes=json.dumps(["MT-001"])),
            Material(code="MT-003", name="塑料粒子", unit="kg", stock_qty=800.0,
                     safety_stock=150.0, min_batch=100.0, max_batch=2000.0,
                     substitutes=json.dumps([])),
            Material(code="MT-004", name="铜材", unit="kg", stock_qty=200.0,
                     safety_stock=50.0, min_batch=20.0, max_batch=500.0,
                     substitutes=json.dumps([])),
            Material(code="MT-005", name="不锈钢板", unit="kg", stock_qty=450.0,
                     safety_stock=100.0, min_batch=50.0, max_batch=1000.0,
                     substitutes=json.dumps(["MT-006"])),
            Material(code="MT-006", name="镀锌板", unit="kg", stock_qty=350.0,
                     safety_stock=80.0, min_batch=50.0, max_batch=900.0,
                     substitutes=json.dumps(["MT-005"])),
            Material(code="MT-007", name="橡胶件", unit="个", stock_qty=2000.0,
                     safety_stock=500.0, min_batch=100.0, max_batch=5000.0,
                     substitutes=json.dumps([])),
            Material(code="MT-008", name="标准件", unit="个", stock_qty=5000.0,
                     safety_stock=1000.0, min_batch=200.0, max_batch=10000.0,
                     substitutes=json.dumps([])),
        ]
        db.add_all(materials)
        db.flush()

        # ---- 2 个人员 ----
        personnel = [
            Personnel(code="P-001", name="张工", skills=json.dumps(["冲压", "CNC"]),
                      shift="早班"),
            Personnel(code="P-002", name="李工", skills=json.dumps(["注塑", "质检"]),
                      shift="晚班"),
        ]
        db.add_all(personnel)
        db.flush()

        # ---- 4 个生产订单（不同状态和优先级）----
        base = datetime.now()
        orders = [
            ProductionOrder(order_no="SO-2026-001", product_name="传动轴组件", quantity=100,
                            delivery_date=base + timedelta(days=5), priority=8,
                            customer_level="VIP", status="待排产"),
            ProductionOrder(order_no="SO-2026-002", product_name="支架焊接件", quantity=200,
                            delivery_date=base + timedelta(days=3), priority=9,
                            customer_level="普通", status="待排产"),
            ProductionOrder(order_no="SO-2026-003", product_name="精密法兰", quantity=50,
                            delivery_date=base + timedelta(days=7), priority=6,
                            customer_level="VIP", status="待排产"),
            ProductionOrder(order_no="SO-2026-004", product_name="注塑外壳", quantity=80,
                            delivery_date=base + timedelta(days=2), priority=10,
                            customer_level="普通", status="已排产"),
        ]
        db.add_all(orders)
        db.flush()

        # ---- 订单 BOM（用于齐套校验）----
        boms = [
            OrderBOM(order_id=orders[0].id, material_code="MT-001", required_qty=300.0),
            OrderBOM(order_id=orders[0].id, material_code="MT-008", required_qty=400.0),
            OrderBOM(order_id=orders[1].id, material_code="MT-002", required_qty=200.0),
            OrderBOM(order_id=orders[1].id, material_code="MT-007", required_qty=800.0),
            OrderBOM(order_id=orders[2].id, material_code="MT-005", required_qty=150.0),
            OrderBOM(order_id=orders[2].id, material_code="MT-008", required_qty=100.0),
            OrderBOM(order_id=orders[3].id, material_code="MT-003", required_qty=320.0),
            OrderBOM(order_id=orders[3].id, material_code="MT-007", required_qty=80.0),
        ]
        db.add_all(boms)
        db.commit()
    finally:
        db.close()


def seed_all():
    """初始化规则 + 示例数据"""
    seed_rules()
    seed_demo_data()
