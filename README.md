[lab1_README.md](https://github.com/user-attachments/files/36130923/lab1_README.md)
# Лабораторна робота №1 — «Проектування бази даних та базові операції PostgreSQL»

**Дисципліна:** Бази даних
**Тема:** Онлайн-платформа для бронювання квитків на міжміський транспорт
**СУБД:** PostgreSQL 18 · **Інструмент:** pgAdmin 4

## Предметна галузь

Платформа, де користувач обирає рейс міжміського транспорту (автобус, мінібус, потяг, літак),
бронює конкретне місце та оплачує квиток. Перевізники мають парк транспортних засобів, які
призначаються на рейси.

## Модель даних

4 сутності та 3 зв'язки (два 1:N і один N:M з атрибутом):

| Сутність | Таблиця | Первинний ключ | Атрибути |
|---|---|---|---|
| Користувач | `users` | `user_id` | first_name, last_name, email, date_registration |
| Транспортний засіб | `transport` | `transport_id` | type_transport, number_transport, capacity, carrier |
| Рейс | `flight` | `flight_id` | departure_city, arrival_city, departure, ticket_price |
| Бронювання | `booking` | `booking_id` | user_id (FK), flight_id (FK), date_booking, seat |

Зв'язок **N:M «Обслуговування»** між `transport` і `flight` з атрибутом `service_date`
перетворено в таблицю `service` зі складеним ключем `(transport_id, flight_id)`.

Зв'язки 1:N реалізовано зовнішніми ключами `booking.user_id` → `users` та
`booking.flight_id` → `flight`.

## Структура репозиторію

```
lab1/
├── lab1_db.sql          # DDL + тестові дані одним скриптом
├── README.md            # цей файл
├── Zvit_LR1.pdf         # звіт (PDF)
├── er_model.png         # концептуальна ER-модель (нотація Чена)
└── db_schema.png        # логічна схема БД (таблиці, PK/FK, типи)
```

## Як запустити

1. Створити базу: `CREATE DATABASE booking_db;`
2. У pgAdmin 4 підключитися до `booking_db` → **Query Tool** → відкрити `lab1_db.sql` → **Execute (F5)**.
3. Перевірити результат:
   ```sql
   SELECT * FROM public.booking;
   ```

Скрипт виконується в транзакції (`BEGIN … COMMIT`), тому при помилці БД не залишиться
в напівствореному стані.

## Обмеження цілісності

- `NOT NULL` — усі змістові стовпці;
- `UNIQUE` — `users.email`, `transport.number_transport`, а також `(flight_id, seat)`
  у `booking` (одне місце на рейсі — один раз);
- `CHECK` — `capacity > 0`, `ticket_price >= 0`, `seat > 0`,
  `type_transport IN (...)`, `departure_city <> arrival_city`;
- `FOREIGN KEY` — `booking` → `users`/`flight` з `ON DELETE RESTRICT`
  (історію бронювань не можна втратити), `service` → `transport`/`flight` з `ON DELETE CASCADE`;
- Перевірка `seat <= capacity` потребує тригера, бо `CHECK` не звертається до інших таблиць.

## Нормалізація

Схема відповідає 1НФ, 2НФ і 3НФ (фактично — НФБК), див. розділ 3 звіту.
Ключові рішення: складений атрибут «маршрут» розбито на два стовпці; дані про транспорт
вилучено з `flight`, щоб уникнути транзитивної залежності.
