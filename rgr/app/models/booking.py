"""Модель таблиці booking (бронювання місця на рейсі)."""
from __future__ import annotations

from .base import Model
from .fields import Field


class Booking(Model):
    table = "booking"
    title = "Бронювання"
    pk = ("booking_id",)
    fields = (
        Field("booking_id", "ID бронювання", "int", required=False, editable=False,
              insert=False, hint="генерується автоматично"),
        Field("user_id", "ID клієнта", "fk", hint="users.user_id"),
        Field("flight_id", "ID рейсу", "fk", hint="flight.flight_id"),
        Field("date_booking", "Дата бронювання", "datetime", required=False,
              sql_default="NOW()", hint="порожньо = поточний момент"),
        Field("seat", "Номер місця", "int"),
        Field("is_paid", "Оплачено", "bool", required=False,
              sql_default="FALSE", hint="true / false"),
    )
    dependents = ()
    list_sql = """
        SELECT b.booking_id,
               u.last_name || ' ' || u.first_name AS client,
               f.departure_city || ' -> ' || f.arrival_city AS route,
               f.departure,
               b.seat,
               b.is_paid,
               b.date_booking
        FROM booking b
        JOIN users  u ON u.user_id   = b.user_id
        JOIN flight f ON f.flight_id = b.flight_id
        ORDER BY b.booking_id DESC
        LIMIT %(limit)s
    """
    list_columns = (
        ("booking_id", "ID", 8),
        ("client", "Клієнт", 22),
        ("route", "Рейс", 18),
        ("departure", "Відправлення", 20),
        ("seat", "Місце", 6),
        ("is_paid", "Оплачено", 9),
        ("date_booking", "Заброньовано", 20),
    )

    @classmethod
    def validate(cls, values: dict) -> list[str]:
        errors = super().validate(values)
        seat = values.get("seat")
        if seat is not None and seat <= 0:
            errors.append("Номер місця має бути додатним.")
        user_id = values.get("user_id")
        if user_id is not None and user_id <= 0:
            errors.append("ID клієнта має бути додатним.")
        flight_id = values.get("flight_id")
        if flight_id is not None and flight_id <= 0:
            errors.append("ID рейсу має бути додатним.")
        return errors
