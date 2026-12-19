from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field

class BuildingActivityItem(SQLModel, table=True):
    __tablename__ = "building_activity_item"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: str = Field(default="")
    item_id: int = Field(foreign_key="item.id")
    building_id: int = Field(foreign_key="building.id")
    quantity : int = Field(default=0)
    

class BuildingActivityCard(SQLModel, table=True):
    __tablename__ = "building_activity_card"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: str = Field(default="")
    card_id: int = Field(foreign_key="item.id")
    building_id: int = Field(foreign_key="building.id")
    quantity : int = Field(default=0)
    
