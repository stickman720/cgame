from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, JSON, text


class City(SQLModel, table=True):
    __tablename__ = "city"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: Optional[str] = None
    country_id: int = Field(foreign_key="country.id", ondelete="CASCADE", index=True)
    card_count: int = Field(default=0)
    building_count: int = Field(default=0)
    city_relation: list[int] = Field(
        default_factory=list,
        sa_column=Column("city_relation", JSON, server_default=text("'[]'"), nullable=False),
    )
