"""Конфігурація застосунку.

Параметри підключення читаються зі змінних середовища, а якщо їх немає —
з файлу .env у корені проєкту (мінімальний парсер, без зовнішніх бібліотек).
Файл .env у репозиторій не додається, у репозиторії є .env.example.
"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"


def load_env(path: Path = ENV_FILE) -> None:
    """Читає KEY=VALUE з .env, не перетираючи вже задані змінні."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "booking_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

APP_TITLE = "Система бронювання квитків на транспорт"
APP_VERSION = "1.0"


def dsn() -> str:
    """Рядок підключення у форматі libpq."""
    return (
        f"host={DB_HOST} port={DB_PORT} dbname={DB_NAME} "
        f"user={DB_USER} password={DB_PASSWORD} connect_timeout=5"
    )


def safe_dsn() -> str:
    """Той самий рядок, але без пароля — для виводу на екран."""
    return f"host={DB_HOST} port={DB_PORT} dbname={DB_NAME} user={DB_USER}"
