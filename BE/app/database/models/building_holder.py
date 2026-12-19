from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field

class BuildingHolder(SQLModel, table=True):
    __tablename__ = "building_holder"

    id: Optional[int] = Field(default=None, primary_key=True)
    building_id: int = Field(foreign_key="item.id")
    city_id: int = Field(foreign_key="building.id")
    amount : int = Field(default=0)
    