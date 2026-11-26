"""PostgreSQL connection management and schema migration runner."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from backend.config import settings

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


class DatabaseManager:
    """Manages PostgreSQL pooled connections and SQL migrations."""

    def __init__(self, dsn: str | None = None) -> None:
        self._dsn = dsn or settings.postgres_dsn
        self._pool: ConnectionPool | None = None

    def open(self) -> None:
        """Initialize the psycopg3 connection pool."""
        if self._pool is None:
            self._pool = ConnectionPool(
                conninfo=self._dsn,
                min_size=1,
                max_size=10,
                kwargs={"row_factory": dict_row},
                open=True,
            )

    def close(self) -> None:
        """Close the PostgreSQL connection pool gracefully."""
        if self._pool is not None:
            self._pool.close()
            self._pool = None

    @contextmanager
    def connection(self) -> Iterator[psycopg.Connection]:
        """Yield a pooled PostgreSQL connection with automatic commit/rollback."""
        if self._pool is None:
            self.open()
        assert self._pool is not None
        with self._pool.connection() as conn:
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def apply_migrations(self) -> list[str]:
        """Execute all SQL migration scripts in lexicographical order."""
        applied: list[str] = []
        sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
        with self.connection() as conn:
            with conn.cursor() as cur:
                for sql_file in sql_files:
                    cur.execute(sql_file.read_text(encoding="utf-8"))
                    applied.append(sql_file.name)
        return applied

    def ping(self) -> bool:
        """Return True if PostgreSQL is reachable."""
        try:
            with self.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 AS ok")
                    row = cur.fetchone()
                    return bool(row and row["ok"] == 1)
        except Exception:
            return False


db_manager = DatabaseManager()
