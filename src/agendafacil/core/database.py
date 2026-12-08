"""SQLAlchemy engine, declarative base and the per-request transaction scope."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from agendafacil.domain.exceptions import PersistenceError


class Base(DeclarativeBase):
    pass


def create_db_engine(url: str, *, echo: bool = False) -> Engine:
    if not url.startswith("sqlite"):
        return create_engine(url, echo=echo)
    connect_args = {"check_same_thread": False}
    if ":memory:" in url or url in {"sqlite://", "sqlite:///"}:
        # One shared connection, otherwise every session would see an empty database.
        return create_engine(url, echo=echo, connect_args=connect_args, poolclass=StaticPool)
    return create_engine(url, echo=echo, connect_args=connect_args)


class Database:
    def __init__(self, url: str, *, echo: bool = False) -> None:
        self.engine = create_db_engine(url, echo=echo)
        self._session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )

    def create_schema(self) -> None:
        # Imported here so every model is registered in Base.metadata without a circular import.
        from agendafacil.repositories.sqlalchemy import models  # noqa: F401

        Base.metadata.create_all(self.engine)

    def drop_schema(self) -> None:
        Base.metadata.drop_all(self.engine)

    def is_available(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    def dispose(self) -> None:
        self.engine.dispose()

    @contextmanager
    def session_scope(self) -> Iterator[Session]:
        """Unit of work: commit if the block succeeds, roll back on *any* exception (RN07)."""
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except SQLAlchemyError as exc:
            session.rollback()
            raise PersistenceError("Falha ao acessar o banco de dados.") from exc
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()
