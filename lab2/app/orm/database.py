"""Заміна ``app.db.Database`` з тим самим публічним інтерфейсом.

Навіщо: Controller і View звертаються до ``db.query()``, ``db.one()``,
``db.execute()``, ``db.scalar()``, ``db.timed_query()``,
``db.table_counts()``, ``db.table_sizes()``, ``db.related_count()``.
Щоб не змінювати ці шари, ORM-версія надає клас з ідентичним набором
методів і однаковими типами повернених значень.

Відмінність у реалізації: замість курсора psycopg використовується
Engine SQLAlchemy (``exec_driver_sql`` зберігає синтаксис ``%(name)s``,
тому тексти аналітичних запитів із ``app/models/queries.py``
залишаються без змін). Операції CRUD виконуються об'єктно через
:mod:`app.orm.store`.
"""
from __future__ import annotations

import time
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from ..models.errors import CONNECTION_MESSAGE, DbError, describe
from . import store
from .session import engine


class OrmDatabase:
    """Той самий контракт, що й :class:`app.db.Database`, але на SQLAlchemy."""

    def __init__(self, dsn: str = "") -> None:
        # dsn не потрібен: параметри з'єднання бере config.py
        self._engine = engine
        self._connected = False

    # --- життєвий цикл --------------------------------------------------
    def connect(self) -> None:
        try:
            with self._engine.connect() as conn:
                conn.exec_driver_sql("SELECT 1")
        except SQLAlchemyError as exc:
            raise DbError(CONNECTION_MESSAGE) from exc
        self._connected = True

    def close(self) -> None:
        self._engine.dispose()
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected

    # --- запити ---------------------------------------------------------
    def query(self, sql: str, params: dict | None = None) -> list[dict[str, Any]]:
        self._require_connection()
        try:
            with self._engine.begin() as conn:
                result = conn.exec_driver_sql(sql, params if params else None)
                return [dict(row._mapping) for row in result]
        except SQLAlchemyError as exc:
            raise self._error(exc) from exc

    def one(self, sql: str, params: dict | None = None) -> dict[str, Any] | None:
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def execute(self, sql: str, params: dict | None = None) -> int:
        self._require_connection()
        try:
            with self._engine.begin() as conn:
                result = conn.exec_driver_sql(sql, params if params else None)
                return int(result.rowcount or 0)
        except SQLAlchemyError as exc:
            raise self._error(exc) from exc

    def scalar(self, sql: str, params: dict | None = None) -> Any:
        row = self.one(sql, params)
        return next(iter(row.values())) if row else None

    # --- вимірювання часу ----------------------------------------------
    def timed_query(
        self, sql: str, params: dict | None = None
    ) -> tuple[list[dict], float]:
        started = time.perf_counter()
        rows = self.query(sql, params)
        return rows, (time.perf_counter() - started) * 1000.0

    def timed_execute(self, sql: str, params: dict | None = None) -> tuple[int, float]:
        started = time.perf_counter()
        affected = self.execute(sql, params)
        return affected, (time.perf_counter() - started) * 1000.0

    # --- службові запити ------------------------------------------------
    def table_counts(self, tables: tuple[str, ...]) -> list[dict[str, Any]]:
        return store.table_counts(tuple(tables))

    def table_sizes(self, tables: tuple[str, ...]) -> list[dict[str, Any]]:
        return store.table_sizes(tuple(tables))

    def related_count(self, table: str, column: str, value: int) -> int:
        return store.related_count(table, column, value)

    # --- допоміжні ------------------------------------------------------
    def _require_connection(self) -> None:
        if not self._connected:
            raise DbError(CONNECTION_MESSAGE)

    @staticmethod
    def _error(exc: SQLAlchemyError) -> DbError:
        original = getattr(exc, "orig", None)
        return DbError(describe(original if original is not None else exc))
