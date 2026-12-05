"""SQLAlchemy engine ownership and short-lived sessions."""

import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Optional base class for models defined by the consuming application."""


class Database:
    """Own a connection pool; create a separate session per unit of work.

    Construction is lazy: it does not connect or create database objects.
    The caller owns shutdown and should call dispose() when finished.
    """

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._sessions = sessionmaker(bind=engine, expire_on_commit=False)

    @classmethod
    def from_url(
        cls,
        url: str | URL,
        *,
        connect_timeout: int = 5,
        pool_size: int = 5,
        max_overflow: int = 10,
        pool_timeout: float = 30,
    ) -> "Database":
        """Create a PostgreSQL pool using psycopg 3; no connection is opened yet."""
        try:
            parsed = make_url(url)
        except Exception:
            raise ValueError("Invalid PostgreSQL connection URL") from None
        if parsed.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}:
            raise ValueError("Expected a PostgreSQL URL using the psycopg driver")
        if connect_timeout <= 0 or pool_size <= 0 or max_overflow < 0 or pool_timeout <= 0:
            raise ValueError("Timeouts and pool size must be positive; max_overflow must be nonnegative")
        engine = create_engine(
            parsed.set(drivername="postgresql+psycopg"),
            pool_pre_ping=True,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_timeout=pool_timeout,
            connect_args={"connect_timeout": connect_timeout},
            hide_parameters=True,
        )
        return cls(engine)

    @classmethod
    def from_env(cls, variable: str = "DATABASE_URL") -> "Database":
        """Read an environment variable; .env loading belongs to the caller."""
        url = os.environ.get(variable, "").strip()
        if not url:
            raise ValueError(f"Environment variable {variable} is required")
        return cls.from_url(url)

    @contextmanager
    def session(self) -> Iterator[Session]:
        """Close the session on exit; uncommitted changes are rolled back."""
        with self._sessions() as session:
            yield session

    @contextmanager
    def transaction(self) -> Iterator[Session]:
        """Commit on success; roll back on failure; always close the session."""
        with self._sessions.begin() as session:
            yield session

    def ping(self) -> bool:
        """Run SELECT 1; connection errors propagate to the caller."""
        with self.engine.connect() as connection:
            return connection.scalar(text("SELECT 1")) == 1

    def dispose(self) -> None:
        """Release idle pooled connections after all active sessions finish."""
        self.engine.dispose()
