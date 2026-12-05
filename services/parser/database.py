from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

SQLALCHEMY_DATABASE_URL = (
    "postgresql+psycopg://postgres:postgres@postgres:5432/classophile"
)
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    def to_dict(self, exclude_id=False):
        data = self.__dict__
        data = {k: v for k, v in data.items() if not k.startswith("_")}
        if exclude_id:
            data.pop("id")
        return data


def create_tables():
    """Create the tables that do not exist yet; never touch the ones that do.

    This used to drop every table first, on every start of the api or the
    parser (and every uvicorn --reload), so the catalogue was empty until the
    next scrape refilled it (issue #5). create_all only adds what is missing:
    a change to an existing model's columns now needs a migration.
    """
    Base.metadata.create_all(bind=engine)


def get_db_session():
    """Returns an active session"""
    return SessionLocal()
