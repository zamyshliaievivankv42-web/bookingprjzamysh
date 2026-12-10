"""Сценарій перевірки ORM-шару: CRUD, пошук, обмеження цілісності.

Запуск:
    python -m app.orm.smoke

Сценарій не потребує консольного меню: він послідовно виконує ті самі
операції, що й пункт 1 застосунку, і друкує результат. Його зручно
використовувати для скріншотів звіту ЛР2.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from app.models.booking import Booking
from app.models.errors import DbError
from app.models.flight import Flight
from app.models.users import Users
from app.orm import store
from app.orm.database import OrmDatabase
from app.views import ui

DEMO_EMAIL = "orm.demo.trigger@mail.test"


def main() -> int:
    ui.header("ЛР2: перевірка ORM-шару (SQLAlchemy 2.x)")
    db = OrmDatabase()
    try:
        db.connect()
    except DbError as exc:
        ui.error(str(exc))
        return 1
    ui.ok("Підключення через Engine SQLAlchemy встановлено.")

    # --- 1. Перегляд ----------------------------------------------------
    ui.section("1. Перегляд списку клієнтів: Users.list_rows(5)")
    ui.print_table(Users.list_rows(5), Users.list_columns)

    # --- 2. Створення ---------------------------------------------------
    ui.section("2. Створення клієнта через Session.add()")
    created_id = None
    try:
        created = Users.create(
            {"first_name": "Oleh", "last_name": "Ormenko", "email": DEMO_EMAIL}
        )
        created_id = created["user_id"]
        ui.ok(f"INSERT виконано, IDENTITY повернула user_id={created_id}")
    except DbError as exc:
        ui.error(str(exc))

    # --- 3. Помилка UNIQUE ----------------------------------------------
    ui.section("3. Повторний INSERT того самого email (uq_users_email)")
    try:
        Users.create(
            {"first_name": "Oleh", "last_name": "Ormenko", "email": DEMO_EMAIL}
        )
        ui.error("Помилки не сталося - це не очікуваний результат.")
    except DbError as exc:
        ui.ok(f"Очікувана помилка обмеження: {exc}")

    # --- 4. Помилка CHECK -----------------------------------------------
    ui.section("4. Рейс з однаковими містами (chk_flight_cities)")
    try:
        Flight.create(
            {
                "departure_city": "Київ",
                "arrival_city": "Київ",
                "departure": datetime.now() + timedelta(days=30),
                "ticket_price": 100,
            }
        )
        ui.error("Помилки не сталося - це не очікуваний результат.")
    except DbError as exc:
        ui.ok(f"Очікувана помилка обмеження: {exc}")

    # --- 5. Пошук і редагування ------------------------------------------
    ui.section("5. Пошук бронювання за ключем і зміна ознаки оплати")
    booking_id = db.scalar("SELECT min(booking_id) AS v FROM booking")
    if booking_id is None:
        ui.warn("Таблиця booking порожня: спочатку виконайте sql/03_generate.sql.")
    else:
        row = Booking.find({"booking_id": int(booking_id)})
        ui.info(f"До зміни: booking_id={row['booking_id']}, is_paid={row['is_paid']}")
        affected = Booking.update(
            {"booking_id": int(booking_id)}, {"is_paid": not row["is_paid"]}
        )
        after = Booking.find({"booking_id": int(booking_id)})
        ui.ok(f"UPDATE виконано, рядків: {affected}, is_paid={after['is_paid']}")
        # повертаємо початкове значення, щоб не змінювати дані РГР
        Booking.update({"booking_id": int(booking_id)}, {"is_paid": row["is_paid"]})

    # --- 6. Помилка зовнішнього ключа -------------------------------------
    ui.section("6. Видалення клієнта, який має бронювання (fk_booking_user)")
    user_id = db.scalar("SELECT min(user_id) AS v FROM booking")
    if user_id is not None:
        count = Users.related_count("booking", "user_id", int(user_id))
        ui.info(f"Пов'язаних бронювань у клієнта {user_id}: {count}")
        try:
            Users.delete({"user_id": int(user_id)})
            ui.error("Запис видалено - це не очікуваний результат.")
        except DbError as exc:
            ui.ok(f"Очікувана відмова ON DELETE RESTRICT: {exc}")

    # --- 7. Службові підрахунки й агрегатний ORM-запит ---------------------
    ui.section("7. Кількість рядків (select(func.count()))")
    ui.print_table(
        db.table_counts(("users", "transport", "flight", "booking", "service")),
        (("table_name", "Таблиця", 12), ("rows", "Рядків", 14)),
    )

    ui.section("8. Виручка перевізників через select()/GROUP BY/HAVING")
    rows = store.carrier_revenue(
        datetime(2026, 1, 1), datetime(2027, 12, 31), min_paid=1
    )
    ui.print_table(
        rows[:5],
        (
            ("carrier", "Перевізник", 20),
            ("flights", "Рейсів", 9),
            ("paid_bookings", "Оплат", 8),
            ("revenue", "Виручка, грн", 14),
        ),
    )

    # --- 9. Прибирання ----------------------------------------------------
    if created_id is not None:
        ui.section("9. Прибирання тестового клієнта")
        try:
            Users.delete({"user_id": created_id})
            ui.ok(f"Тестового клієнта user_id={created_id} видалено.")
        except DbError as exc:
            ui.error(str(exc))

    db.close()
    ui.ok("Сценарій завершено.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
