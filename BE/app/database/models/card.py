from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field

class Card(SQLModel, table=True):
    __tablename__ = "card"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: str = Field(default="")
    name: str = Field(default="")
    icon: str = Field(default="")