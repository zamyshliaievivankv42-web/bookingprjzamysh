"""Консольний інтерфейс: вивід таблиць, введення значень, повідомлення."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Iterable, Sequence

from ..models.fields import Field, FieldError

WIDTH = 100


# --- оформлення ---------------------------------------------------------
def line(char: str = "-", width: int = WIDTH) -> None:
    print(char * width)


def header(title: str) -> None:
    line("=")
    print(title.upper().center(WIDTH))
    line("=")


def section(title: str) -> None:
    print()
    line("-")
    print(title)
    line("-")


def ok(message: str) -> None:
    print(f"[OK] {message}")


def info(message: str) -> None:
    print(f"[i] {message}")


def warn(message: str) -> None:
    print(f"[!] {message}")


def error(message: str) -> None:
    print(f"[X] {message}")


def pause(message: str = "Натисніть Enter, щоб продовжити...") -> None:
    try:
        input(message)
    except (EOFError, KeyboardInterrupt):
        print()


# --- форматування значень ----------------------------------------------
def fmt(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "так" if value else "ні"
    if isinstance(value, datetime):
        return value.strftime("%d.%m.%Y %H:%M")
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def print_table(rows: Sequence[dict], columns: Sequence[tuple[str, str, int]]) -> None:
    if not rows:
        info("Немає рядків для показу.")
        return

    cells: list[list[str]] = []
    widths = [min(width, max(len(title), 1)) for _, title, width in columns]
    for row in rows:
        current = []
        for index, (key, _, width) in enumerate(columns):
            text = fmt(row.get(key))
            if len(text) > width:
                text = text[: max(width - 1, 1)] + "~"
            current.append(text)
            widths[index] = min(width, max(widths[index], len(text)))
        cells.append(current)

    head = "  ".join(title[:width].ljust(width) for (_, title, _), width in zip(columns, widths))
    print(head)
    line("-", len(head))
    for current in cells:
        print("  ".join(text.ljust(width) for text, width in zip(current, widths)))
    line("-", len(head))
    info(f"Рядків: {len(rows)}")


# --- введення -----------------------------------------------------------
def ask(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default not in (None, "") else ""
    try:
        raw = input(f"{label}{suffix}: ")
    except EOFError:
        return default or ""
    raw = raw.strip()
    return raw if raw else (default or "")


def ask_int(label: str, default: int | None = None) -> int | None:
    while True:
        raw = ask(label, str(default) if default is not None else None)
        if raw == "":
            return None
        try:
            return int(raw)
        except ValueError:
            error("Очікується ціле число. Спробуйте ще раз.")


def ask_decimal(label: str, default: Decimal | None = None) -> Decimal | None:
    while True:
        raw = ask(label, str(default) if default is not None else None)
        if raw == "":
            return None
        try:
            return Decimal(raw.replace(",", "."))
        except Exception:  # noqa: BLE001 - достатньо повідомлення
            error("Очікується число, наприклад 1250.50.")


def ask_bool(label: str, default: bool | None = None) -> bool | None:
    hint = "y/n" if default is None else ("y" if default else "n")
    while True:
        raw = ask(f"{label} (y/n)", hint).strip().lower()
        if raw in {"y", "yes", "true", "1", "т", "так", "д"}:
            return True
        if raw in {"n", "no", "false", "0", "н", "ні"}:
            return False
        error("Введіть y (так) або n (ні).")


def confirm(question: str, default: bool = False) -> bool:
    return bool(ask_bool(question, default))


def prompt_field(field: Field, current: Any = None) -> Any:
    """Запитує одне поле. Порожній рядок = None (значення за замовчуванням)."""
    flags = []
    if field.required and field.sql_default is None:
        flags.append("обов'язково")
    if field.max_len:
        flags.append(f"до {field.max_len} симв.")
    if field.hint:
        flags.append(field.hint)
    label = f"  {field.label}"
    if flags:
        label += " (" + ", ".join(flags) + ")"

    shown = "" if current is None else fmt(current)
    while True:
        raw = ask(label, shown if shown else None)
        if raw == "":
            return None
        try:
            return field.parse(raw)
        except FieldError as exc:
            error(f"{field.label}: {exc}")


def prompt_fields(fields: Iterable[Field], current: dict | None = None) -> dict:
    values: dict = {}
    for field in fields:
        old = current.get(field.name) if current else None
        value = prompt_field(field, old)
        values[field.name] = value if value is not None else old
    return values
