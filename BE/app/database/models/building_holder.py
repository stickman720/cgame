from typing import Optional
from sqlmodel import SQLModel, Field


class BuildingHolder(SQLModel, table=True):
    __tablename__ = "building_holder"

    id: Optional[int] = Field(default=None, primary_key=True)
    building_id: int = Field(foreign_key="building.id", ondelete="CASCADE")
    city_id: int = Field(foreign_key="city.id", ondelete="CASCADE")
    amount: int = Field(default=0)
