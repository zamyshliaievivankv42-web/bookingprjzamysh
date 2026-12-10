"""Опис і відображення меню застосунку."""
from __future__ import annotations

from typing import Sequence

from . import ui

MenuItem = tuple[str, str]

MAIN_MENU: tuple[MenuItem, ...] = (
    ("1", "Робота з таблицями (перегляд, додавання, редагування, видалення)"),
    ("2", "Генерація тестових даних (пункт 2)"),
    ("3", "Параметризовані пошукові запити (пункт 3)"),
    ("4", "Стан бази даних"),
    ("0", "Вихід"),
)

TABLES_MENU: tuple[MenuItem, ...] = (
    ("1", "users     — клієнти"),
    ("2", "transport — транспортні засоби"),
    ("3", "flight    — рейси"),
    ("4", "booking   — бронювання"),
    ("5", "service   — призначення транспорту на рейси"),
    ("0", "Назад"),
)

ACTIONS_MENU: tuple[MenuItem, ...] = (
    ("1", "Показати список"),
    ("2", "Додати запис"),
    ("3", "Редагувати запис"),
    ("4", "Видалити запис"),
    ("5", "Знайти за первинним ключем"),
    ("0", "Назад"),
)

GENERATE_MENU: tuple[MenuItem, ...] = (
    ("1", "gen_users      — клієнти"),
    ("2", "gen_transport  — транспорт"),
    ("3", "gen_flight     — рейси"),
    ("4", "gen_service    — призначення транспорту"),
    ("5", "gen_booking    — бронювання"),
    ("0", "Назад"),
)

SEARCH_MENU: tuple[MenuItem, ...] = (
    ("1", "Q1: рейси за напрямком (LIKE), діапазоном дат і цін"),
    ("2", "Q2: бронювання за прізвищем, місцем, датою та оплатою"),
    ("3", "Q3: виручка перевізників (GROUP BY / HAVING)"),
    ("4", "Q4: завантаженість напрямків (GROUP BY / HAVING / FILTER)"),
    ("0", "Назад"),
)


def show(title: str, items: Sequence[MenuItem]) -> str:
    ui.section(title)
    for key, text in items:
        print(f"  {key}. {text}")
    ui.line("-")
    return ui.ask("Ваш вибір").strip()


def show_actions(title: str) -> str:
    return show(f"Дії з таблицею {title}", ACTIONS_MENU)
