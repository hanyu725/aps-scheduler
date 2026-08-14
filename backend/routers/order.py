"""生产订单 API"""
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from models import ProductionOrder, AuditLog
from schemas import ProductionOrderCreate, ProductionOrderUpdate, ProductionOrderResponse, AuditLogResponse
from utils.csv_utils import export_csv, parse_csv
from utils.audit import log_change, build_snapshot, build_diff

router = APIRouter(prefix="/api/orders", tags=["order"])

CSV_COLUMNS = ["ID", "订单号", "产品名称", "数量", "交期", "优先级", "客户等级", "状态", "创建时间"]

# ── 审计查询 ────────────────────────────────────────────

@router.get("/audit", response_model=list[AuditLogResponse])
def audit_orders(
    target_id: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog).filter(AuditLog.target_type == "order")
    if target_id:
        q = q.filter(AuditLog.target_id == target_id)
    return q.order_by(AuditLog.created_at.desc()).limit(500).all()


# ── CSV 导出 ────────────────────────────────────────────

@router.get("/export")
def export_orders(db: Session = Depends(get_db)):
    rows = db.query(ProductionOrder).order_by(ProductionOrder.id.asc()).all()
    data = [
        {
            "ID": obj.id,
            "订单号": obj.order_no,
            "产品名称": obj.product_name,
            "数量": obj.quantity,
            "交期": obj.delivery_date,
            "优先级": obj.priority,
            "客户等级": obj.customer_level,
            "状态": obj.status,
            "创建时间": obj.created_at,
        }
        for obj in rows
    ]
    return export_csv("orders.csv", data, CSV_COLUMNS)


# ── CSV 导入（错误友好化） ─────────────────────────────

REQUIRED_ORDER_COLS = ["订单号", "产品名称"]


@router.post("/import")
async def import_orders(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    request: Request = None,
):
    errors = []
    try:
        rows = await parse_csv(file)
    except Exception:
        return {"success": False, "errors": ["CSV 文件解析失败，请确认为 UTF-8 编码的 CSV 文件"]}

    if rows:
        missing = [c for c in REQUIRED_ORDER_COLS if c not in rows[0]]
        if missing:
            return {"success": False, "errors": [f"CSV 缺少必填列: {', '.join(missing)}"]}

    created, updated = 0, 0
    ip = request.client.host if request else None

    for idx, row in enumerate(rows, start=2):
        order_no = (row.get("订单号") or "").strip()
        if not order_no:
            errors.append(f"行{idx}: 订单号为空，已跳过")
            continue

        delivery_str = (row.get("交期") or "").strip()
        delivery_date = None
        if delivery_str:
            try:
                delivery_date = date.fromisoformat(delivery_str)
            except ValueError:
                errors.append(f"行{idx}: 交期「{delivery_str}」不是有效日期格式（YYYY-MM-DD）")
                continue

        try:
            quantity = int(float(row.get("数量") or 0))
        except (ValueError, TypeError):
            errors.append(f"行{idx}: 数量「{row.get('数量')}」不是有效数字")
            continue

        try:
            priority = int(float(row.get("优先级") or 5))
        except (ValueError, TypeError):
            errors.append(f"行{idx}: 优先级「{row.get('优先级')}」不是有效数字")
            continue

        fields = {
            "product_name": (row.get("产品名称") or "").strip(),
            "quantity": quantity,
            "delivery_date": delivery_date,
            "priority": priority,
            "customer_level": (row.get("客户等级") or "普通").strip() or "普通",
            "status": (row.get("状态") or "待排产").strip() or "待排产",
        }

        try:
            obj = db.query(ProductionOrder).filter(ProductionOrder.order_no == order_no).first()
            if obj:
                diff = build_diff(obj, fields)
                for k, v in fields.items():
                    setattr(obj, k, v)
                updated += 1
                log_change(db, "admin", "import_update", "order", str(obj.id), diff, ip)
            else:
                obj = ProductionOrder(order_no=order_no, **fields)
                db.add(obj)
                db.flush()
                created += 1
                log_change(db, "admin", "import_create", "order", str(obj.id), build_snapshot(obj), ip)
        except Exception as e:
            errors.append(f"行{idx}: 数据库写入失败 - {str(e)}")
            db.rollback()
            continue

    try:
        db.commit()
    except Exception as e:
        db.rollback()
        return {"success": False, "errors": [f"数据库提交失败: {str(e)}"]}

    result = {"success": True, "created": created, "updated": updated, "errors": errors}
    if errors and created == 0 and updated == 0:
        result["success"] = False
    return result


# ── CRUD ────────────────────────────────────────────────

@router.get("")
def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(ProductionOrder).order_by(ProductionOrder.id.asc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("", response_model=ProductionOrderResponse)
def create_order(
    payload: ProductionOrderCreate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    exists = db.query(ProductionOrder).filter(ProductionOrder.order_no == payload.order_no).first()
    if exists:
        raise HTTPException(400, "订单号已存在")
    obj = ProductionOrder(**payload.dict())
    db.add(obj)
    db.flush()
    ip = request.client.host if request else None
    log_change(db, "admin", "create", "order", str(obj.id), build_snapshot(obj), ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.put("/{order_id}", response_model=ProductionOrderResponse)
def update_order(
    order_id: int,
    payload: ProductionOrderUpdate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(ProductionOrder).filter(ProductionOrder.id == order_id).first()
    if not obj:
        raise HTTPException(404, "订单不存在")
    new_data = payload.dict(exclude_unset=True)
    diff = build_diff(obj, new_data)
    for k, v in new_data.items():
        setattr(obj, k, v)
    ip = request.client.host if request else None
    if diff:
        log_change(db, "admin", "update", "order", str(obj.id), diff, ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{order_id}")
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(ProductionOrder).filter(ProductionOrder.id == order_id).first()
    if not obj:
        raise HTTPException(404, "订单不存在")
    ip = request.client.host if request else None
    log_change(db, "admin", "delete", "order", str(obj.id), build_snapshot(obj), ip)
    db.delete(obj)
    db.commit()
    return {"ok": True, "deleted": order_id}
