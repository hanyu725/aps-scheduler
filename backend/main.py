"""APS 排产系统后端入口"""
from fastapi import FastAPI, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from config import HOST, PORT
from database import init_db, get_db
from sqlalchemy.orm import Session
from seed_data import seed_rules, seed_demo_data

from routers import equipment, process, material, order, schedule, rules, dashboard, error_logs

app = FastAPI(title="APS排产系统", version="1.0.0")

# 项目根目录（backend的上级）
ROOT_DIR = Path(__file__).resolve().parent.parent

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由（必须在静态文件挂载之前）
app.include_router(equipment.router)
app.include_router(process.router)
app.include_router(material.router)
app.include_router(order.router)
app.include_router(schedule.router)
app.include_router(rules.router)
app.include_router(dashboard.router)
app.include_router(error_logs.router)


@app.on_event("startup")
def on_startup():
    init_db()
    seed_rules()
    seed_demo_data()


@app.get("/api/audit-logs")
def get_audit_logs(
    action: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    from models import AuditLog
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    q = q.order_by(AuditLog.created_at.desc())
    total = q.count()
    logs = q.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": l.id,
            "user_name": l.user_name,
            "action": l.action,
            "target_type": l.target_type,
            "target_id": l.target_id,
            "old_value": l.old_value,
            "new_value": l.new_value,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
        ]
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


# 挂载静态文件 — 纯静态前端（CDN Vue3 + Element Plus）
# 必须在所有 /api 路由注册之后，确保 API 路由优先匹配
frontend_dir = ROOT_DIR / "frontend" / "src"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT)
