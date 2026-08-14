"""SQLAlchemy 数据模型定义"""
import datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from database import Base


def _now():
    return datetime.datetime.now()


class Equipment(Base):
    __tablename__ = "equipment"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True)
    name = Column(String(100))
    type = Column(String(50))
    status = Column(String(20), default="运行")
    capacity = Column(Float, default=0.0)
    workshop = Column(String(50), nullable=True)
    maintain_schedule = Column(Text, nullable=True)  # JSON 字符串
    available_hours = Column(Text, nullable=True)  # JSON 字符串
    created_at = Column(DateTime, default=_now)


class Process(Base):
    __tablename__ = "process"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True)
    name = Column(String(100))
    sequence = Column(Integer, default=0)
    required_equipment_type = Column(String(50))
    prep_time = Column(Float, default=0.0)
    process_time = Column(Float, default=0.0)
    dependencies = Column(Text, nullable=True)  # JSON 字符串
    is_parallel = Column(Boolean, default=False)
    product_type = Column(String(50), default="通用", index=True)
    created_at = Column(DateTime, default=_now)


class Material(Base):
    __tablename__ = "material"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True)
    name = Column(String(100))
    unit = Column(String(20), default="个")
    stock_qty = Column(Float, default=0.0)
    safety_stock = Column(Float, default=0.0)
    min_batch = Column(Float, default=0.0)
    max_batch = Column(Float, default=0.0)
    substitutes = Column(Text, nullable=True)  # JSON 字符串
    created_at = Column(DateTime, default=_now)


class Personnel(Base):
    __tablename__ = "personnel"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, index=True)
    name = Column(String(100))
    skills = Column(Text, nullable=True)  # JSON 字符串
    shift = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=_now)


class ProductionOrder(Base):
    __tablename__ = "production_order"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(50), unique=True, index=True)
    product_name = Column(String(100))
    quantity = Column(Integer, default=0)
    delivery_date = Column(Date, nullable=True)
    priority = Column(Integer, default=5)
    customer_level = Column(String(20), default="普通")
    product_type = Column(String(50), default="通用")
    status = Column(String(20), default="待排产")
    created_at = Column(DateTime, default=_now)

    boms = relationship("OrderBOM", back_populates="order", cascade="all, delete-orphan")
    schedules = relationship("ScheduleResult", back_populates="order", cascade="all, delete-orphan")


class OrderBOM(Base):
    __tablename__ = "order_bom"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("production_order.id"))
    material_code = Column(String(50))
    required_qty = Column(Float, default=0.0)

    order = relationship("ProductionOrder", back_populates="boms")


class ScheduleResult(Base):
    __tablename__ = "schedule_result"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("production_order.id"))
    process_id = Column(Integer, ForeignKey("process.id"))
    equipment_id = Column(Integer, ForeignKey("equipment.id"))
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    status = Column(String(20), default="已排产")
    version = Column(Integer, default=1)
    is_locked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_now)

    order = relationship("ProductionOrder", back_populates="schedules")


class RuleConfig(Base):
    __tablename__ = "rule_config"

    id = Column(Integer, primary_key=True, index=True)
    rule_code = Column(String(20), unique=True, index=True)
    rule_name = Column(String(100))
    rule_type = Column(String(20))  # constraint / sorting / resource / optimization
    params = Column(Text, nullable=True)  # JSON 字符串
    priority = Column(Integer, default=50)
    enabled = Column(Boolean, default=True)
    version = Column(Integer, default=1)
    updated_at = Column(DateTime, default=_now, onupdate=_now)


class ExceptionLog(Base):
    __tablename__ = "exception_log"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(50))
    description = Column(Text)
    affected_order_id = Column(Integer, nullable=True)
    impact = Column(Text, nullable=True)  # JSON 字符串
    status = Column(String(20), default="未处理")
    created_at = Column(DateTime, default=_now)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String(50))
    action = Column(String(50))
    target_type = Column(String(50))
    target_id = Column(String(50))
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=_now)


class ErrorLog(Base):
    __tablename__ = "error_log"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=_now)
    source = Column(String(50))
    module = Column(String(100))
    error_type = Column(String(100))
    error_message = Column(Text)
    stack_trace = Column(Text, nullable=True)
    resolved = Column(Boolean, default=False)
