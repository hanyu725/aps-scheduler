"""工序定义 API"""
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from models import Process, AuditLog
from schemas import ProcessCreate, ProcessUpdate, ProcessResponse, AuditLogResponse
from utils.csv_utils import export_csv, parse_csv
from utils.audit import log_change, build_snapshot, build_diff

router = APIRouter(prefix="/api/processes", tags=["process"])

CSV_COLUMNS = ["ID", "工序编号", "名称", "顺序", "所需设备类型", "准备时间", "加工时间", "依赖工序", "是否并行", "创建时间"]

# ── 审计查询 ────────────────────────────────────────────

@router.get("/audit", response_model=list[AuditLogResponse])
def audit_processes(
    target_id: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog).filter(AuditLog.target_type == "process")
    if target_id:
        q = q.filter(AuditLog.target_id == target_id)
    return q.order_by(AuditLog.created_at.desc()).limit(500).all()


# ── CSV 导出 ────────────────────────────────────────────

@router.get("/export")
def export_processes(db: Session = Depends(get_db)):
    rows = db.query(Process).order_by(Process.sequence.asc()).all()
    data = [
        {
            "ID": obj.id,
            "工序编号": obj.code,
            "名称": obj.name,
            "顺序": obj.sequence,
            "所需设备类型": obj.required_equipment_type,
            "准备时间": obj.prep_time,
            "加工时间": obj.process_time,
            "依赖工序": obj.dependencies,
            "是否并行": "是" if obj.is_parallel else "否",
            "创建时间": obj.created_at,
        }
        for obj in rows
    ]
    return export_csv("processes.csv", data, CSV_COLUMNS)


# ── CSV 导入（错误友好化） ─────────────────────────────

REQUIRED_PROCESS_COLS = ["工序编号", "名称", "所需设备类型"]


@router.post("/import")
async def import_processes(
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
        missing = [c for c in REQUIRED_PROCESS_COLS if c not in rows[0]]
        if missing:
            return {"success": False, "errors": [f"CSV 缺少必填列: {', '.join(missing)}"]}

    created, updated = 0, 0
    ip = request.client.host if request else None

    for idx, row in enumerate(rows, start=2):
        code = (row.get("工序编号") or "").strip()
        if not code:
            errors.append(f"行{idx}: 工序编号为空，已跳过")
            continue

        try:
            sequence = int(float(row.get("顺序") or 0))
        except (ValueError, TypeError):
            errors.append(f"行{idx}: 顺序「{row.get('顺序')}」不是有效数字")
            continue

        try:
            prep_time = float(row.get("准备时间") or 0)
        except (ValueError, TypeError):
            errors.append(f"行{idx}: 准备时间「{row.get('准备时间')}」不是有效数字")
            continue

        try:
            process_time = float(row.get("加工时间") or 0)
        except (ValueError, TypeError):
            errors.append(f"行{idx}: 加工时间「{row.get('加工时间')}」不是有效数字")
            continue

        is_parallel_val = (row.get("是否并行") or "").strip()
        is_parallel = is_parallel_val in ("是", "1", "true", "True")

        fields = {
            "name": (row.get("名称") or "").strip(),
            "sequence": sequence,
            "required_equipment_type": (row.get("所需设备类型") or "").strip(),
            "prep_time": prep_time,
            "process_time": process_time,
            "dependencies": (row.get("依赖工序") or "").strip() or None,
            "is_parallel": is_parallel,
        }

        try:
            obj = db.query(Process).filter(Process.code == code).first()
            if obj:
                diff = build_diff(obj, fields)
                for k, v in fields.items():
                    setattr(obj, k, v)
                updated += 1
                log_change(db, "admin", "import_update", "process", str(obj.id), diff, ip)
            else:
                obj = Process(code=code, **fields)
                db.add(obj)
                db.flush()
                created += 1
                log_change(db, "admin", "import_create", "process", str(obj.id), build_snapshot(obj), ip)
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
def list_processes(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Process).order_by(Process.sequence.asc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("", response_model=ProcessResponse)
def create_process(
    payload: ProcessCreate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    exists = db.query(Process).filter(Process.code == payload.code).first()
    if exists:
        raise HTTPException(400, "工序编号已存在")
    obj = Process(**payload.dict())
    db.add(obj)
    db.flush()
    ip = request.client.host if request else None
    log_change(db, "admin", "create", "process", str(obj.id), build_snapshot(obj), ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.put("/{process_id}", response_model=ProcessResponse)
def update_process(
    process_id: int,
    payload: ProcessUpdate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(Process).filter(Process.id == process_id).first()
    if not obj:
        raise HTTPException(404, "工序不存在")
    new_data = payload.dict(exclude_unset=True)
    diff = build_diff(obj, new_data)
    for k, v in new_data.items():
        setattr(obj, k, v)
    ip = request.client.host if request else None
    if diff:
        log_change(db, "admin", "update", "process", str(obj.id), diff, ip)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{process_id}")
def delete_process(
    process_id: int,
    db: Session = Depends(get_db),
    request: Request = None,
):
    obj = db.query(Process).filter(Process.id == process_id).first()
    if not obj:
        raise HTTPException(404, "工序不存在")
    ip = request.client.host if request else None
    log_change(db, "admin", "delete", "process", str(obj.id), build_snapshot(obj), ip)
    db.delete(obj)
    db.commit()
    return {"ok": True, "deleted": process_id}
