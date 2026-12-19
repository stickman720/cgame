from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field

class CardHolder(SQLModel, table=True):
    __tablename__ = "card_holder"

    id: Optional[int] = Field(default=None, primary_key=True)
    city_id: str = Field(default="")
    card_id: str = Field(default="")
    amount: str = Field(default="")