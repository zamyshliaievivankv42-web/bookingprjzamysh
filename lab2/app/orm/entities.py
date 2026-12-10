"""Відображення таблиць БД РГР на ORM-класи (SQLAlchemy 2.x).

Схема БД створюється SQL-скриптами (sql/01_schema.sql для ЛР1,
sql/07_indexes.sql і sql/08_trigger.sql для ЛР2), тому ``Base.metadata``
не використовується для create_all()/drop_all(): ORM лише читає та
змінює дані вже наявної схеми. Усі обмеження та індекси оголошені в
метаданих з тими самими іменами, що й у базі, - це потрібно, щоб
повідомлення про помилку можна було зіставити з конкретним обмеженням.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Базовий клас усіх ORM-моделей."""


# ---------------------------------------------------------------------
# users - клієнти системи бронювання
# ---------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(
        Integer, Identity(always=True), primary_key=True
    )
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(100), nullable=False)
    date_registration: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # 1:M - один клієнт має багато бронювань
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="user", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint("email LIKE '%@%.%'", name="chk_users_email"),
        CheckConstraint(
            "length(btrim(first_name)) > 0 AND length(btrim(last_name)) > 0",
            name="chk_users_name",
        ),
        Index("idx_users_last_name", "last_name"),
        {"comment": "Зареєстровані клієнти системи бронювання"},
    )

    def __repr__(self) -> str:
        return f"User(user_id={self.user_id!r}, email={self.email!r})"


# ---------------------------------------------------------------------
# transport - транспортні засоби перевізників
# ---------------------------------------------------------------------
class Transport(Base):
    __tablename__ = "transport"

    transport_id: Mapped[int] = mapped_column(
        Integer, Identity(always=True), primary_key=True
    )
    type_transport: Mapped[str] = mapped_column(String(20), nullable=False)
    number_transport: Mapped[str] = mapped_column(String(20), nullable=False)
    capacity: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    carrier: Mapped[str] = mapped_column(String(50), nullable=False)

    # 1:M - транспортний засіб має багато призначень на рейси
    services: Mapped[list["Service"]] = relationship(
        back_populates="transport", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint("number_transport", name="uq_transport_number"),
        CheckConstraint(
            "type_transport IN ('Bus', 'Minibus', 'Train', 'Plane')",
            name="chk_transport_type",
        ),
        CheckConstraint("capacity > 0", name="chk_transport_capacity"),
        CheckConstraint("length(btrim(carrier)) > 0", name="chk_transport_carrier"),
        {"comment": "Транспортні засоби, що виконують рейси"},
    )


# ---------------------------------------------------------------------
# flight - розклад рейсів
# ---------------------------------------------------------------------
class Flight(Base):
    __tablename__ = "flight"

    flight_id: Mapped[int] = mapped_column(
        Integer, Identity(always=True), primary_key=True
    )
    departure_city: Mapped[str] = mapped_column(String(50), nullable=False)
    arrival_city: Mapped[str] = mapped_column(String(50), nullable=False)
    departure: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="flight", passive_deletes=True
    )
    services: Mapped[list["Service"]] = relationship(
        back_populates="flight", passive_deletes=True
    )

    __table_args__ = (
        CheckConstraint("departure_city <> arrival_city", name="chk_flight_cities"),
        CheckConstraint("ticket_price >= 0", name="chk_flight_price"),
        Index("idx_flight_departure", "departure"),
        Index("idx_flight_route", "departure_city", "arrival_city"),
        Index("idx_flight_departure_price", "departure", "ticket_price"),
        # idx_flight_route_tsv (GIN за виразом to_tsvector) - у sql/07_indexes.sql
        {"comment": "Розклад рейсів"},
    )


# ---------------------------------------------------------------------
# booking - бронювання місця на рейсі
# ---------------------------------------------------------------------
class Booking(Base):
    __tablename__ = "booking"

    booking_id: Mapped[int] = mapped_column(
        Integer, Identity(always=True), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(Integer, nullable=False)
    flight_id: Mapped[int] = mapped_column(Integer, nullable=False)
    date_booking: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    seat: Mapped[int] = mapped_column(Integer, nullable=False)
    is_paid: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )

    # M:1 - кожне бронювання належить рівно одному клієнту і одному рейсу
    user: Mapped["User"] = relationship(back_populates="bookings")
    flight: Mapped["Flight"] = relationship(back_populates="bookings")

    __table_args__ = (
        UniqueConstraint("flight_id", "seat", name="uq_booking_seat"),
        CheckConstraint("seat > 0", name="chk_booking_seat"),
        ForeignKeyConstraint(
            ["user_id"],
            ["users.user_id"],
            name="fk_booking_user",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        ForeignKeyConstraint(
            ["flight_id"],
            ["flight.flight_id"],
            name="fk_booking_flight",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        Index("idx_booking_user", "user_id"),
        Index("idx_booking_date", "date_booking"),
        Index("idx_booking_paid", "is_paid"),
        Index("idx_booking_flight_seat", "flight_id", "seat"),
        {"comment": "Бронювання: клієнт + рейс + номер місця"},
    )


# ---------------------------------------------------------------------
# service - асоціативна таблиця M:N "транспорт - рейс"
# ---------------------------------------------------------------------
class Service(Base):
    __tablename__ = "service"

    transport_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    flight_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    transport: Mapped["Transport"] = relationship(back_populates="services")
    flight: Mapped["Flight"] = relationship(back_populates="services")

    __table_args__ = (
        ForeignKeyConstraint(
            ["transport_id"],
            ["transport.transport_id"],
            name="fk_service_transport",
            ondelete="CASCADE",
            onupdate="CASCADE",
        ),
        ForeignKeyConstraint(
            ["flight_id"],
            ["flight.flight_id"],
            name="fk_service_flight",
            ondelete="CASCADE",
            onupdate="CASCADE",
        ),
        {"comment": "Призначення транспорту на рейс (M:N)"},
    )
