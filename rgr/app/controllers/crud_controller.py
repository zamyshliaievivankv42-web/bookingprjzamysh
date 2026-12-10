"""Універсальний CRUD-контролер: працює з будь-якою моделлю за метаданими."""
from __future__ import annotations

from ..db import Database
from ..models.base import Model
from ..models.errors import DbError
from ..models.fields import is_empty
from ..views import menus, ui


class CrudController:
    """Один контролер на всі п'ять таблиць — завдяки метаданим моделей."""

    LIST_LIMIT = 50

    def __init__(self, db: Database) -> None:
        self.db = db

    # --- перегляд -------------------------------------------------------
    def list_records(self, model: type[Model]) -> None:
        ui.section(f"{model.title}: список (перші {self.LIST_LIMIT} рядків)")
        try:
            rows = self.db.query(model.list_sql, {"limit": self.LIST_LIMIT})
        except DbError as exc:
            ui.error(str(exc))
            return
        ui.print_table(rows, model.list_columns)

    # --- додавання ------------------------------------------------------
    def add_record(self, model: type[Model]) -> None:
        ui.section(f"{model.title}: додавання запису")
        values = ui.prompt_fields(model.insertable())
        errors = model.validate(values)
        if errors:
            for message in errors:
                ui.error(message)
            ui.warn("Запис не додано.")
            return

        columns: list[str] = []
        params: dict = {}
        for field in model.insertable():
            value = values.get(field.name)
            if is_empty(value):
                if field.sql_default is not None:
                    continue                  # застосується DEFAULT у БД
                params[field.name] = None
            else:
                params[field.name] = value
            columns.append(field.name)

        placeholders = ", ".join(f"%({name})s" for name in columns)
        returning = ", ".join(model.pk)
        sql = (f"INSERT INTO {model.table} ({', '.join(columns)}) "
               f"VALUES ({placeholders}) RETURNING {returning}")
        try:
            row = self.db.one(sql, params)
        except DbError as exc:
            ui.error(str(exc))
            ui.warn("Запис не додано.")
            return
        ui.ok(f"Запис додано: {self._format_pk(row)}")

    # --- редагування ----------------------------------------------------
    def edit_record(self, model: type[Model]) -> None:
        ui.section(f"{model.title}: редагування запису")
        current = self._find(model)
        if current is None:
            return
        ui.info("Порожнє значення залишає поточне поле без змін.")
        values = ui.prompt_fields(model.updatable(), current=current)
        errors = model.validate({**current, **values})
        if errors:
            for message in errors:
                ui.error(message)
            ui.warn("Зміни не збережено.")
            return

        sets = ", ".join(f"{field.name} = %({field.name})s" for field in model.updatable())
        params = {field.name: values.get(field.name) for field in model.updatable()}
        params.update(model.pk_params(current))
        sql = f"UPDATE {model.table} SET {sets} WHERE {model.where_pk()}"
        try:
            affected = self.db.execute(sql, params)
        except DbError as exc:
            ui.error(str(exc))
            ui.warn("Зміни не збережено.")
            return
        ui.ok(f"Оновлено рядків: {affected}.")

    # --- видалення ------------------------------------------------------
    def delete_record(self, model: type[Model]) -> None:
        ui.section(f"{model.title}: видалення запису")
        current = self._find(model)
        if current is None:
            return

        if model.dependents:
            for table, column, label in model.dependents:
                value = current[model.pk[0]]
                count = self.db.related_count(table, column, int(value))
                ui.info(f"Пов'язаних записів у {table} ({label}): {count}")

        if not ui.confirm("Справді видалити запис? (y/n)", False):
            ui.warn("Скасовано.")
            return

        sql = f"DELETE FROM {model.table} WHERE {model.where_pk()}"
        try:
            affected = self.db.execute(sql, model.pk_params(current))
        except DbError as exc:
            ui.error(str(exc))
            ui.warn("Запис не видалено: на нього посилаються інші таблиці "
                    "(ON DELETE RESTRICT).")
            return
        ui.ok(f"Видалено рядків: {affected}.")

    # --- пошук за ключем ------------------------------------------------
    def find_record(self, model: type[Model]) -> None:
        ui.section(f"{model.title}: пошук за первинним ключем")
        current = self._find(model)
        if current is not None:
            self._print_record(model, current)

    # --- допоміжні ------------------------------------------------------
    def _ask_pk(self, model: type[Model]) -> dict | None:
        params: dict = {}
        for name in model.pk:
            value = ui.ask_int(f"  {model.title_of(name)}")
            if value is None:
                ui.warn("Ключ не введено.")
                return None
            params[name] = value
        return params

    def _find(self, model: type[Model]) -> dict | None:
        params = self._ask_pk(model)
        if params is None:
            return None
        sql = f"SELECT * FROM {model.table} WHERE {model.where_pk()}"
        try:
            row = self.db.one(sql, params)
        except DbError as exc:
            ui.error(str(exc))
            return None
        if row is None:
            ui.warn("Запис із таким ключем не знайдено.")
        return row

    @staticmethod
    def _print_record(model: type[Model], row: dict) -> None:
        ui.line("-")
        for field in model.fields:
            print(f"  {field.label:<24}: {ui.fmt(row.get(field.name))}")
        ui.line("-")

    @staticmethod
    def _format_pk(row: dict | None) -> str:
        if not row:
            return "?"
        return ", ".join(f"{key}={ui.fmt(value)}" for key, value in row.items())
