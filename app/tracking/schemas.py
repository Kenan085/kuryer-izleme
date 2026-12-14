from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.orders import OrderStatus
from app.tracking.transitions import Actor


class AssignRequest(BaseModel):
    courier_id: int


class StatusChangeRequest(BaseModel):
    status: OrderStatus
    # courier_id göstərilibsə, dəyişikliyi kuryer edir; yoxdursa, dispetçer.
    courier_id: int | None = None
    note: str = Field(default="", max_length=200)


class StatusEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: OrderStatus
    to_status: OrderStatus
    actor: Actor
    courier_id: int | None
    note: str
    created_at: datetime


class TransitionRead(BaseModel):
    from_status: OrderStatus
    to_status: OrderStatus
    actor: Actor


class PublicTracking(BaseModel):
    """Müştəriyə görünən məlumat: telefon və tam ad yoxdur."""

    tracking_code: str
    status: OrderStatus
    created_at: datetime
    history: list[StatusEventRead]
