"""Репозиторії: об'єктний CRUD для п'яти таблиць через Session.

Кожен репозиторій знає свою ORM-модель і повторює набір колонок, який
SQL-версія повертала запитом ``Model.list_sql`` (ті самі псевдоніми:
``client``, ``route``, ``transport``, ``type``), тому View отримує
словники з тим самим складом ключів.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from .entities import Base, Booking, Flight, Service, Transport, User


class BaseRepository:
    """Спільні операції: перегляд, пошук за ключем, створення, зміна, видалення."""

    model: type[Base]
    pk_fields: tuple[str, ...] = ()
    _list_stmt: Select

    # --- перегляд -------------------------------------------------------
    def list_rows(self, session: Session, limit: int = 50) -> list[dict[str, Any]]:
        stmt = self._list_stmt.limit(limit)
        return [dict(row) for row in session.execute(stmt).mappings().all()]

    # --- пошук за первинним ключем --------------------------------------
    def find(self, session: Session, pk: dict[str, Any]) -> dict[str, Any] | None:
        obj = session.get(self.model, self._key(pk))
        if obj is None:
            return None
        return self.columns(obj)

    # --- створення ------------------------------------------------------
    def create(self, session: Session, values: dict[str, Any]) -> dict[str, Any]:
        obj = self.model(**values)
        session.add(obj)
        session.flush()                       # INSERT + отримання IDENTITY
        return {name: getattr(obj, name) for name in self.pk_fields}

    # --- зміна ----------------------------------------------------------
    def update(
        self, session: Session, pk: dict[str, Any], values: dict[str, Any]
    ) -> int:
        obj = session.get(self.model, self._key(pk))
        if obj is None:
            return 0
        for name, value in values.items():
            setattr(obj, name, value)
        session.flush()                       # UPDATE у межах транзакції
        return 1

    # --- видалення ------------------------------------------------------
    def delete(self, session: Session, pk: dict[str, Any]) -> int:
        obj = session.get(self.model, self._key(pk))
        if obj is None:
            return 0
        session.delete(obj)                   # DELETE; обмеження БД спрацює
        session.flush()
        return 1

    # --- підрахунок -----------------------------------------------------
    def count(self, session: Session) -> int:
        stmt = select(func.count()).select_from(self.model)
        return int(session.scalar(stmt) or 0)

    # --- допоміжні ------------------------------------------------------
    def _key(self, pk: dict[str, Any]) -> Any:
        """Ключ для Session.get: скаляр для одного поля, dict для складеного."""
        values = tuple(pk[name] for name in self.pk_fields)
        if len(values) == 1:
            return values[0]
        return {name: pk[name] for name in self.pk_fields}

    @staticmethod
    def columns(obj: Base) -> dict[str, Any]:
        mapper = sa_inspect(obj).mapper
        return {attr.key: getattr(obj, attr.key) for attr in mapper.column_attrs}


class UsersRepository(BaseRepository):
    model = User
    pk_fields = ("user_id",)

    def __init__(self) -> None:
        self._list_stmt = select(
            User.user_id,
            User.last_name,
            User.first_name,
            User.email,
            User.date_registration,
        ).order_by(User.user_id)


class TransportRepository(BaseRepository):
    model = Transport
    pk_fields = ("transport_id",)

    def __init__(self) -> None:
        self._list_stmt = select(
            Transport.transport_id,
            Transport.type_transport,
            Transport.number_transport,
            Transport.capacity,
            Transport.carrier,
        ).order_by(Transport.transport_id)


class FlightRepository(BaseRepository):
    model = Flight
    pk_fields = ("flight_id",)

    def __init__(self) -> None:
        self._list_stmt = select(
            Flight.flight_id,
            Flight.departure_city,
            Flight.arrival_city,
            Flight.departure,
            Flight.ticket_price,
        ).order_by(Flight.departure)


class BookingRepository(BaseRepository):
    model = Booking
    pk_fields = ("booking_id",)

    def __init__(self) -> None:
        # JOIN двох таблиць замість SQL-рядка: ORM сам будує ON за
        # зовнішніми ключами з метаданих
        client = User.last_name.concat(" ").concat(User.first_name).label("client")
        route = (
            Flight.departure_city.concat(" -> ")
            .concat(Flight.arrival_city)
            .label("route")
        )
        self._list_stmt = (
            select(
                Booking.booking_id,
                client,
                route,
                Flight.departure,
                Booking.seat,
                Booking.is_paid,
                Booking.date_booking,
            )
            .join(User, User.user_id == Booking.user_id)
            .join(Flight, Flight.flight_id == Booking.flight_id)
            .order_by(Booking.booking_id.desc())
        )


class ServiceRepository(BaseRepository):
    model = Service
    pk_fields = ("transport_id", "flight_id")

    def __init__(self) -> None:
        route = (
            Flight.departure_city.concat(" -> ")
            .concat(Flight.arrival_city)
            .label("route")
        )
        self._list_stmt = (
            select(
                Service.transport_id,
                Transport.number_transport.label("transport"),
                Transport.type_transport.label("type"),
                Service.flight_id,
                route,
                Service.service_date,
            )
            .join(Transport, Transport.transport_id == Service.transport_id)
            .join(Flight, Flight.flight_id == Service.flight_id)
            .order_by(Service.transport_id, Service.flight_id)
        )


# Реєстр «ім'я таблиці -> репозиторій»: саме ним користується Model,
# у якої є лише рядок cls.table
REPOSITORIES: dict[str, BaseRepository] = {
    "users": UsersRepository(),
    "transport": TransportRepository(),
    "flight": FlightRepository(),
    "booking": BookingRepository(),
    "service": ServiceRepository(),
}
