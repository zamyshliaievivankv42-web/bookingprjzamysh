"""Точка входу консольного застосунку.

Запуск:
    python main.py

Параметри підключення беруться з .env (див. .env.example) або зі
змінних середовища DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD.
"""
from __future__ import annotations

import sys

import config
from app.controllers.app_controller import AppController
from app.db import Database
from app.models.errors import DbError
from app.views import ui


def _configure_stdout() -> None:
    """UTF-8 у консолі Windows, щоб кирилиця не ламалася."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def main() -> int:
    _configure_stdout()
    ui.header(config.APP_TITLE)
    ui.info(f"Версія {config.APP_VERSION}")
    ui.info(f"Підключення: {config.safe_dsn()}")

    db = Database(config.dsn())
    try:
        db.connect()
    except DbError as exc:
        ui.error(str(exc))
        return 1
    ui.ok("Підключення до PostgreSQL встановлено.")

    try:
        AppController(db, config.safe_dsn()).run()
    except KeyboardInterrupt:
        print()
        ui.warn("Роботу перервано користувачем (Ctrl+C).")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
