from pydantic import BaseModel, ConfigDict, Field


class CourierCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    phone: str = Field(pattern=r"^\+?[0-9]{7,15}$")


class CourierUpdate(BaseModel):
    is_active: bool


class CourierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    phone: str
    is_active: bool
