"""审计日志工具模块 — 记录 CRUD 操作的数据变更细节"""
import json
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from models import AuditLog


def _serialize(value) -> Optional[str]:
    """将任意值序列化为 JSON 字符串，无法序列化时回退为 str()。"""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return str(value)


def log_change(
    db: Session,
    user_name: str,
    action: str,
    target_type: str,
    target_id: str,
    changes: list[dict],
    ip_address: Optional[str] = None,
):
    """
    记录一条或多条审计日志。

    changes 格式：
        [{"field": "status", "old_value": "待排产", "new_value": "排产中"}, ...]

    当 changes 为空时，仍会记录一条 summary 日志（用于删除/创建的快照）。
    """
    if not changes:
        # 无字段级变更时，至少插入一条摘要记录
        log_entry = AuditLog(
            user_name=user_name,
            action=action,
            target_type=target_type,
            target_id=target_id,
            old_value=None,
            new_value=None,
            ip_address=ip_address,
        )
        db.add(log_entry)
    else:
        for ch in changes:
            log_entry = AuditLog(
                user_name=user_name,
                action=action,
                target_type=target_type,
                target_id=target_id,
                old_value=_serialize(ch.get("old_value")),
                new_value=_serialize(ch.get("new_value")),
                ip_address=ip_address,
            )
            db.add(log_entry)
    db.flush()  # 确保 ID 已生成但不提交（由调用方统一 commit）


def build_snapshot(obj, exclude_fields: tuple = ("created_at",)) -> list[dict]:
    """构建记录的字段快照，返回 changes 列表。用于创建/删除操作。"""
    changes = []
    for col in obj.__table__.columns:
        if col.name in exclude_fields:
            continue
        val = getattr(obj, col.name)
        changes.append({
            "field": col.name,
            "old_value": None,
            "new_value": val,
        })
    return changes


def build_diff(obj, new_data: dict) -> list[dict]:
    """对比新旧值，返回发生变化的字段列表。用于更新操作。"""
    changes = []
    for k, new_val in new_data.items():
        old_val = getattr(obj, k, None)
        if old_val != new_val and (old_val is not None or new_val is not None):
            changes.append({
                "field": k,
                "old_value": old_val,
                "new_value": new_val,
            })
    return changes
