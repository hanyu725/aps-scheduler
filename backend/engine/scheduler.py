"""排产调度器：读规则 -> 评分 -> 分配设备/时间槽 -> 生成排产结果"""
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any

from database import SessionLocal
from models import (
    ProductionOrder,
    Equipment,
    Process,
    Material,
    OrderBOM,
    ScheduleResult,
    RuleConfig,
    ExceptionLog,
)
from engine.rule_engine import RuleEngine


def _parse_hhmm(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _to_datetime(base: datetime, minutes_from_midnight: int) -> datetime:
    d = base.replace(hour=0, minute=0, second=0, microsecond=0)
    return d + timedelta(minutes=minutes_from_midnight)


class Scheduler:
    def __init__(self, db):
        self.db = db

    def run(self) -> Dict[str, Any]:
        db = self.db
        rule_engine = RuleEngine(db)

        # 1. 查询所有 status="待排产" 的订单，按 priority 降序
        orders = (
            db.query(ProductionOrder)
            .filter(ProductionOrder.status == "待排产")
            .order_by(ProductionOrder.priority.desc())
            .all()
        )

        # 2. 查询所有 status="运行" 的设备
        equipments = db.query(Equipment).filter(Equipment.status == "运行").all()
        equipment_by_id = {e.id: e for e in equipments}

        # 3. 物料主数据（用于齐套校验）
        materials = {m.code: m for m in db.query(Material).all()}

        # 设备负荷累计（分钟）与当日时间游标（从 08:00 起）
        equipment_load: Dict[int, int] = {e.id: 0 for e in equipments}
        equipment_cursor: Dict[int, int] = {e.id: _parse_hhmm("08:00") for e in equipments}
        now = datetime.now()
        shift_end = _parse_hhmm("20:00")

        # 加载已锁定的排产结果，将其时间占用纳入 equipment_cursor
        locked_results = db.query(ScheduleResult).filter(ScheduleResult.is_locked == True).all()
        for lr in locked_results:
            if lr.equipment_id in equipment_cursor and lr.end_time is not None:
                # 将游标推到已锁定任务结束时间之后
                locked_end_hh = lr.end_time.hour
                locked_end_mm = lr.end_time.minute
                # 以 now 为基准日计算分钟偏移
                locked_end_min = (lr.end_time - now.replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds() / 60
                if locked_end_min > equipment_cursor[lr.equipment_id]:
                    equipment_cursor[lr.equipment_id] = int(locked_end_min)
                # 累计负荷
                if lr.start_time is not None:
                    duration = (lr.end_time - lr.start_time).total_seconds() / 60
                    equipment_load[lr.equipment_id] += int(duration)

        # 计算当前排产版本号
        last = db.query(ScheduleResult).order_by(ScheduleResult.version.desc()).first()
        new_version = (last.version + 1) if last else 1

        scheduled_count = 0
        results = []

        for order in orders:
            # 5. 齐套校验：物料库存 >= 需求
            kit_ok, kit_ratio = self._check_kit(db, order, materials)
            if not kit_ok:
                db.add(ExceptionLog(
                    type="物料短缺",
                    description=f"订单 {order.order_no} 齐套率 {kit_ratio:.0%} 低于阈值，跳过排产",
                    affected_order_id=order.id,
                    impact=json.dumps({"kit_ratio": round(kit_ratio, 2)}),
                    status="未处理",
                ))
                continue

            # 4. 按订单产品类型过滤工序（产品类型匹配或通用工序）
            processes = db.query(Process).filter(
                (Process.product_type == order.product_type) | (Process.product_type == "通用")
            ).order_by(Process.sequence.asc()).all()

            prev_end = None
            order_scheduled = True
            for proc in processes:
                # 候选设备：类型匹配的运行设备
                candidates = [e for e in equipments
                              if e.type == proc.required_equipment_type]
                if not candidates:
                    candidates = list(equipments)

                order_info = {
                    "required_equipment_type": proc.required_equipment_type,
                    "customer_level": order.customer_level,
                    "workshop": None,
                    "equipment_load": equipment_load,
                }
                # 6. 调用规则引擎评分
                ranked = rule_engine.evaluate(order_info, candidates)
                if not ranked:
                    order_scheduled = False
                    break

                best_id = ranked[0][0]
                eq = equipment_by_id.get(best_id)
                if eq is None:
                    order_scheduled = False
                    break

                # 7. 计算 start_time / end_time
                start_min = max(equipment_cursor[eq.id], _parse_hhmm("08:00"))
                if prev_end is not None:
                    start_min = max(start_min, prev_end)
                start_min += proc.prep_time
                end_min = start_min + proc.process_time

                # 跨日处理：超过 20:00 顺延到次日 08:00
                if end_min > shift_end:
                    start_min = _parse_hhmm("08:00") + 1440
                    end_min = start_min + proc.prep_time + proc.process_time

                start_dt = _to_datetime(now, start_min)
                end_dt = _to_datetime(now, end_min)
                equipment_cursor[eq.id] = end_min
                equipment_load[eq.id] += int(proc.prep_time + proc.process_time)
                prev_end = end_min

                # 8. 写入 ScheduleResult
                db.add(ScheduleResult(
                    order_id=order.id,
                    process_id=proc.id,
                    equipment_id=eq.id,
                    start_time=start_dt,
                    end_time=end_dt,
                    status="已排产",
                    version=new_version,
                ))
                results.append({
                    "order": order.order_no,
                    "process": proc.name,
                    "equipment": eq.name,
                })

            if order_scheduled:
                # 9. 更新订单状态为"已排产"
                order.status = "已排产"
                scheduled_count += 1

        db.commit()
        message = f"排产完成：成功 {scheduled_count} 单，共处理 {len(orders)} 单"
        return {
            "scheduled_count": scheduled_count,
            "total_orders": len(orders),
            "version": new_version,
            "message": message,
            "results": results,
        }

    def _check_kit(self, db, order, materials) -> (bool, float):
        """物料齐套校验：库存 >= 需求。返回 (是否通过, 齐套率)"""
        boms = db.query(OrderBOM).filter(OrderBOM.order_id == order.id).all()
        if not boms:
            return True, 1.0
        total = len(boms)
        ok = 0
        for b in boms:
            m = materials.get(b.material_code)
            if m and m.stock_qty >= b.required_qty:
                ok += 1
        ratio = ok / total if total else 1.0
        return ratio >= 0.9, ratio
