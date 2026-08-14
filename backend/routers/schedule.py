"""排产计划 API"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from models import ScheduleResult, ProductionOrder, Process, Equipment
from schemas import ScheduleResultResponse, LockRequest, UnlockRequest
from engine.scheduler import Scheduler

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


@router.post("/run")
def run_schedule(db: Session = Depends(get_db)):
    scheduler = Scheduler(db)
    return scheduler.run()


@router.get("/results")
def get_results(
    version: Optional[int] = None,
    product_name: Optional[str] = Query(None, description="物料/产品名称筛选"),
    process: Optional[str] = Query(None, description="工序名称筛选"),
    equipment: Optional[str] = Query(None, description="设备名称筛选"),
    status: Optional[str] = Query(None, description="状态筛选"),
    is_locked: Optional[bool] = Query(None, description="锁定状态筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    # 基础查询
    q = db.query(ScheduleResult)
    if version is not None:
        q = q.filter(ScheduleResult.version == version)

    # 先查出符合条件的 schedule rows 的 ID
    # 预加载关联表以便 JOIN 筛选
    if product_name:
        order_ids = db.query(ProductionOrder.id).filter(
            ProductionOrder.product_name.contains(product_name)
        ).subquery()
        q = q.filter(ScheduleResult.order_id.in_(order_ids))
    if process:
        proc_ids = db.query(Process.id).filter(
            Process.name.contains(process)
        ).subquery()
        q = q.filter(ScheduleResult.process_id.in_(proc_ids))
    if equipment:
        eq_ids = db.query(Equipment.id).filter(
            Equipment.name.contains(equipment)
        ).subquery()
        q = q.filter(ScheduleResult.equipment_id.in_(eq_ids))
    if status is not None:
        q = q.filter(ScheduleResult.status == status)
    if is_locked is not None:
        q = q.filter(ScheduleResult.is_locked == is_locked)

    total = q.count()
    rows = q.order_by(ScheduleResult.id.asc()).offset((page - 1) * page_size).limit(page_size).all()

    # 预加载关联表数据
    order_ids = {r.order_id for r in rows}
    process_ids = {r.process_id for r in rows}
    equipment_ids = {r.equipment_id for r in rows}

    orders = {o.id: o for o in db.query(ProductionOrder).filter(ProductionOrder.id.in_(order_ids)).all()}
    procs = {p.id: p for p in db.query(Process).filter(Process.id.in_(process_ids)).all()}
    equips = {e.id: e for e in db.query(Equipment).filter(Equipment.id.in_(equipment_ids)).all()}

    items = []
    for r in rows:
        order = orders.get(r.order_id)
        proc = procs.get(r.process_id)
        eq = equips.get(r.equipment_id)
        items.append(ScheduleResultResponse(
            id=r.id,
            order_id=r.order_id,
            process_id=r.process_id,
            equipment_id=r.equipment_id,
            start_time=r.start_time,
            end_time=r.end_time,
            status=r.status,
            version=r.version,
            created_at=r.created_at,
            is_locked=bool(r.is_locked),
            order_no=order.order_no if order else None,
            product_name=order.product_name if order else None,
            process_name=proc.name if proc else None,
            equipment_name=eq.name if eq else None,
        ))
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("/lock")
def lock_schedule(body: LockRequest, db: Session = Depends(get_db)):
    if not body.ids:
        raise HTTPException(status_code=400, detail="ids 不能为空")
    rows = db.query(ScheduleResult).filter(ScheduleResult.id.in_(body.ids)).all()
    if not rows:
        raise HTTPException(status_code=404, detail="未找到匹配的排产记录")

    locked_count = 0
    order_ids = set()
    for r in rows:
        r.is_locked = True
        order_ids.add(r.order_id)
        locked_count += 1

    # 更新对应订单状态为"已锁定"
    if order_ids:
        db.query(ProductionOrder).filter(ProductionOrder.id.in_(order_ids)).update(
            {"status": "已锁定"}, synchronize_session=False
        )

    db.commit()
    return {"ok": True, "locked_count": locked_count}


@router.post("/unlock")
def unlock_schedule(body: UnlockRequest, db: Session = Depends(get_db)):
    if not body.confirm:
        raise HTTPException(status_code=400, detail="解锁操作需要确认")
    if not body.ids:
        raise HTTPException(status_code=400, detail="ids 不能为空")

    rows = db.query(ScheduleResult).filter(ScheduleResult.id.in_(body.ids)).all()
    if not rows:
        raise HTTPException(status_code=404, detail="未找到匹配的排产记录")

    unlocked_count = 0
    order_ids = set()
    for r in rows:
        r.is_locked = False
        order_ids.add(r.order_id)
        unlocked_count += 1

    # 恢复订单状态：检查该订单是否还有其他已锁定的排产记录，若无则恢复为"已排产"
    for oid in order_ids:
        still_locked = db.query(ScheduleResult).filter(
            ScheduleResult.order_id == oid,
            ScheduleResult.is_locked == True
        ).count()
        if still_locked == 0:
            db.query(ProductionOrder).filter(ProductionOrder.id == oid).update(
                {"status": "已排产"}, synchronize_session=False
            )

    db.commit()
    return {"ok": True, "unlocked_count": unlocked_count}


@router.get("/gantt")
def gantt_data(version: Optional[int] = None, db: Session = Depends(get_db)):
    """返回甘特图格式数据：[{equipment_name, tasks: [{schedule_id, order_no, process_name, start_time, end_time, status, is_locked}]}]"""
    q = db.query(ScheduleResult)
    if version is not None:
        q = q.filter(ScheduleResult.version == version)
    results = q.all()

    orders = {o.id: o for o in db.query(ProductionOrder).all()}
    procs = {p.id: p for p in db.query(Process).all()}
    equips = {e.id: e for e in db.query(Equipment).all()}

    grouped = {}
    for r in results:
        eq = equips.get(r.equipment_id)
        eq_name = eq.name if eq else f"设备#{r.equipment_id}"
        task = {
            "schedule_id": r.id,
            "order_no": orders.get(r.order_id).order_no if r.order_id in orders else "",
            "process_name": procs.get(r.process_id).name if r.process_id in procs else "",
            "start_time": r.start_time.isoformat() if r.start_time else None,
            "end_time": r.end_time.isoformat() if r.end_time else None,
            "status": r.status,
            "is_locked": bool(r.is_locked),
        }
        grouped.setdefault(eq_name, []).append(task)

    gantt = [
        {"equipment_name": name, "tasks": tasks}
        for name, tasks in grouped.items()
    ]
    return gantt
