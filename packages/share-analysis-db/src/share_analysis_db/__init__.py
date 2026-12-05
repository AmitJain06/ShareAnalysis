"""Framework-independent database connections and transaction management."""

from .database import Base, Database

__all__ = ["Base", "Database"]
