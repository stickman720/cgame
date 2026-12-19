from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field, Relationship



class Country(SQLModel, table=True):
    __tablename__ = "country"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", ondelete="CASCADE")
    name: str

    owner_id: int | None = Field(default=None , foreign_key="user.id")
    flag:str = Field(default="")
