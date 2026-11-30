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


def get_db_session():
    """Returns an active session"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return SessionLocal()
