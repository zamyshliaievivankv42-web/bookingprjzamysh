"""Головний контролер: меню, навігація, службові екрани."""
from __future__ import annotations

from ..db import Database
from ..models.base import Model
from ..models.booking import Booking
from ..models.errors import DbError
from ..models.flight import Flight
from ..models.service import Service
from ..models.transport import Transport
from ..models.users import Users
from ..views import menus, ui
from .crud_controller import CrudController
from .generate_controller import GenerateController
from .search_controller import SearchController

MODELS: dict[str, type[Model]] = {
    "1": Users,
    "2": Transport,
    "3": Flight,
    "4": Booking,
    "5": Service,
}

TABLES = ("users", "transport", "flight", "booking", "service")


class AppController:
    def __init__(self, db: Database, connection_info: str = "") -> None:
        self.db = db
        self.connection_info = connection_info
        self.crud = CrudController(db)
        self.generate = GenerateController(db)
        self.search = SearchController(db)

    # --- головний цикл --------------------------------------------------
    def run(self) -> None:
        while True:
            self.show_banner()
            choice = menus.show("Головне меню", menus.MAIN_MENU)
            if choice == "0":
                ui.info("Завершення роботи.")
                return
            if choice == "1":
                self.tables_menu()
            elif choice == "2":
                self.generate.run()
                ui.pause()
            elif choice == "3":
                self.search.run()
                ui.pause()
            elif choice == "4":
                self.show_state()
                ui.pause()
            else:
                ui.error("Невідомий пункт меню.")

    # --- екрани ---------------------------------------------------------
    @staticmethod
    def show_banner() -> None:
        from config import APP_TITLE
        ui.header(APP_TITLE)

    def tables_menu(self) -> None:
        while True:
            self.show_banner()
            choice = menus.show("Таблиці бази даних", menus.TABLES_MENU)
            if choice == "0":
                return
            model = MODELS.get(choice)
            if model is None:
                ui.error("Невідомий пункт меню.")
                continue
            self.actions_menu(model)

    def actions_menu(self, model: type[Model]) -> None:
        while True:
            self.show_banner()
            choice = menus.show_actions(model.title)
            if choice == "0":
                return
            if choice == "1":
                self.crud.list_records(model)
            elif choice == "2":
                self.crud.add_record(model)
            elif choice == "3":
                self.crud.edit_record(model)
            elif choice == "4":
                self.crud.delete_record(model)
            elif choice == "5":
                self.crud.find_record(model)
            else:
                ui.error("Невідомий пункт меню.")
                continue
            ui.pause()

    def show_state(self) -> None:
        ui.section("Стан бази даних")
        if self.connection_info:
            ui.info(f"Підключення: {self.connection_info}")
        try:
            version = self.db.scalar("SELECT version() AS v")
            dbname = self.db.scalar("SELECT current_database() AS v")
            ui.info(f"База: {dbname}")
            ui.info(f"Сервер: {version}")
            ui.section("Кількість рядків")
            ui.print_table(self.db.table_counts(TABLES),
                           (("table_name", "Таблиця", 12), ("rows", "Рядків", 14)))
            ui.section("Розмір таблиць (дані + індекси)")
            ui.print_table(self.db.table_sizes(TABLES),
                           (("table_name", "Таблиця", 12),
                            ("total_size", "Розмір", 12)))
            functions = self.db.query(
                """
                SELECT p.proname AS name
                FROM pg_proc p
                JOIN pg_namespace n ON n.oid = p.pronamespace
                WHERE n.nspname = 'public' AND p.proname LIKE 'gen\\_%'
                ORDER BY p.proname
                """
            )
            names = ", ".join(row["name"] for row in functions) or "не створені"
            ui.info(f"Функції генерації: {names}")
        except DbError as exc:
            ui.error(str(exc))
