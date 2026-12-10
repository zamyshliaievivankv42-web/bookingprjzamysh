# Лабораторна робота № 2. ORM, індекси та тригери PostgreSQL

Дисципліна «Бази даних та засоби управління», осінь 2026 року.
Студент: Замишляєв Іван Вікторович, група КВ-42.
Керівник: Павловський В. І.

**Варіант 5:** індекси **B-tree + GIN**; тригер **BEFORE UPDATE, DELETE**.

**Звіт (Google Docs):** `<вставити посилання на Google Docs після завантаження>`
(у репозиторії також лежить `docs/zvit_LR2.docx` — його експорт у PDF і є звітом).

---

## 1. Що потрібно було зробити

1. Реалізувати альтернативну реалізацію компонента **Model** застосунку РГР
   засобами **SQLAlchemy 2.x** (ORM), зберігши функціональний інтерфейс
   Model і поведінку користувацьких сценаріїв; View і Controller мають
   працювати з новою реалізацією.
2. Дослідити два призначені варіантом типи індексів (**B-tree** і **GIN**)
   на 4–5 змістовних запитах до бази РГР: плани `EXPLAIN (ANALYZE, BUFFERS)`
   і вимірювання до/після створення індексів, окремо — випадок, коли індекс
   не використовується або не дає виграшу.
3. Розробити тригерну функцію PL/pgSQL і тригер для двох подій
   (**BEFORE UPDATE, DELETE**) зі змістовним правилом предметної області,
   використанням `NEW`/`OLD`, `IF`/`CASE`, курсора та блоку `EXCEPTION`,
   і перевірити його щонайменше трьома сценаріями.

Пакетна генерація 100 000+ рядків залишилась SQL-операцією PostgreSQL
(`sql/03_generate.sql`) — на поелементне створення об'єктів ORM її не
переписували.

---

## 2. Що додано порівняно з РГР

| Додано | Призначення |
|---|---|
| `app/orm/entities.py` | 5 ORM-класів: PK, FK, типи, обмеження, `relationship()` |
| `app/orm/session.py` | `Engine`, фабрика сесій, `session_scope()` з commit/rollback |
| `app/orm/repositories.py` | об'єктний CRUD (`select()`, `add()`, `delete()`), ті самі псевдоніми колонок, що й у `list_sql` |
| `app/orm/store.py` | фасад Model: `list_rows/find/create/update/delete/related_count`, службові підрахунки, агрегатний запит |
| `app/orm/database.py` | `OrmDatabase` — заміна `app.db.Database` з тим самим інтерфейсом |
| `app/orm/smoke.py` | сценарій перевірки ORM-шару (докази для звіту) |
| `app/backend.py` | вибір реалізації Model: `orm` (ЛР2) або `sql` (РГР) |
| `app/models/base.py` | +6 класових методів доступу до даних через ORM |
| `sql/07_indexes.sql` | B-tree + GIN індекси варіанта |
| `sql/08_trigger.sql` | таблиці журналу, тригерна функція, `CREATE TRIGGER` |
| `sql/09_index_bench.sql` | протокол вимірювань `EXPLAIN (ANALYZE, BUFFERS)` до/після |
| `sql/10_trigger_demo.sql` | 5 сценаріїв перевірки тригера |
| `docs/zvit_LR2.docx` | звіт ЛР2, `docs/scenarios_lr2.md` — сценарії скріншотів |

Початкова SQL-реалізація Model (`app/db.py`, SQL-рядки в контролерах)
збережена: вона вмикається змінною `MODEL_BACKEND=sql`.
View (`app/views/*`) не змінювався взагалі; у `CrudController` замінено
п'ять рядків доступу до даних (див. розділ 6).

---

## 3. Структура проєкту

```
bookingprjzamysh/
├── config.py                  # .env, dsn(), sqlalchemy_url(), MODEL_BACKEND
├── main.py                    # точка входу, вибір бекенда Model
├── requirements.txt           # SQLAlchemy 2.x + psycopg 3
├── .env.example
├── app/
│   ├── backend.py             # фабрика: orm | sql
│   ├── db.py                  # SQL-версія Model (РГР)
│   ├── models/                # метадані таблиць, валідація, SQL-запити
│   │   ├── base.py            # Model: метадані + методи ORM-доступу
│   │   ├── fields.py  errors.py  users.py  transport.py
│   │   ├── flight.py  booking.py  service.py
│   │   ├── queries.py         # 4 параметризовані запити (SQL)
│   │   └── search.py          # виконання запитів і генераторів
│   ├── orm/                   # ЛР2: ORM-реалізація Model
│   │   ├── entities.py  session.py  repositories.py
│   │   ├── store.py  database.py  smoke.py
│   ├── views/                 # ui.py, menus.py (без змін)
│   └── controllers/           # app_/crud_/generate_/search_controller.py
├── sql/
│   ├── 01_schema.sql 02_seed.sql 03_generate.sql
│   ├── 04_queries.sql 05_checks.sql 06_reset.sql
│   ├── 07_indexes.sql         # ЛР2, пункт 2
│   ├── 08_trigger.sql         # ЛР2, пункт 3
│   ├── 09_index_bench.sql     # ЛР2, вимірювання
│   └── 10_trigger_demo.sql    # ЛР2, сценарії тригера
└── docs/
    ├── zvit_LR2.docx  zvit_RGR.docx
    ├── scenarios_lr2.md       # що саме має бути на кожному скріншоті
    └── img/                   # er.png, schema.png, orm_relations.png
```

---

## 4. Запуск

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # Linux / macOS
pip install -r requirements.txt

copy .env.example .env            # Windows
cp .env.example .env              # Linux / macOS
# у .env: DB_PASSWORD, за потреби MODEL_BACKEND=orm|sql

python main.py                    # застосунок (ORM-версія Model)
python -m app.orm.smoke           # сценарій перевірки ORM-шару
```

Версії, на яких виконувалась робота: PostgreSQL 16, Python 3.12,
SQLAlchemy 2.0.x, psycopg 3.2.x, pgAdmin 4.

---

## 5. Порядок SQL-скриптів для ЛР2

У базі `booking_db` після скриптів ЛР1/РГР:

```
sql/01_schema.sql      # якщо база створюється з нуля
sql/02_seed.sql
sql/03_generate.sql    # функції генерації
SELECT gen_users(20000); SELECT gen_transport(2000); SELECT gen_flight(30000);
SELECT gen_service(40000); SELECT gen_booking(120000);

sql/09_index_bench.sql # «до» -> sql/07_indexes.sql -> «після», зведена таблиця
sql/08_trigger.sql     # тригер BEFORE UPDATE, DELETE
sql/10_trigger_demo.sql# п'ять сценаріїв перевірки
```

`09_index_bench.sql` містить `\ir`, тому повністю виконується в `psql`;
у pgAdmin виконуйте його блоки «КРОК 1 … КРОК 6» по черзі.

---

## 6. Зміни в шарах MVC

| Шар | Стан | Пояснення |
|---|---|---|
| View (`app/views/*`) | **без змін** | отримує ті самі словники з тими самими ключами |
| Controller (`app/controllers/*`) | 5 рядків у `crud_controller.py` | замість `db.query(model.list_sql)` / `db.one(sql)` / `db.execute(sql)` — виклики `model.list_rows()`, `model.create()`, `model.update()`, `model.delete()`, `model.find()`, `model.related_count()` |
| Model (`app/models/*`, `app/db.py`, `app/orm/*`) | нова реалізація | метадані, валідація й тексти помилок збережені; доступ до даних — через ORM |

Причина зміни п'яти рядків: у версії РГР SQL будував сам Controller, тому
замінити доступ до даних на ORM, не змінивши Controller, неможливо.
Після зміни Controller не містить SQL узагалі, а назви методів Model,
їхні параметри та структура повернених значень збережені.

---

## 7. Де що лежить за вимогами методички

| Вимога | Файл / артефакт |
|---|---|
| ORM-класи, PK/FK, типи, обмеження | `app/orm/entities.py` |
| зв'язки 1:M і M:N | `app/orm/entities.py`, рисунок `docs/img/orm_relations.png` |
| CRUD через `Session`, `select()`, `add()`, `delete()` | `app/orm/repositories.py`, `app/orm/store.py` |
| збереження інтерфейсу Model | `app/models/base.py`, таблиця 4 звіту |
| обробка помилок цілісності | `app/orm/store.py` (`_db_error`), `app/models/errors.py` |
| DDL індексів B-tree + GIN | `sql/07_indexes.sql` |
| запити, плани, вимірювання | `sql/09_index_bench.sql`, розділ 3 звіту |
| функція PL/pgSQL і тригер | `sql/08_trigger.sql` |
| сценарії перевірки тригера | `sql/10_trigger_demo.sql`, розділ 4 звіту |
| звіт | `docs/zvit_LR2.docx` → PDF |

---

## 8. Примітки

* **PDF звіту.** PDF отримується експортом `docs/zvit_LR2.docx`
  («Файл → Зберегти як → PDF»). Перед експортом вставте скріншоти у місця,
  позначені `[ місце для скріншота ]`; перелік — `docs/scenarios_lr2.md`.
* **Секрети.** Пароль до БД зберігається лише у `.env`; у репозиторії є
  `.env.example` без пароля.
* **Розширення pg_trgm.** Для GIN-індексу за триграмами потрібне
  `CREATE EXTENSION pg_trgm` (входить у стандартну поставку PostgreSQL,
  у Windows-інсталяторі — компонент `contrib`). Скрипт `07_indexes.sql`
  створює розширення автоматично.
