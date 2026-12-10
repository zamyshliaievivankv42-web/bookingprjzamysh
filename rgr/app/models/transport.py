"""Модель таблиці transport."""
from __future__ import annotations

from .base import Model
from .fields import Field

TRANSPORT_TYPES = ("Bus", "Minibus", "Train", "Plane")


class Transport(Model):
    table = "transport"
    title = "Транспортні засоби"
    pk = ("transport_id",)
    fields = (
        Field("transport_id", "ID транспорту", "int", required=False, editable=False,
              insert=False, hint="генерується автоматично"),
        Field("type_transport", "Тип", "str", max_len=20,
              hint="Bus / Minibus / Train / Plane"),
        Field("number_transport", "Номер", "str", max_len=20),
        Field("capacity", "Місткість", "int"),
        Field("carrier", "Перевізник", "str", max_len=50),
    )
    dependents = (("service", "transport_id", "призначень на рейси"),)
    list_sql = """
        SELECT transport_id, type_transport, number_transport, capacity, carrier
        FROM transport
        ORDER BY transport_id
        LIMIT %(limit)s
    """
    list_columns = (
        ("transport_id", "ID", 8),
        ("type_transport", "Тип", 10),
        ("number_transport", "Номер", 14),
        ("capacity", "Місць", 7),
        ("carrier", "Перевізник", 24),
    )

    @classmethod
    def validate(cls, values: dict) -> list[str]:
        errors = super().validate(values)
        kind = values.get("type_transport")
        if kind and kind not in TRANSPORT_TYPES:
            errors.append("Тип транспорту: " + ", ".join(TRANSPORT_TYPES) + ".")
        capacity = values.get("capacity")
        if capacity is not None and capacity <= 0:
            errors.append("Місткість має бути більшою за нуль.")
        if capacity is not None and capacity > 1000:
            errors.append("Місткість виглядає нереалістичною (максимум 1000).")
        return errors
