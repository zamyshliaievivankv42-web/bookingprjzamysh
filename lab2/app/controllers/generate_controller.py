"""Контролер пункту 2: пакетна генерація тестових даних на сервері."""
from __future__ import annotations

from ..db import Database
from ..models import search
from ..models.errors import DbError
from ..views import menus, ui

GENERATORS = {
    "1": ("gen_users", "клієнтів"),
    "2": ("gen_transport", "транспортних засобів"),
    "3": ("gen_flight", "рейсів"),
    "4": ("gen_service", "призначень транспорту"),
    "5": ("gen_booking", "бронювань"),
}

TABLES = ("users", "transport", "flight", "booking", "service")


class GenerateController:
    def __init__(self, db: Database) -> None:
        self.db = db

    def run(self) -> None:
        choice = menus.show("Генерація тестових даних (пункт 2)", menus.GENERATE_MENU)
        if choice == "0":
            return
        spec = GENERATORS.get(choice)
        if spec is None:
            ui.error("Невідомий пункт меню.")
            return
        function, label = spec

        ui.info("Дані створюються на сервері викликом PL/pgSQL-функції "
                f"public.{function}(n).")
        count = ui.ask_int("Кількість рядків", 1000)
        if not count or count <= 0:
            ui.warn("Кількість має бути додатним числом.")
            return
        if count > 500000:
            ui.warn("За один виклик можна згенерувати не більше 500000 рядків.")
            return
        if not ui.confirm(f"Згенерувати {count} рядків ({label})?", True):
            ui.warn("Скасовано.")
            return

        try:
            inserted, elapsed = search.run_generator(self.db, function, count)
        except DbError as exc:
            ui.error(str(exc))
            return

        ui.ok(f"Вставлено {inserted} нових рядків ({label}) за {elapsed:.1f} мс; "
              f"запитано {count}.")
        self.show_counts()

    def show_counts(self) -> None:
        try:
            rows = self.db.table_counts(TABLES)
        except DbError as exc:
            ui.error(str(exc))
            return
        ui.section("Поточний обсяг таблиць")
        ui.print_table(rows, (("table_name", "Таблиця", 12), ("rows", "Рядків", 12)))
