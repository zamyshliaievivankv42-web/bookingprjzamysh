"""Модель асоціативної таблиці service (транспорт <-> рейс)."""
from __future__ import annotations

from .base import Model
from .fields import Field


class Service(Model):
    table = "service"
    title = "Призначення транспорту"
    pk = ("transport_id", "flight_id")
    fields = (
        Field("transport_id", "ID транспорту", "fk", editable=False,
              hint="transport.transport_id"),
        Field("flight_id", "ID рейсу", "fk", editable=False,
              hint="flight.flight_id"),
        Field("service_date", "Дата обслуговування", "datetime",
              hint="ДД.ММ.РРРР ГГ:ХХ"),
    )
    dependents = ()
    list_sql = """
        SELECT s.transport_id,
               t.number_transport AS transport,
               t.type_transport   AS type,
               s.flight_id,
               f.departure_city || ' -> ' || f.arrival_city AS route,
               s.service_date
        FROM service s
        JOIN transport t ON t.transport_id = s.transport_id
        JOIN flight    f ON f.flight_id    = s.flight_id
        ORDER BY s.transport_id, s.flight_id
        LIMIT %(limit)s
    """
    list_columns = (
        ("transport_id", "Транспорт", 9),
        ("transport", "Номер", 14),
        ("type", "Тип", 10),
        ("flight_id", "Рейс", 6),
        ("route", "Напрямок", 18),
        ("service_date", "Обслуговування", 20),
    )
