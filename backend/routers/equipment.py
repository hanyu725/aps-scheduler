"""设备台账 API"""
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from models import Equipment, AuditLog
from schemas import EquipmentCreate, EquipmentUpdate, EquipmentResponse, AuditLogResponse
from utils.csv_utils import export_csv, parse_csv
from utils.audit import log_change, build_snapshot, build_diff

router = APIRouter(prefix="/api/equipment", tags=["equipment"])

CSV_COLUMNS = ["ID", "设备编号", "名称", "类型", "状态", "产能", "车间", "维护计划", "可用时段", "创建时间"]

# ── 审计查询 ────────────────────────────────────────────

@router.get("/audit", response_model=list[AuditLogResponse])
def audit_equipment(
    target_id: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog).filter(AuditLog.target_type == "equipment")
    if target_id:
        q = q.filter(AuditLog.target_id == target_id)
    return q.order_by(AuditLog.created_at.desc()).limit(500).all()


# ── CSV 导出 ────────────────────────────────────────────

@router.get("/export")
def export_equipment(db: Session = Depends(get_db)):
    rows = db.query(Equipment).order_by(Equipment.id.asc()).all()
    data = [
        {
            "ID": obj.id,
            "设备编号": obj.code,
            "名称": obj.name,
            "类型": obj.type,
            "状态": obj.status,
            "产能": obj.capacity,
            "车间": obj.workshop,
            "维护计划": obj.maintain_schedule,
            "可用时段": obj.available_hours,
            "创建时间": obj.created_at,
        }
        for obj in rows
    ]
    return export_csv("equipment.csv", data, CSV_COLUMNS)


# ── CSV 导入（错误友好化） ─────────────────────────────

REQUIRED_EQUIP_COLS = ["设备编号", "名称", "类型"]


@router.post("/import")
async def import_equipment(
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
        missing = [c for c in REQUIRED_EQUIP_COLS if c not in rows[0]]
        if missing:
            return {"success": False, "errors": [f"CSV 缺少必填列: {', '.join(missing)}"]}

    created, updated = 0, 0
    ip = request.client.host if request else None

    for idx, row in enumerate(rows, start=2):
        code = (row.get("设备编号") or "").strip()
        if not code:
            errors.append(f"行{idx}: 设备编号为空，已跳过")
            continue

        try:
            capacity = float(row.get("产能") or 0)
        except (ValueError, TypeError):
            errors.append(f"行{idx}: 产能「{row.get('产能')}」不是有效数字")
            continue

        fields = {
            "name": (row.get("名称") or "").strip(),
            "type": (row.get("类型") or "").strip(),
            "status": (row.get("状态") or "运行").strip() or "运行",
            "capacity": capacity,
            "workshop": (row.get("车间") or "").strip() or None,
            "maintain_schedule": (row.get("维护计划") or "").strip() or None,
            "available_hours": (row.get("可用时段") or "").strip() or None,
        }

        try:
            obj = db.query(Equipment).filter(Equipment.code == code).first()
            if obj:
                diff = build_diff(obj, fields)
                for k, v in fields.items():
                    setattr(obj, k, v)
                updated += 1
                log_change(db, "admin", "import_update", "equipment", str(obj.id), diff, ip)
            else:
                obj = Equipment(code=code, **fields)
                db.add(obj)
                db.flush()
                created += 1
                log_change(db, "admin", "import_create", "equipment", str(obj.id), build_snapshot(obj), ip)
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
def list_equipment(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Equipment).order_by(Equipment.id.asc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("", response_model=EquipmentResponse)
def create_equipment(
    payload: EquipmentCreate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    exists = db.query(Equipment).filter(Equipment.code == payload.code).first()
    if exists:
        raise HTTPException(400, "设备编号已存在")
    obj = Equipment(**payload.dict())
    db.add(obj)
    db.flush()
    ip = request.client.host if request else None
    log_change(db, "admin", "create", "equipment", str(obj.id), build_snapshot(obj), ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.put("/{equipment_id}", response_model=EquipmentResponse)
def update_equipment(
    equipment_id: int,
    payload: EquipmentUpdate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not obj:
        raise HTTPException(404, "设备不存在")
    new_data = payload.dict(exclude_unset=True)
    diff = build_diff(obj, new_data)
    for k, v in new_data.items():
        setattr(obj, k, v)
    ip = request.client.host if request else None
    if diff:
        log_change(db, "admin", "update", "equipment", str(obj.id), diff, ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{equipment_id}")
def delete_equipment(
    equipment_id: int,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(Equipment).filter(Equipment.id == equipment_id).first()
    if not obj:
        raise HTTPException(404, "设备不存在")
    ip = request.client.host if request else None
    log_change(db, "admin", "delete", "equipment", str(obj.id), build_snapshot(obj), ip)
    db.delete(obj)
    db.commit()
    return {"ok": True, "deleted": equipment_id}
