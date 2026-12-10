"""Функціональний фасад ORM для компонента Model.

Model успадковує метадані (``table``, ``pk``, ``fields``), тому доступ
до даних зведено до п'яти функцій із рядковим іменем таблиці. Саме ці
функції викликають класові методи :class:`app.models.base.Model`.

Помилки БД перетворюються на :class:`app.models.errors.DbError` з тим
самим текстом, що й у SQL-версії: обробка в Controller і View не
змінюється.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError

from ..models.errors import DbError, describe
from .entities import Booking, Flight, Service, Transport, User
from .repositories import REPOSITORIES
from .session import engine, session_scope

# таблиця -> ORM-клас (для службових підрахунків за довільним стовпцем)
ENTITIES: dict[str, type[Any]] = {
    "users": User,
    "transport": Transport,
    "flight": Flight,
    "booking": Booking,
    "service": Service,
}

TABLES = tuple(REPOSITORIES)


def _db_error(exc: SQLAlchemyError) -> DbError:
    """psycopg-помилка всередині SQLAlchemy -> DbError з текстом для користувача."""
    original = getattr(exc, "orig", None)
    return DbError(describe(original if original is not None else exc))


def _repo(table: str):
    repo = REPOSITORIES.get(table)
    if repo is None:
        raise DbError(f"Невідома таблиця: {table}.")
    return repo


# ---------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------
def list_rows(table: str, limit: int = 50) -> list[dict[str, Any]]:
    repo = _repo(table)
    try:
        with session_scope() as session:
            return repo.list_rows(session, limit)
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc


def find(table: str, pk: dict[str, Any]) -> dict[str, Any] | None:
    repo = _repo(table)
    try:
        with session_scope() as session:
            return repo.find(session, pk)
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc


def create(table: str, values: dict[str, Any]) -> dict[str, Any]:
    repo = _repo(table)
    try:
        with session_scope() as session:
            return repo.create(session, values)
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc


def update(table: str, pk: dict[str, Any], values: dict[str, Any]) -> int:
    repo = _repo(table)
    try:
        with session_scope() as session:
            return repo.update(session, pk, values)
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc


def delete(table: str, pk: dict[str, Any]) -> int:
    repo = _repo(table)
    try:
        with session_scope() as session:
            return repo.delete(session, pk)
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc


# ---------------------------------------------------------------------
# Службові запити
# ---------------------------------------------------------------------
def related_count(table: str, column: str, value: int) -> int:
    """Скільки рядків таблиці посилаються на значення (для ON DELETE RESTRICT)."""
    entity = ENTITIES.get(table)
    if entity is None:
        raise DbError(f"Невідома таблиця: {table}.")
    try:
        attribute = getattr(entity, column)
    except AttributeError as exc:
        raise DbError(f"Невідомий стовпець {table}.{column}.") from exc
    stmt = select(func.count()).select_from(entity).where(attribute == value)
    try:
        with session_scope() as session:
            return int(session.scalar(stmt) or 0)
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc


def table_counts(tables: tuple[str, ...] = TABLES) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    try:
        with session_scope() as session:
            for name in tables:
                entity = ENTITIES[name]
                count = session.scalar(select(func.count()).select_from(entity))
                result.append({"table_name": name, "rows": int(count or 0)})
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc
    return result


def table_sizes(tables: tuple[str, ...] = TABLES) -> list[dict[str, Any]]:
    """Розмір таблиць разом з індексами - системний запит до каталогу."""
    stmt = text(
        """
        SELECT c.relname AS table_name,
               pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size,
               pg_total_relation_size(c.oid) AS bytes
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relkind = 'r'
          AND c.relname = ANY(:tables)
        ORDER BY bytes DESC
        """
    )
    try:
        with engine.connect() as conn:
            rows = conn.execute(stmt, {"tables": list(tables)}).mappings().all()
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc
    return [dict(row) for row in rows]


def server_info() -> dict[str, str]:
    """Версія сервера і назва поточної бази (для екрана стану)."""
    stmt = select(
        func.version().label("version"),
        func.current_database().label("database"),
    )
    try:
        with engine.connect() as conn:
            row = conn.execute(stmt).mappings().one()
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc
    return {"version": row["version"], "database": row["database"]}


# ---------------------------------------------------------------------
# Приклад агрегатного ORM-запиту (використовується у smoke-сценарії)
# ---------------------------------------------------------------------
def carrier_revenue(date_from, date_to, min_paid: int = 1) -> list[dict[str, Any]]:
    """Виручка перевізників: JOIN + GROUP BY + HAVING засобами ORM.

    Дублює аналітичний запит Q3 з app/models/queries.py, але будується
    через select()/func() без текстових SQL-рядків.
    """
    # кожен рейс закріплюємо за одним перевізником (найраніше призначення)
    assigned = (
        select(Service.flight_id, Service.transport_id)
        .distinct(Service.flight_id)
        .order_by(Service.flight_id, Service.service_date)
        .subquery("assigned")
    )
    paid = func.count(Booking.booking_id).filter(Booking.is_paid.is_(True))
    per_flight = (
        select(
            assigned.c.transport_id,
            Flight.flight_id,
            Flight.ticket_price,
            paid.label("paid_bookings"),
        )
        .join(Flight, Flight.flight_id == assigned.c.flight_id)
        .outerjoin(Booking, Booking.flight_id == Flight.flight_id)
        .where(Flight.departure.between(date_from, date_to))
        .group_by(assigned.c.transport_id, Flight.flight_id, Flight.ticket_price)
        .subquery("per_flight")
    )
    revenue = func.round(
        func.sum(per_flight.c.ticket_price * per_flight.c.paid_bookings), 2
    )
    stmt = (
        select(
            Transport.carrier,
            func.count().label("flights"),
            func.sum(per_flight.c.paid_bookings).label("paid_bookings"),
            revenue.label("revenue"),
        )
        .join(per_flight, per_flight.c.transport_id == Transport.transport_id)
        .group_by(Transport.carrier)
        .having(func.sum(per_flight.c.paid_bookings) >= min_paid)
        .order_by(revenue.desc())
    )
    try:
        with session_scope() as session:
            return [dict(row) for row in session.execute(stmt).mappings().all()]
    except SQLAlchemyError as exc:
        raise _db_error(exc) from exc
