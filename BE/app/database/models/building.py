from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field

class Building(SQLModel, table=True):
    __tablename__ = "building"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: Optional[str] = Field(default="")
    icon: int = Field(default=0)
    type: str = Field(default="")
