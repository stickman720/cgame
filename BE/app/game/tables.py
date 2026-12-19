"""Tables used by the hex map."""
from typing import Optional
from sqlmodel import SQLModel, Field


class Profile(SQLModel, table=True):
    __tablename__ = "profile"
    user_id: int = Field(primary_key=True, foreign_key="user.id")
    uid: str = Field(unique=True, index=True)
    name: str
    role: str = "user"
    city_q: Optional[int] = None
    city_r: Optional[int] = None


class Tile(SQLModel, table=True):
    """A claimed map hex. Every persisted tile points to exactly one City."""
    __tablename__ = "tile"
    q: int = Field(primary_key=True)
    r: int = Field(primary_key=True)
    city_id: int = Field(foreign_key="city.id", unique=True, index=True)
