-- =====================================================================
--  Скрипт 05. Перевірки стану бази (використовується в розділі 2 і 3).
-- =====================================================================

-- 1. Кількість рядків у таблицях
SELECT 'users'     AS table_name, count(*) FROM users
UNION ALL SELECT 'transport', count(*) FROM transport
UNION ALL SELECT 'flight',    count(*) FROM flight
UNION ALL SELECT 'booking',   count(*) FROM booking
UNION ALL SELECT 'service',   count(*) FROM service
ORDER BY 1;

-- 2. Розмір таблиць (дані + індекси)
SELECT c.relname AS table_name,
       pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size,
       pg_total_relation_size(c.oid) AS bytes
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public'
  AND c.relkind = 'r'
  AND c.relname IN ('users','transport','flight','booking','service')
ORDER BY bytes DESC;

-- 3. Цілісність: бронювання без клієнта або рейсу (мусить бути 0)
SELECT count(*) AS orphan_bookings
FROM booking b
LEFT JOIN users  u ON u.user_id   = b.user_id
LEFT JOIN flight f ON f.flight_id = b.flight_id
WHERE u.user_id IS NULL OR f.flight_id IS NULL;

-- 4. Унікальність місць у межах рейсу (мусить бути 0 рядків)
SELECT flight_id, seat, count(*)
FROM booking
GROUP BY flight_id, seat
HAVING count(*) > 1;

-- 5. Розподіл оплат
SELECT is_paid, count(*) AS bookings,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS percent
FROM booking
GROUP BY is_paid
ORDER BY is_paid;

-- 6. Перевірка плану запиту Q1 (використання індексів)
EXPLAIN (ANALYZE, BUFFERS)
SELECT f.flight_id
FROM flight f
WHERE f.departure_city ILIKE 'Ky%'
  AND f.departure BETWEEN '2026-01-01' AND '2027-12-31'
  AND f.ticket_price BETWEEN 400 AND 900;
