
from typing import Optional, TYPE_CHECKING
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, JSON, text

class City(SQLModel, table=True):
    __tablename__ = "city"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: Optional[str] = None

    country_id: int = Field(
        foreign_key="country.id",
        ondelete="CASCADE"
    )

    card_count: int = Field(default=0)
    building_count: int = Field(default=0)
    city_relation: list[int] = Field(
        default=[],
        sa_column=Column(JSON,server_default=text("'[]'"),nullable=False)
    )