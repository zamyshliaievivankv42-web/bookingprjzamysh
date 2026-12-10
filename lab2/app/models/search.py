"""Виконання пошукових запитів і вимірювання часу."""
from __future__ import annotations

from ..db import Database
from . import queries


def run_routes(db: Database, params: dict) -> tuple[list[dict], float]:
    return db.timed_query(queries.QUERY_ROUTES, params)


def run_bookings(db: Database, params: dict) -> tuple[list[dict], float]:
    return db.timed_query(queries.QUERY_BOOKINGS, params)


def run_carrier_revenue(db: Database, params: dict) -> tuple[list[dict], float]:
    return db.timed_query(queries.QUERY_CARRIER_REVENUE, params)


def run_route_load(db: Database, params: dict) -> tuple[list[dict], float]:
    return db.timed_query(queries.QUERY_ROUTE_LOAD, params)


def run_generator(db: Database, function: str, count: int) -> tuple[int, float]:
    """Виклик серверної функції генерації тестових даних."""
    sql = f"SELECT public.{function}(%(count)s) AS inserted"
    row, elapsed = db.timed_query(sql, {"count": count})
    return int(row[0]["inserted"]) if row else 0, elapsed
