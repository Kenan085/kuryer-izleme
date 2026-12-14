"""Verilənlər bazası bağlantısı və sessiya."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Bütün ORM modellərinin ortaq bazası."""


engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: hər HTTP sorğusu üçün ayrıca sessiya açır və sonda bağlayır."""
    with SessionLocal() as session:
        yield session


# Router-lərdə qısa yazmaq üçün: `session: SessionDep`
SessionDep = Annotated[Session, Depends(get_session)]
