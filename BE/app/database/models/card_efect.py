from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field

class CardEfect(SQLModel, table=True):
    __tablename__ = "card_efect"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: str = Field(default="")
    card_id: int = Field(foreign_key="card.id")
    numbric: str = Field(default="")

