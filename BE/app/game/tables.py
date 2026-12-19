"""New tables for the hex game. The provided models are not touched."""
from typing import Optional
from sqlmodel import SQLModel, Field


class Profile(SQLModel, table=True):
    __tablename__ = "profile"
    user_id: int = Field(primary_key=True, foreign_key="user.id")
    uid: str = Field(unique=True, index=True)          # 6-digit public id
    name: str
    role: str = "user"                                  # "user" | "admin"
    city_q: Optional[int] = None
    city_r: Optional[int] = None


class Tile(SQLModel, table=True):
    __tablename__ = "tile"
    q: int = Field(primary_key=True)
    r: int = Field(primary_key=True)
    owner_id: int = Field(foreign_key="user.id", index=True)
    building_id: Optional[int] = None
