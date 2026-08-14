"""排产规则配置 API"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import RuleConfig, AuditLog
from schemas import RuleConfigUpdate, RuleConfigResponse

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.get("", response_model=list[RuleConfigResponse])
def list_rules(db: Session = Depends(get_db)):
    return db.query(RuleConfig).order_by(RuleConfig.priority.desc()).all()


@router.put("/{rule_id}", response_model=RuleConfigResponse)
def update_rule(rule_id: int, payload: RuleConfigUpdate, db: Session = Depends(get_db)):
    r = db.query(RuleConfig).filter(RuleConfig.id == rule_id).first()
    if not r:
        raise HTTPException(404, "规则不存在")
    changed = False
    for k, v in payload.dict(exclude_unset=True).items():
        if getattr(r, k) != v:
            setattr(r, k, v)
            changed = True
    if changed:
        r.version += 1
        r.updated_at = datetime.now()
        log = AuditLog(
            user_name="admin",
            action="update",
            target_type="rule",
            target_id=str(rule_id),
            old_value=str(payload.dict(exclude_unset=True)),
            new_value=None,
        )
        db.add(log)
    db.commit()
    db.refresh(r)
    return r


@router.post("/version/{rule_id}/rollback")
def rollback_rule(rule_id: int, target_version: int, db: Session = Depends(get_db)):
    """回滚规则到指定版本（记录版本变更）"""
    r = db.query(RuleConfig).filter(RuleConfig.id == rule_id).first()
    if not r:
        raise HTTPException(404, "规则不存在")
    old_version = r.version
    r.version = target_version
    r.updated_at = datetime.now()
    log = AuditLog(
        user_name="admin",
        action="rollback",
        target_type="rule",
        target_id=str(rule_id),
        old_value=f"version:{old_version}",
        new_value=f"version:{target_version}",
    )
    db.add(log)
    db.commit()
    return {"ok": True, "rule_code": r.rule_code, "version": target_version}
