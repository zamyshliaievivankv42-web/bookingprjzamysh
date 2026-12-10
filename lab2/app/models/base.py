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

    # --- доступ до даних через ORM (ЛР2) -------------------------------
    # Імпорт усередині методів, а не на рівні модуля: по-перше, SQL-бекенд
    # (MODEL_BACKEND=sql) не повинен вимагати SQLAlchemy; по-друге,
    # app.models -> app.orm -> app.models.errors на рівні модулів дав би
    # циклічний імпорт. Назви, параметри й структура повернених значень
    # збігаються з тим, що Controller очікував від SQL-версії.
    @classmethod
    def list_rows(cls, limit: int = 50) -> list[dict]:
        """Список рядків (замінює виконання cls.list_sql)."""
        from ..orm import store

        return store.list_rows(cls.table, limit)

    @classmethod
    def find(cls, pk: dict) -> dict | None:
        """Один рядок за первинним ключем (замінює SELECT * WHERE pk)."""
        from ..orm import store

        return store.find(cls.table, pk)

    @classmethod
    def create(cls, values: dict) -> dict:
        """INSERT через Session.add(); повертає значення первинного ключа."""
        from ..orm import store

        return store.create(cls.table, values)

    @classmethod
    def update(cls, pk: dict, values: dict) -> int:
        """UPDATE через Session; повертає кількість змінених рядків."""
        from ..orm import store

        return store.update(cls.table, pk, values)

    @classmethod
    def delete(cls, pk: dict) -> int:
        """DELETE через Session; обмеження БД спрацьовують як і раніше."""
        from ..orm import store

        return store.delete(cls.table, pk)

    @classmethod
    def related_count(cls, table: str, column: str, value: int) -> int:
        """Скільки рядків table посилаються на value (для RESTRICT)."""
        from ..orm import store

        return store.related_count(table, column, value)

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
