"""前端错误日志上报模块"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from database import get_db
from models import ErrorLog

router = APIRouter(prefix="/api/error-logs", tags=["error-logs"])


class ErrorReport(BaseModel):
    source: str = "frontend"
    module: str = ""
    error_type: str = "Unknown"
    error_message: str
    stack_trace: Optional[str] = None


@router.post("")
def report_error(payload: ErrorReport, db: Session = Depends(get_db)):
    entry = ErrorLog(
        timestamp=datetime.now(),
        source=payload.source,
        module=payload.module,
        error_type=payload.error_type,
        error_message=payload.error_message,
        stack_trace=payload.stack_trace,
        resolved=False,
    )
    db.add(entry)
    db.commit()
    return {"ok": True, "id": entry.id}


@router.get("")
def list_errors(
    source: Optional[str] = Query(None),
    resolved: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(ErrorLog)
    if source:
        q = q.filter(ErrorLog.source == source)
    if resolved is not None:
        q = q.filter(ErrorLog.resolved == resolved)
    total = q.count()
    logs = q.order_by(ErrorLog.timestamp.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": l.id,
                "timestamp": l.timestamp.isoformat() if l.timestamp else None,
                "source": l.source,
                "module": l.module,
                "error_type": l.error_type,
                "error_message": l.error_message,
                "stack_trace": l.stack_trace,
                "resolved": l.resolved,
            }
            for l in logs
        ],
    }
