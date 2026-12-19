from typing import Optional
from sqlmodel import SQLModel, Field


class CardEfect(SQLModel, table=True):
    __tablename__ = "card_effect"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: str = Field(default="")
    card_id: int = Field(foreign_key="card.id", ondelete="CASCADE")
    numeric: int = Field(default=0)
