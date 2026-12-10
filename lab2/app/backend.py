"""Вибір реалізації компонента Model.

Застосунок підтримує дві реалізації з однаковим інтерфейсом:

* ``sql`` - початкова (РГР): psycopg 3 і SQL-рядки вручну;
* ``orm`` - ЛР2: SQLAlchemy 2.x, об'єктний CRUD і сесії.

Перемикач - змінна MODEL_BACKEND у .env. View і Controller про вибір
не знають: обидві реалізації повертають ті самі структури даних.
"""
from __future__ import annotations

import config
from app.models.errors import DbError


def create_database():
    """Повертає об'єкт доступу до БД відповідно до MODEL_BACKEND."""
    if config.MODEL_BACKEND == "sql":
        from app.db import Database

        return Database(config.dsn())

    if config.MODEL_BACKEND == "orm":
        from app.orm.database import OrmDatabase

        return OrmDatabase()

    raise DbError(
        f"Невідомий MODEL_BACKEND={config.MODEL_BACKEND!r}; "
        "допустимі значення: orm, sql."
    )


def backend_title() -> str:
    if config.MODEL_BACKEND == "sql":
        return "psycopg 3, SQL вручну"
    if config.MODEL_BACKEND == "orm":
        return "SQLAlchemy 2.x, Session + select()"
    return "невідомий бекенд"
