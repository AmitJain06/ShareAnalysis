"""Library tests run independently of FastAPI and PostgreSQL."""

import os
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from share_analysis_db import Database


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.database = Database(create_engine("sqlite+pysqlite:///:memory:"))
        self.addCleanup(self.database.dispose)
        with self.database.engine.begin() as connection:
            connection.execute(text("CREATE TABLE entries (id INTEGER PRIMARY KEY, value TEXT)"))

    def count(self):
        with self.database.session() as session:
            return session.scalar(text("SELECT count(*) FROM entries"))

    def test_transaction_commits(self):
        with self.database.transaction() as session:
            session.execute(text("INSERT INTO entries VALUES (:id, :value)"), {"id": 1, "value": "saved"})
        self.assertEqual(self.count(), 1)

    def test_exception_rolls_back_all_changes(self):
        with self.assertRaisesRegex(RuntimeError, "abort"):
            with self.database.transaction() as session:
                session.execute(text("INSERT INTO entries VALUES (1, 'discard')"))
                raise RuntimeError("abort")
        self.assertEqual(self.count(), 0)

    def test_database_error_rolls_back_and_next_transaction_works(self):
        with self.assertRaises(IntegrityError):
            with self.database.transaction() as session:
                session.execute(text("INSERT INTO entries VALUES (1, 'first')"))
                session.execute(text("INSERT INTO entries VALUES (1, 'duplicate')"))
        self.assertEqual(self.count(), 0)
        with self.database.transaction() as session:
            session.execute(text("INSERT INTO entries VALUES (2, 'recovered')"))
        self.assertEqual(self.count(), 1)

    def test_session_does_not_auto_commit(self):
        with self.database.session() as session:
            session.execute(text("INSERT INTO entries VALUES (1, 'discard')"))
        self.assertEqual(self.count(), 0)

    def test_sessions_are_independent(self):
        with self.database.session() as first, self.database.session() as second:
            self.assertIsNot(first, second)

    def test_ping(self):
        self.assertTrue(self.database.ping())


class ConfigurationTests(unittest.TestCase):
    def test_plain_url_uses_psycopg_without_connecting(self):
        database = Database.from_url("postgresql://example:secret@unreachable.invalid/example")
        self.addCleanup(database.dispose)
        self.assertEqual(database.engine.url.drivername, "postgresql+psycopg")
        self.assertNotIn("secret", repr(database.engine))

    def test_missing_environment_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "DATABASE_URL is required"):
                Database.from_env()

    def test_custom_environment_variable(self):
        with patch.dict(os.environ, {"MANAGER_DATABASE_URL": "postgresql://localhost/example"}):
            database = Database.from_env("MANAGER_DATABASE_URL")
        self.addCleanup(database.dispose)
        self.assertEqual(database.engine.url.database, "example")

    def test_invalid_url_does_not_expose_credentials(self):
        with self.assertRaises(ValueError) as error:
            Database.from_url("invalid-secret-value")
        self.assertNotIn("invalid-secret-value", str(error.exception))

    def test_invalid_pool_configuration(self):
        with self.assertRaises(ValueError):
            Database.from_url("postgresql://localhost/example", pool_size=0)


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "Set DATABASE_URL for the live PostgreSQL check")
class PostgreSQLTests(unittest.TestCase):
    def test_live_connection_and_bound_parameter(self):
        database = Database.from_env()
        self.addCleanup(database.dispose)
        self.assertTrue(database.ping())
        with database.session() as session:
            self.assertEqual(session.scalar(text("SELECT CAST(:value AS INTEGER)"), {"value": 42}), 42)
            self.assertEqual(session.scalar(text("SELECT current_database()")), database.engine.url.database)


if __name__ == "__main__":
    unittest.main()
