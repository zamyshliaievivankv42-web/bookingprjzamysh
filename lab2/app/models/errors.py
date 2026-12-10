"""Перетворення помилок PostgreSQL у зрозумілі повідомлення."""
from __future__ import annotations

CONNECTION_MESSAGE = (
    "Не вдалося підключитися до бази даних. Перевірте, що сервер PostgreSQL "
    "запущено, базу створено (sql/01_schema.sql) і параметри у файлі .env "
    "відповідають вашим налаштуванням."
)

# SQLSTATE -> текст
SQLSTATE_MESSAGES = {
    "23505": "Порушено унікальність: такий запис уже існує.",
    "23503": "Порушено зовнішній ключ: пов'язаного запису не існує "
             "або запис ще використовується.",
    "23514": "Порушено перевірку CHECK: значення не відповідає обмеженням.",
    "23502": "Не заповнено обов'язкове поле (NOT NULL).",
    "22P02": "Неправильний формат значення для цього типу даних.",
    "22003": "Числове значення виходить за допустимий діапазон.",
    "22023": "Неприпустиме значення параметра.",
    "40001": "Конфлікт транзакцій, повторіть операцію.",
    "42P01": "Таблиця не існує: схему не створено (sql/01_schema.sql).",
    "42501": "Недостатньо прав для виконання операції.",
}

# Ім'я обмеження -> людське пояснення
CONSTRAINT_MESSAGES = {
    "uq_users_email": "Клієнт з таким email уже зареєстрований.",
    "chk_users_email": "Email має містити символ '@' і точку в домені.",
    "chk_users_name": "Ім'я та прізвище не можуть бути порожніми.",
    "uq_transport_number": "Транспортний засіб з таким номером уже є в базі.",
    "chk_transport_type": "Тип транспорту: Bus, Minibus, Train або Plane.",
    "chk_transport_capacity": "Місткість має бути додатним числом.",
    "chk_transport_carrier": "Назва перевізника не може бути порожньою.",
    "chk_flight_price": "Ціна квитка не може бути від'ємною.",
    "chk_flight_cities": "Місто відправлення і прибуття мають відрізнятися.",
    "uq_booking_seat": "Це місце на цьому рейсі вже заброньоване.",
    "chk_booking_seat": "Номер місця має бути додатним.",
    "fk_booking_user": "Клієнта з таким ID не існує.",
    "fk_booking_flight": "Рейсу з таким ID не існує.",
    "fk_service_transport": "Транспорту з таким ID не існує.",
    "fk_service_flight": "Рейсу з таким ID не існує.",
}


class DbError(Exception):
    """Помилка рівня бази даних з готовим текстом для користувача."""


def describe(exc: BaseException) -> str:
    """Будує повідомлення для користувача з винятку psycopg."""
    sqlstate = getattr(exc, "sqlstate", None) or ""
    diag = getattr(exc, "diag", None)
    constraint = getattr(diag, "constraint_name", None) if diag else None

    if constraint and constraint in CONSTRAINT_MESSAGES:
        return CONSTRAINT_MESSAGES[constraint]
    if sqlstate in SQLSTATE_MESSAGES:
        return SQLSTATE_MESSAGES[sqlstate]
    text = str(exc).strip().splitlines()
    return text[0] if text else "Невідома помилка бази даних."
