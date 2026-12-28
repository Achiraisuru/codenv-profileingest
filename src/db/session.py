from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from src.core.config import settings

# Use the psycopg driver, whichever Postgres address is in .env
url = make_url(settings.database_url.get_secret_value()).set(
    drivername="postgresql+psycopg"
)

engine = create_engine(
    url,
    pool_pre_ping=True,  # replace connections closed while the database slept
    connect_args={
        "connect_timeout": 5,
        "prepare_threshold": None,  # safe with connection poolers such as Neon's
    },
)

SessionLocal = sessionmaker(engine)


def get_session() -> Iterator[Session]:
    """Give each API request its own session, and close it afterwards."""
    with SessionLocal() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
