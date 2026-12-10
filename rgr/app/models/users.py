"""Модель таблиці users."""
from __future__ import annotations

from .base import Model
from .fields import Field, is_empty


class Users(Model):
    table = "users"
    title = "Клієнти"
    pk = ("user_id",)
    fields = (
        Field("user_id", "ID клієнта", "int", required=False, editable=False,
              insert=False, hint="генерується автоматично"),
        Field("first_name", "Ім'я", "str", max_len=50),
        Field("last_name", "Прізвище", "str", max_len=50),
        Field("email", "Email", "str", max_len=100),
        Field("date_registration", "Дата реєстрації", "datetime", required=False,
              sql_default="NOW()", hint="порожньо = поточний момент"),
    )
    dependents = (("booking", "user_id", "бронювань"),)
    list_sql = """
        SELECT user_id, last_name, first_name, email, date_registration
        FROM users
        ORDER BY user_id
        LIMIT %(limit)s
    """
    list_columns = (
        ("user_id", "ID", 8),
        ("last_name", "Прізвище", 16),
        ("first_name", "Ім'я", 14),
        ("email", "Email", 32),
        ("date_registration", "Реєстрація", 20),
    )

    @classmethod
    def validate(cls, values: dict) -> list[str]:
        errors = super().validate(values)
        email = (values.get("email") or "").strip()
        if email:
            local, _, domain = email.partition("@")
            if not local or "." not in domain:
                errors.append("Email має бути у форматі name@domain.tld.")
        return errors
