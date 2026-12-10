"""Контролер пункту 3: параметризовані пошукові запити."""
from __future__ import annotations

from datetime import datetime

from ..db import Database
from ..models import queries, search
from ..models.errors import DbError
from ..models.fields import Field, FieldError
from ..views import menus, ui

DATE_FROM = "01.01.2026"
DATE_TO = "31.12.2027"


class SearchController:
    def __init__(self, db: Database) -> None:
        self.db = db

    def run(self) -> None:
        choice = menus.show("Параметризовані пошукові запити (пункт 3)", menus.SEARCH_MENU)
        handlers = {
            "1": self.query_routes,
            "2": self.query_bookings,
            "3": self.query_carriers,
            "4": self.query_route_load,
        }
        handler = handlers.get(choice)
        if handler is None:
            if choice != "0":
                ui.error("Невідомий пункт меню.")
            return
        handler()

    # --- Q1 -------------------------------------------------------------
    def query_routes(self) -> None:
        ui.section("Q1. Рейси за напрямком, діапазоном дат і цінами")
        from_city = ui.ask("  Місто відправлення (початок назви, Enter = будь-яке)", "Ky")
        to_city = ui.ask("  Місто прибуття (Enter = будь-яке)", "")
        date_from = self._ask_date("  Дата відправлення від", DATE_FROM)
        date_to = self._ask_date("  Дата відправлення до", DATE_TO)
        price_min = ui.ask_decimal("  Ціна від, грн", 0)
        price_max = ui.ask_decimal("  Ціна до, грн", 5000)
        limit = ui.ask_int("  Скільки рядків показати", 20) or 20

        params = {
            "route_from": f"{from_city}%" if from_city else "%",
            "route_to": f"%{to_city}%" if to_city else "%",
            "date_from": date_from,
            "date_to": date_to,
            "price_min": price_min,
            "price_max": price_max,
            "limit": limit,
        }
        self._execute(search.run_routes, params, "routes")

    # --- Q2 -------------------------------------------------------------
    def query_bookings(self) -> None:
        ui.section("Q2. Бронювання за прізвищем, місцем, датою та ознакою оплати")
        surname = ui.ask("  Прізвище (частина, Enter = будь-яке)", "")
        seat_min = ui.ask_int("  Місце від", 1) or 1
        seat_max = ui.ask_int("  Місце до", 60) or 60
        date_from = self._ask_date("  Дата відправлення від", DATE_FROM)
        date_to = self._ask_date("  Дата відправлення до", DATE_TO)
        is_paid = ui.ask_bool("  Лише оплачені", True)
        limit = ui.ask_int("  Скільки рядків показати", 20) or 20

        params = {
            "surname": f"%{surname}%" if surname else "%",
            "seat_min": seat_min,
            "seat_max": seat_max,
            "date_from": date_from,
            "date_to": date_to,
            "is_paid": bool(is_paid),
            "limit": limit,
        }
        self._execute(search.run_bookings, params, "bookings")

    # --- Q3 -------------------------------------------------------------
    def query_carriers(self) -> None:
        ui.section("Q3. Виручка перевізників (GROUP BY / HAVING)")
        min_bookings = ui.ask_int("  Мінімум оплачених бронювань (HAVING)", 1) or 1
        limit = ui.ask_int("  Скільки рядків показати", 10) or 10
        params = {"min_bookings": min_bookings, "limit": limit}
        self._execute(search.run_carrier_revenue, params, "carriers")

    # --- Q4 -------------------------------------------------------------
    def query_route_load(self) -> None:
        ui.section("Q4. Завантаженість напрямків (GROUP BY / HAVING / FILTER)")
        date_from = self._ask_date("  Дата відправлення від", DATE_FROM)
        date_to = self._ask_date("  Дата відправлення до", DATE_TO)
        min_flights = ui.ask_int("  Мінімум рейсів на напрямку (HAVING)", 1) or 1
        limit = ui.ask_int("  Скільки рядків показати", 10) or 10
        params = {
            "date_from": date_from,
            "date_to": date_to,
            "min_flights": min_flights,
            "limit": limit,
        }
        self._execute(search.run_route_load, params, "load")

    # --- допоміжні ------------------------------------------------------
    @staticmethod
    def _ask_date(label: str, default: str) -> datetime:
        field = Field("d", label, "datetime")
        text = ui.ask(label, default)
        try:
            return field.parse(text)
        except FieldError as exc:
            ui.warn(f"Некоректна дата ({exc}), використано {default}.")
            return field.parse(default)

    def _execute(self, runner, params: dict, columns_key: str) -> None:
        try:
            rows, elapsed = runner(self.db, params)
        except DbError as exc:
            ui.error(str(exc))
            return

        ui.print_table(rows, queries.RESULT_COLUMNS[columns_key])
        ui.ok(f"Час виконання запиту: {elapsed:.2f} мс")
        ui.info("Параметри: " + ", ".join(f"{k}={v}" for k, v in params.items()))
