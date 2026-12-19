
from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field


class Item(SQLModel, table=True):
    __tablename__ = "item"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    type: str


