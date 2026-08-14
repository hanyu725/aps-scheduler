"""物料主数据 API"""
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from models import Material, AuditLog
from schemas import MaterialCreate, MaterialUpdate, MaterialResponse, AuditLogResponse
from utils.csv_utils import export_csv, parse_csv
from utils.audit import log_change, build_snapshot, build_diff

router = APIRouter(prefix="/api/materials", tags=["material"])

CSV_COLUMNS = ["ID", "物料编号", "名称", "单位", "库存数量", "安全库存", "最小批次", "最大批次", "替代物料", "创建时间"]

# ── 审计查询 ────────────────────────────────────────────

@router.get("/audit", response_model=list[AuditLogResponse])
def audit_materials(
    target_id: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog).filter(AuditLog.target_type == "material")
    if target_id:
        q = q.filter(AuditLog.target_id == target_id)
    return q.order_by(AuditLog.created_at.desc()).limit(500).all()


# ── CSV 导出 ────────────────────────────────────────────

@router.get("/export")
def export_materials(db: Session = Depends(get_db)):
    rows = db.query(Material).order_by(Material.id.asc()).all()
    data = [
        {
            "ID": obj.id,
            "物料编号": obj.code,
            "名称": obj.name,
            "单位": obj.unit,
            "库存数量": obj.stock_qty,
            "安全库存": obj.safety_stock,
            "最小批次": obj.min_batch,
            "最大批次": obj.max_batch,
            "替代物料": obj.substitutes,
            "创建时间": obj.created_at,
        }
        for obj in rows
    ]
    return export_csv("materials.csv", data, CSV_COLUMNS)


# ── CSV 导入（错误友好化） ─────────────────────────────

REQUIRED_MATERIAL_COLS = ["物料编号", "名称"]


@router.post("/import")
async def import_materials(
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
        missing = [c for c in REQUIRED_MATERIAL_COLS if c not in rows[0]]
        if missing:
            return {"success": False, "errors": [f"CSV 缺少必填列: {', '.join(missing)}"]}

    created, updated = 0, 0
    ip = request.client.host if request else None

    for idx, row in enumerate(rows, start=2):
        code = (row.get("物料编号") or "").strip()
        if not code:
            errors.append(f"行{idx}: 物料编号为空，已跳过")
            continue

        num_fields = {
            "库存数量": ("stock_qty", row.get("库存数量")),
            "安全库存": ("safety_stock", row.get("安全库存")),
            "最小批次": ("min_batch", row.get("最小批次")),
            "最大批次": ("max_batch", row.get("最大批次")),
        }
        fields = {}
        err = False
        for label, (key, val) in num_fields.items():
            try:
                fields[key] = float(val or 0)
            except (ValueError, TypeError):
                errors.append(f"行{idx}: {label}「{val}」不是有效数字")
                err = True
                break
        if err:
            continue

        fields.update({
            "name": (row.get("名称") or "").strip(),
            "unit": (row.get("单位") or "个").strip() or "个",
            "substitutes": (row.get("替代物料") or "").strip() or None,
        })

        try:
            obj = db.query(Material).filter(Material.code == code).first()
            if obj:
                diff = build_diff(obj, fields)
                for k, v in fields.items():
                    setattr(obj, k, v)
                updated += 1
                log_change(db, "admin", "import_update", "material", str(obj.id), diff, ip)
            else:
                obj = Material(code=code, **fields)
                db.add(obj)
                db.flush()
                created += 1
                log_change(db, "admin", "import_create", "material", str(obj.id), build_snapshot(obj), ip)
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
def list_materials(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Material).order_by(Material.id.asc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("", response_model=MaterialResponse)
def create_material(
    payload: MaterialCreate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    exists = db.query(Material).filter(Material.code == payload.code).first()
    if exists:
        raise HTTPException(400, "物料编码已存在")
    obj = Material(**payload.dict())
    db.add(obj)
    db.flush()
    ip = request.client.host if request else None
    log_change(db, "admin", "create", "material", str(obj.id), build_snapshot(obj), ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.put("/{material_id}", response_model=MaterialResponse)
def update_material(
    material_id: int,
    payload: MaterialUpdate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(Material).filter(Material.id == material_id).first()
    if not obj:
        raise HTTPException(404, "物料不存在")
    new_data = payload.dict(exclude_unset=True)
    diff = build_diff(obj, new_data)
    for k, v in new_data.items():
        setattr(obj, k, v)
    ip = request.client.host if request else None
    if diff:
        log_change(db, "admin", "update", "material", str(obj.id), diff, ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{material_id}")
def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(Material).filter(Material.id == material_id).first()
    if not obj:
        raise HTTPException(404, "物料不存在")
    ip = request.client.host if request else None
    log_change(db, "admin", "delete", "material", str(obj.id), build_snapshot(obj), ip)
    db.delete(obj)
    db.commit()
    return {"ok": True, "deleted": material_id}
