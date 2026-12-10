"""Рівень доступу до PostgreSQL через psycopg 3."""
from __future__ import annotations

import time
from typing import Any

import psycopg
from psycopg.rows import dict_row

from .models.errors import CONNECTION_MESSAGE, DbError, describe


class Database:
    """Тонка обгортка над з'єднанням: запити, виконання, вимірювання часу."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._conn: psycopg.Connection | None = None

    # --- життєвий цикл --------------------------------------------------
    def connect(self) -> None:
        try:
            self._conn = psycopg.connect(self._dsn, row_factory=dict_row, autocommit=True)
        except psycopg.Error as exc:
            raise DbError(CONNECTION_MESSAGE) from exc

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    @property
    def connected(self) -> bool:
        return self._conn is not None and not self._conn.closed

    # --- запити ---------------------------------------------------------
    def query(self, sql: str, params: dict | None = None) -> list[dict[str, Any]]:
        if not self.connected:
            raise DbError(CONNECTION_MESSAGE)
        try:
            with self._conn.cursor() as cur:      # type: ignore[union-attr]
                cur.execute(sql, params or {})
                return cur.fetchall()
        except psycopg.Error as exc:
            raise DbError(describe(exc)) from exc

    def one(self, sql: str, params: dict | None = None) -> dict[str, Any] | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def execute(self, sql: str, params: dict | None = None) -> int:
        if not self.connected:
            raise DbError(CONNECTION_MESSAGE)
        try:
            with self._conn.cursor() as cur:      # type: ignore[union-attr]
                cur.execute(sql, params or {})
                return cur.rowcount
        except psycopg.Error as exc:
            raise DbError(describe(exc)) from exc

    def scalar(self, sql: str, params: dict | None = None) -> Any:
        row = self.one(sql, params)
        return next(iter(row.values())) if row else None

    # --- вимірювання часу ----------------------------------------------
    def timed_query(self, sql: str, params: dict | None = None) -> tuple[list[dict], float]:
        started = time.perf_counter()
        rows = self.query(sql, params)
        return rows, (time.perf_counter() - started) * 1000.0

    def timed_execute(self, sql: str, params: dict | None = None) -> tuple[int, float]:
        started = time.perf_counter()
        affected = self.execute(sql, params)
        return affected, (time.perf_counter() - started) * 1000.0

    # --- службові запити ------------------------------------------------
    def table_counts(self, tables: tuple[str, ...]) -> list[dict[str, Any]]:
        parts = [f"SELECT '{name}' AS table_name, count(*) AS rows FROM {name}" for name in tables]
        return self.query(" UNION ALL ".join(parts) + " ORDER BY 1")

    def table_sizes(self, tables: tuple[str, ...]) -> list[dict[str, Any]]:
        return self.query(
            """
            SELECT c.relname AS table_name,
                   pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size,
                   pg_total_relation_size(c.oid) AS bytes
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind = 'r'
              AND c.relname = ANY(%(tables)s)
            ORDER BY bytes DESC
            """,
            {"tables": list(tables)},
        )

    def related_count(self, table: str, column: str, value: int) -> int:
        sql = f"SELECT count(*) AS cnt FROM {table} WHERE {column} = %(value)s"
        return int(self.scalar(sql, {"value": value}) or 0)
