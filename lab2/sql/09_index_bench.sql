-- =====================================================================
--  ЛР2. Варіант 5. Протокол вимірювань індексів (пункт 2).
--  Скрипт 09 (виправлена версія: фаза «до» більше не стирається).
--
--  Що змінено проти версії з архіву:
--    * прибрано другий TRUNCATE bench_results; у КРОК 5 — інакше фаза
--      «before» знищувалась і bench_summary показував NULL;
--    * перед фазою «after» видаляються лише рядки попередньої спроби
--      цієї ж фази (DELETE ... WHERE phase = 'after').
--
--  Порядок у pgAdmin 4 (Query Tool бази booking_db):
--    1) виділити від «-- КРОК 1» до кінця блоку before і натиснути F5;
--    2) зробити скріншоти планів «до»: SELECT * FROM bench_explain('Q1');
--       SELECT * FROM bench_explain('Q2');
--    3) відкрити sql/07_indexes.sql і виконати повністю (F5);
--    4) повернутися сюди: виділити від «TRUNCATE» у КРОК 5 (без рядка
--       \ir, його pgAdmin не розуміє) до кінця файлу і натиснути F5;
--    5) зробити скріншоти планів «після» та SELECT * FROM bench_summary;
-- =====================================================================

-- ---------------------------------------------------------------------
-- КРОК 1. Службові таблиці протоколу
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS bench_results CASCADE;
DROP TABLE IF EXISTS bench_queries CASCADE;

CREATE TABLE bench_queries (
    label    text PRIMARY KEY,
    title    text NOT NULL,
    sql_text text NOT NULL
);

CREATE TABLE bench_results (
    result_id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    label       text    NOT NULL,
    phase       text    NOT NULL CHECK (phase IN ('before', 'after')),
    run_no      integer NOT NULL,
    exec_ms     numeric(12,3) NOT NULL,
    plan_json   json    NOT NULL,
    measured_at timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- КРОК 2. П'ять запитів дослідження
-- ---------------------------------------------------------------------
INSERT INTO bench_queries (label, title, sql_text) VALUES
('Q1', 'Бронювання рейсу в діапазоні місць (B-tree flight_id, seat)', $q1$
SELECT b.booking_id,
       u.last_name || ' ' || u.first_name AS client,
       b.seat,
       b.is_paid,
       b.date_booking
FROM booking b
JOIN users u ON u.user_id = b.user_id
WHERE b.flight_id = (SELECT min(flight_id) FROM booking)
  AND b.seat BETWEEN 1 AND 60
ORDER BY b.seat
$q1$),

('Q2', 'Рейси за напрямком (повнотекстово) у діапазоні дат і цін (GIN + B-tree)', $q2$
SELECT f.flight_id,
       f.departure_city || ' -> ' || f.arrival_city AS route,
       f.departure,
       f.ticket_price
FROM flight f
WHERE to_tsvector('simple', f.departure_city || ' ' || f.arrival_city)
      @@ plainto_tsquery('simple', 'Kyiv Lviv')
  AND f.departure BETWEEN timestamptz '2026-03-01 00:00+02'
                      AND timestamptz '2026-09-30 23:59+02'
  AND f.ticket_price BETWEEN 500 AND 3000
ORDER BY f.departure
LIMIT 50
$q2$),

('Q3', 'Клієнт за фрагментом «прізвище ім''я» (GIN pg_trgm)', $q3$
SELECT u.user_id, u.last_name, u.first_name, u.email, u.date_registration
FROM users u
WHERE (u.last_name || ' ' || u.first_name) ILIKE '%kravch%dm%'
ORDER BY u.date_registration DESC
LIMIT 20
$q3$),

('Q4', 'Виручка перевізників: JOIN + GROUP BY + HAVING (індекс не дає виграшу)', $q4$
WITH assigned AS (
    SELECT DISTINCT ON (s.flight_id) s.flight_id, s.transport_id
    FROM service s
    ORDER BY s.flight_id, s.service_date
), per_flight AS (
    SELECT a.transport_id, f.flight_id, f.ticket_price,
           count(b.booking_id) AS paid_bookings
    FROM assigned a
    JOIN flight f ON f.flight_id = a.flight_id
    LEFT JOIN booking b ON b.flight_id = f.flight_id AND b.is_paid
    GROUP BY a.transport_id, f.flight_id, f.ticket_price
)
SELECT t.carrier,
       count(*) AS flights,
       sum(pf.paid_bookings) AS paid_bookings,
       round(sum(pf.ticket_price * pf.paid_bookings), 2) AS revenue
FROM per_flight pf
JOIN transport t ON t.transport_id = pf.transport_id
GROUP BY t.carrier
HAVING sum(pf.paid_bookings) >= 1
ORDER BY revenue DESC
LIMIT 10
$q4$),

('Q5', 'Низькоселективний фільтр за місцем: послідовне сканування (індекс не потрібен)', $q5$
SELECT count(*) AS bookings,
       count(*) FILTER (WHERE is_paid) AS paid
FROM booking
WHERE seat BETWEEN 1 AND 40
$q5$);

-- ---------------------------------------------------------------------
-- КРОК 3. Функції вимірювання і перегляду планів
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION bench_run(p_label text,
                                     p_phase text,
                                     p_repeat integer DEFAULT 3)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_sql  text;
    v_plan json;
    i      integer;
BEGIN
    SELECT sql_text INTO v_sql FROM bench_queries WHERE label = p_label;
    IF v_sql IS NULL THEN
        RAISE EXCEPTION 'Невідомий запит %', p_label;
    END IF;

    FOR i IN 1..p_repeat LOOP
        EXECUTE 'EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' || v_sql
           INTO v_plan;
        INSERT INTO bench_results (label, phase, run_no, exec_ms, plan_json)
        VALUES (p_label, p_phase, i,
                (v_plan -> 0 ->> 'Execution Time')::numeric, v_plan);
    END LOOP;
    RETURN p_repeat;
END;
$$;

-- Текстовий план для скріншота: SELECT * FROM bench_explain('Q1');
CREATE OR REPLACE FUNCTION bench_explain(p_label text)
RETURNS SETOF text
LANGUAGE plpgsql
AS $$
DECLARE
    v_sql text;
BEGIN
    SELECT sql_text INTO v_sql FROM bench_queries WHERE label = p_label;
    RETURN QUERY EXECUTE 'EXPLAIN (ANALYZE, BUFFERS) ' || v_sql;
END;
$$;

-- ---------------------------------------------------------------------
-- КРОК 4. Фаза «до»: статистика свіжа, індексів варіанта ще немає
-- ---------------------------------------------------------------------
ANALYZE users;
ANALYZE transport;
ANALYZE flight;
ANALYZE booking;
ANALYZE service;

TRUNCATE bench_results;

SELECT bench_run(q.label, 'before') AS runs
FROM bench_queries q
ORDER BY q.label;

-- ---------------------------------------------------------------------
-- КРОК 5. Фаза «після». СПОЧАТКУ окремо виконайте sql/07_indexes.sql!
-- (рядок \ir тут закоментований: pgAdmin не підтримує метакоманди psql)
-- ---------------------------------------------------------------------
-- \ir 07_indexes.sql

DELETE FROM bench_results WHERE phase = 'after';

SELECT bench_run(q.label, 'after') AS runs
FROM bench_queries q
ORDER BY q.label;

-- ---------------------------------------------------------------------
-- КРОК 6. Зведена таблиця для звіту (медіана трьох прогонів)
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS bench_summary;

CREATE VIEW bench_summary AS
WITH agg AS (
    SELECT label,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY exec_ms)
               FILTER (WHERE phase = 'before') AS before_ms,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY exec_ms)
               FILTER (WHERE phase = 'after')  AS after_ms
    FROM bench_results
    GROUP BY label
)
SELECT q.label,
       q.title,
       round(a.before_ms::numeric, 2) AS before_ms,
       round(a.after_ms::numeric, 2)  AS after_ms,
       round((a.before_ms / nullif(a.after_ms, 0))::numeric, 1) AS speedup
FROM bench_queries q
JOIN agg a USING (label)
ORDER BY q.label;

SELECT * FROM bench_summary;
