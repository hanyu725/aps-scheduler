"""看板与报表 API"""
from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import ProductionOrder, ScheduleResult, Equipment
from schemas import DashboardSummary

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(db: Session = Depends(get_db)):
    # 待排产订单数
    pending_orders = db.query(ProductionOrder).filter(
        ProductionOrder.status == "待排产"
    ).count()

    # 今日已排产任务数（当天创建的排产结果）
    today = datetime.now().date()
    today_scheduled = db.query(ScheduleResult).filter(
        ScheduleResult.created_at >= datetime(today.year, today.month, today.day)
    ).count()

    # 设备利用率：已排产任务占用时长 / 设备可用时长（简化估算）
    equips = db.query(Equipment).all()
    total_capacity = sum(e.capacity for e in equips) or 1.0
    scheduled_minutes = db.query(ScheduleResult).count() * 10  # 单任务估算 10 分钟占用
    equipment_utilization = round(min(100.0, scheduled_minutes / total_capacity * 100), 1)

    # 按时交付率：已排产/生产中/已完成 订单占比
    total_orders = db.query(ProductionOrder).count() or 1
    on_time = db.query(ProductionOrder).filter(
        ProductionOrder.status.in_(["已排产", "生产中", "已完成"])
    ).count()
    on_time_rate = round(on_time / total_orders * 100, 1)

    return DashboardSummary(
        pending_orders=pending_orders,
        today_scheduled=today_scheduled,
        equipment_utilization=equipment_utilization,
        on_time_rate=on_time_rate,
    )
