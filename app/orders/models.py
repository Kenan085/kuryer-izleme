from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class OrderStatus(StrEnum):
    CREATED = "created"  # yaradılıb, kuryer yoxdur
    ASSIGNED = "assigned"  # kuryer təyin olunub
    PICKED_UP = "picked_up"  # kuryer bağlamanı götürüb
    IN_TRANSIT = "in_transit"  # yoldadır
    ON_HOLD = "on_hold" #on-hold
    DELIVERED = "delivered"  # çatdırılıb (son)
    FAILED = "failed"  # çatdırılma cəhdi uğursuz oldu
    RETURNED = "returned"  # anbara qaytarılıb (son)
    CANCELLED = "cancelled"  # ləğv olunub (son)


# Kuryerin "məşğul" sayıldığı statuslar (R4: limit bunlara görə hesablanır)
ACTIVE_STATUSES = (
    OrderStatus.ASSIGNED,
    OrderStatus.PICKED_UP,
    OrderStatus.IN_TRANSIT,
    OrderStatus.ON_HOLD,                                  # ← YENİ
    OrderStatus.FAILED,
)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    tracking_code: Mapped[str] = mapped_column(String(20), unique=True)
    sender_name: Mapped[str] = mapped_column(String(100))
    recipient_name: Mapped[str] = mapped_column(String(100))
    recipient_phone: Mapped[str] = mapped_column(String(20))
    address: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default=OrderStatus.CREATED.value)
    courier_id: Mapped[int | None] = mapped_column(ForeignKey("couriers.id"))
    failed_attempts: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
