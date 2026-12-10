"""Базовий клас моделі: метадані таблиці та спільна валідація."""
from __future__ import annotations

from typing import Iterable

from .fields import Field, is_empty


class Model:
    """Метадані таблиці, якими керується універсальний CRUD-контролер."""

    table: str = ""
    title: str = ""
    pk: tuple[str, ...] = ()
    fields: tuple[Field, ...] = ()
    list_sql: str = ""
    list_columns: tuple[tuple[str, str, int], ...] = ()
    dependents: tuple[tuple[str, str, str], ...] = ()
    order_by: str = ""

    # --- доступ до метаданих -------------------------------------------
    @classmethod
    def field(cls, name: str) -> Field | None:
        for item in cls.fields:
            if item.name == name:
                return item
        return None

    @classmethod
    def insertable(cls) -> tuple[Field, ...]:
        return tuple(f for f in cls.fields if f.insert)

    @classmethod
    def updatable(cls) -> tuple[Field, ...]:
        return tuple(f for f in cls.fields if f.insert and f.editable)

    @classmethod
    def title_of(cls, name: str) -> str:
        item = cls.field(name)
        return item.label if item else name

    @classmethod
    def pk_params(cls, values: dict) -> dict:
        return {name: values[name] for name in cls.pk}

    @classmethod
    def where_pk(cls) -> str:
        return " AND ".join(f"{name} = %({name})s" for name in cls.pk)

    # --- валідація ------------------------------------------------------
    @classmethod
    def validate(cls, values: dict) -> list[str]:
        """Перевірки, які дублюють обмеження БД на рівні застосунку."""
        errors: list[str] = []
        for item in cls.insertable():
            value = values.get(item.name)
            if item.required and is_empty(value) and item.sql_default is None:
                errors.append(f"Поле «{item.label}» є обов'язковим.")
                continue
            if is_empty(value):
                continue
            if item.max_len and isinstance(value, str) and len(value) > item.max_len:
                errors.append(
                    f"Поле «{item.label}»: не більше {item.max_len} символів "
                    f"(введено {len(value)})."
                )
        return errors

    @classmethod
    def all_columns(cls) -> Iterable[str]:
        return (column for column, _, _ in cls.list_columns)
