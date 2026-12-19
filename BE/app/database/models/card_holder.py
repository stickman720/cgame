from typing import Optional
from sqlmodel import SQLModel, Field


class CardHolder(SQLModel, table=True):
    __tablename__ = "card_holder"

    id: Optional[int] = Field(default=None, primary_key=True)
    city_id: int = Field(foreign_key="city.id", ondelete="CASCADE")
    card_id: int = Field(foreign_key="card.id", ondelete="CASCADE")
    amount: int = Field(default=0)
