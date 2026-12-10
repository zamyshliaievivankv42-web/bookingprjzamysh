"""Опис полів моделі та розбір введених значень."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation


class FieldError(ValueError):
    """Помилка формату введеного значення."""


def parse_int(raw: str) -> int:
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError) as exc:
        raise FieldError("очікується ціле число") from exc


def parse_decimal(raw: str) -> Decimal:
    text = str(raw).strip().replace(",", ".")
    try:
        return Decimal(text)
    except (InvalidOperation, ValueError) as exc:
        raise FieldError("очікується число, наприклад 1250.50") from exc


def parse_bool(raw: str) -> bool:
    text = str(raw).strip().lower()
    if text in {"y", "yes", "true", "t", "1", "т", "так", "д"}:
        return True
    if text in {"n", "no", "false", "f", "0", "н", "ні", "нет"}:
        return False
    raise FieldError("очікується true/false (можна y/n)")


def parse_datetime(raw: str) -> datetime:
    text = str(raw).strip().replace("T", " ")
    for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise FieldError("очікується дата у форматі ДД.ММ.РРРР або ДД.ММ.РРРР ГГ:ХХ")


PARSERS = {
    "int": parse_int,
    "decimal": parse_decimal,
    "bool": parse_bool,
    "datetime": parse_datetime,
}


@dataclass(frozen=True)
class Field:
    """Опис одного стовпця таблиці."""

    name: str
    label: str
    kind: str = "str"          # str | int | decimal | bool | datetime | fk
    required: bool = True
    max_len: int = 0
    editable: bool = True      # чи можна змінювати після створення
    insert: bool = True        # чи входить у INSERT (PK-identity — ні)
    sql_default: str | None = None   # напр. "NOW()" — тоді порожнє значення пропускається
    hint: str = ""

    def parse(self, raw: str):
        if self.kind == "fk":
            return parse_int(raw)
        parser = PARSERS.get(self.kind)
        if parser is None:
            return str(raw).strip()
        return parser(raw)

    @property
    def placeholder(self) -> str:
        return f"%({self.name})s"


def is_empty(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    return False
