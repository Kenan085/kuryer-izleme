from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.orders.models import OrderStatus


class OrderCreate(BaseModel):
    sender_name: str = Field(min_length=1, max_length=100)
    recipient_name: str = Field(min_length=1, max_length=100)
    recipient_phone: str = Field(pattern=r"^\+?[0-9]{7,15}$")
    address: str = Field(min_length=5, max_length=300)


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_code: str
    sender_name: str
    recipient_name: str
    recipient_phone: str
    address: str
    status: OrderStatus
    courier_id: int | None
    failed_attempts: int
    created_at: datetime
    updated_at: datetime
