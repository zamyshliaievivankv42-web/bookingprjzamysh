# Сценарії скріншотів для звіту ЛР2

Нумерація відповідає рисункам у `docs/zvit_LR2.docx`. Місця вставки позначені
в документі як `[ місце для скріншота ]`; після вставки картинку слід
розтягнути на ширину 15–16 см, а сірий прямокутник-підказку видалити.

Перед скріншотами: `MODEL_BACKEND=orm` у `.env`, у базі виконані
`sql/01_schema.sql`, `sql/03_generate.sql` (20 000 / 2 000 / 30 000 / 40 000 /
120 000 рядків), `sql/07_indexes.sql`, `sql/08_trigger.sql`.

| № | Що має бути видно | Як отримати |
|---|---|---|
| 4 | заголовок, рядок «Компонент Model: ORM (SQLAlchemy 2.x, Session + select())», головне меню | `python main.py` |
| 5 | таблиця клієнтів, 50 рядків | меню 1 → users → 1 |
| 6 | «[OK] Запис додано: flight_id=…» | меню 1 → flight → 2 |
| 7 | «[OK] Оновлено рядків: 1» для booking | меню 1 → booking → 3 |
| 8 | «[X] Клієнт з таким email уже зареєстрований.» | users → 2, email, що вже є |
| 9 | «[X] Місто відправлення і прибуття мають відрізнятися.» | flight → 2, однакові міста |
| 10 | результат Q1 і «Час виконання запиту: … мс» | меню 3 → Q1 |
| 11 | `EXPLAIN (ANALYZE, BUFFERS)` Q1 до індексів: Seq Scan on booking | `DROP INDEX idx_booking_flight_seat;` → `SELECT * FROM bench_explain('Q1');` |
| 12 | той самий план після `\i sql/07_indexes.sql` | `SELECT * FROM bench_explain('Q1');` |
| 13 | план Q2 до індексів: Seq Scan on flight, фільтр `@@ plainto_tsquery` | `DROP INDEX idx_flight_route_tsv, idx_flight_departure_price;` → `bench_explain('Q2')` |
| 14 | план Q2 після: Bitmap Index Scan on idx_flight_route_tsv | `\i sql/07_indexes.sql` → `bench_explain('Q2')` |
| 15 | план Q3 після: Bitmap Index Scan за триграмами | `bench_explain('Q3')` |
| 16 | план Q4: Seq Scan, Hash Join, HashAggregate | `bench_explain('Q4')` |
| 17 | план Q5: Seq Scan on booking, рядків майже стільки ж | `bench_explain('Q5')` |
| 18 | таблиця `bench_summary` (Q1–Q5, before_ms, after_ms, speedup) | `SELECT * FROM bench_summary;` |
| 19 | `flight_audit` (paid_bookings = 1, revenue_delta = 300.00, note) і `booking_price_log` (delta = 300.00) | `sql/10_trigger_demo.sql`, сценарій 1 |
| 20 | помилка 23514 з HINT і незмінений рядок flight | сценарій 2 |
| 21 | новий напрямок рейсу B і запис журналу «змінено напрямок» | сценарій 3 |
| 22 | 0 рейсів B, два рядки `booking_archive`, 0 «осиротілих» призначень | сценарій 4 |
| 23 | помилка 23001 «Рейс N не видалено…» і 3 бронювання на місці | сценарій 5 |

## Числа для таблиці 10

Виконати `sql/09_index_bench.sql` (у pgAdmin — блоки КРОК 4 → КРОК 5 → КРОК 6),
відкрити `SELECT * FROM bench_summary;` і перенести `before_ms`, `after_ms`,
`speedup` у таблицю 10 звіту. Медіана трьох прогонів уже обчислена поданням.

## Експорт звіту

`docs/zvit_LR2.docx` → «Файл → Зберегти як → PDF» (або Google Docs: File →
Download → PDF). PDF завантажити в Google Classroom, DOCX — у репозиторій;
посилання на Google Docs вставити в `README.md` і на титульний аркуш.
