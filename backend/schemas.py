"""Pydantic 数据校验模型（Create / Update / Response）"""
from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict


# ---------- Equipment ----------
class EquipmentBase(BaseModel):
    code: str
    name: str
    type: str
    status: str = "运行"
    capacity: float = 0.0
    workshop: Optional[str] = None
    maintain_schedule: Optional[Any] = None
    available_hours: Optional[Any] = None


class EquipmentCreate(EquipmentBase):
    pass


class EquipmentUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    capacity: Optional[float] = None
    workshop: Optional[str] = None
    maintain_schedule: Optional[Any] = None
    available_hours: Optional[Any] = None


class EquipmentResponse(EquipmentBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Process ----------
class ProcessBase(BaseModel):
    code: str
    name: str
    sequence: int = 0
    required_equipment_type: str
    prep_time: float = 0.0
    process_time: float = 0.0
    dependencies: Optional[Any] = None
    is_parallel: bool = False


class ProcessCreate(ProcessBase):
    pass


class ProcessUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    sequence: Optional[int] = None
    required_equipment_type: Optional[str] = None
    prep_time: Optional[float] = None
    process_time: Optional[float] = None
    dependencies: Optional[Any] = None
    is_parallel: Optional[bool] = None


class ProcessResponse(ProcessBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Material ----------
class MaterialBase(BaseModel):
    code: str
    name: str
    unit: str = "个"
    stock_qty: float = 0.0
    safety_stock: float = 0.0
    min_batch: float = 0.0
    max_batch: float = 0.0
    substitutes: Optional[Any] = None


class MaterialCreate(MaterialBase):
    pass


class MaterialUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    unit: Optional[str] = None
    stock_qty: Optional[float] = None
    safety_stock: Optional[float] = None
    min_batch: Optional[float] = None
    max_batch: Optional[float] = None
    substitutes: Optional[Any] = None


class MaterialResponse(MaterialBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Personnel ----------
class PersonnelBase(BaseModel):
    code: str
    name: str
    skills: Optional[Any] = None
    shift: Optional[str] = None


class PersonnelCreate(PersonnelBase):
    pass


class PersonnelUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    skills: Optional[Any] = None
    shift: Optional[str] = None


class PersonnelResponse(PersonnelBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- ProductionOrder ----------
class ProductionOrderBase(BaseModel):
    order_no: str
    product_name: str
    quantity: int = 0
    delivery_date: Optional[date] = None
    priority: int = 5
    customer_level: str = "普通"
    status: str = "待排产"


class ProductionOrderCreate(ProductionOrderBase):
    pass


class ProductionOrderUpdate(BaseModel):
    order_no: Optional[str] = None
    product_name: Optional[str] = None
    quantity: Optional[int] = None
    delivery_date: Optional[date] = None
    priority: Optional[int] = None
    customer_level: Optional[str] = None
    status: Optional[str] = None


class ProductionOrderResponse(ProductionOrderBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- OrderBOM ----------
class OrderBOMBase(BaseModel):
    order_id: int
    material_code: str
    required_qty: float = 0.0


class OrderBOMCreate(OrderBOMBase):
    pass


class OrderBOMResponse(OrderBOMBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


# ---------- ScheduleResult ----------
class ScheduleResultBase(BaseModel):
    order_id: int
    process_id: int
    equipment_id: int
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: str = "已排产"
    version: int = 1


class ScheduleResultCreate(ScheduleResultBase):
    pass


class ScheduleResultResponse(ScheduleResultBase):
    id: int
    created_at: datetime
    is_locked: bool = False
    order_no: Optional[str] = None
    product_name: Optional[str] = None
    process_name: Optional[str] = None
    equipment_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class LockRequest(BaseModel):
    ids: list[int]


class UnlockRequest(BaseModel):
    ids: list[int]
    confirm: bool


# ---------- RuleConfig ----------
class RuleConfigBase(BaseModel):
    rule_code: str
    rule_name: str
    rule_type: str
    params: Optional[Any] = None
    priority: int = 50
    enabled: bool = True
    version: int = 1


class RuleConfigCreate(RuleConfigBase):
    pass


class RuleConfigUpdate(BaseModel):
    rule_name: Optional[str] = None
    rule_type: Optional[str] = None
    params: Optional[Any] = None
    priority: Optional[int] = None
    enabled: Optional[bool] = None


class RuleConfigResponse(RuleConfigBase):
    id: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- ExceptionLog ----------
class ExceptionLogBase(BaseModel):
    type: str
    description: str
    affected_order_id: Optional[int] = None
    impact: Optional[Any] = None
    status: str = "未处理"


class ExceptionLogCreate(ExceptionLogBase):
    pass


class ExceptionLogResponse(ExceptionLogBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- AuditLog ----------
class AuditLogBase(BaseModel):
    user_name: str
    action: str
    target_type: str
    target_id: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None


class AuditLogCreate(AuditLogBase):
    pass


class AuditLogResponse(AuditLogBase):
    id: int
    ip_address: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Dashboard ----------
class DashboardSummary(BaseModel):
    pending_orders: int
    today_scheduled: int
    equipment_utilization: float
    on_time_rate: float
