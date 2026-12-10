"""Модель таблиці flight (розклад рейсів)."""
from __future__ import annotations

from .base import Model
from .fields import Field, is_empty


class Flight(Model):
    table = "flight"
    title = "Рейси"
    pk = ("flight_id",)
    fields = (
        Field("flight_id", "ID рейсу", "int", required=False, editable=False,
              insert=False, hint="генерується автоматично"),
        Field("departure_city", "Місто відправлення", "str", max_len=50),
        Field("arrival_city", "Місто прибуття", "str", max_len=50),
        Field("departure", "Відправлення", "datetime", hint="ДД.ММ.РРРР ГГ:ХХ"),
        Field("ticket_price", "Ціна квитка", "decimal"),
    )
    dependents = (
        ("booking", "flight_id", "бронювань"),
        ("service", "flight_id", "призначень транспорту"),
    )
    list_sql = """
        SELECT flight_id, departure_city, arrival_city, departure, ticket_price
        FROM flight
        ORDER BY departure
        LIMIT %(limit)s
    """
    list_columns = (
        ("flight_id", "ID", 8),
        ("departure_city", "Звідки", 16),
        ("arrival_city", "Куди", 16),
        ("departure", "Відправлення", 20),
        ("ticket_price", "Ціна, грн", 10),
    )

    @classmethod
    def validate(cls, values: dict) -> list[str]:
        errors = super().validate(values)
        src = (values.get("departure_city") or "").strip()
        dst = (values.get("arrival_city") or "").strip()
        if src and dst and src.lower() == dst.lower():
            errors.append("Місто відправлення і прибуття мають відрізнятися.")
        price = values.get("ticket_price")
        if price is not None and price < 0:
            errors.append("Ціна квитка не може бути від'ємною.")
        departure = values.get("departure")
        if departure is not None and not is_empty(departure) and departure.year < 2020:
            errors.append("Дата відправлення виглядає помилковою (до 2020 року).")
        return errors
