"""Run with: uv run --env-file .env python examples/database_manager.py"""

from sqlalchemy import text

from share_analysis_db import Database


class AnalysisManager:
    """Example manager depending only on the database library."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def database_name(self) -> str:
        with self.database.session() as session:
            return session.execute(text("SELECT current_database()")).scalar_one()


def main() -> None:
    database = Database.from_env()
    try:
        manager = AnalysisManager(database)
        print(f"Connected to database: {manager.database_name()}")
    finally:
        database.dispose()


if __name__ == "__main__":
    main()
