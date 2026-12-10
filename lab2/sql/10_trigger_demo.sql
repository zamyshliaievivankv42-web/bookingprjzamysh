-- =====================================================================
--  ЛР2. Варіант 5. Перевірка тригера trg_flight_before_change.
--  Скрипт 10. П'ять сценаріїв: UPDATE (нормалізація, протоколювання,
--  заборона зміни напрямку) і DELETE (архівне вилучення, відмова).
--
--  Виконувати ПІСЛЯ sql/08_trigger.sql. Скрипт створює власні тестові
--  рейси з напрямками «Тестград — Тестопіль», тому не залежить від
--  згенерованих даних і не змінює їх.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 0. Початкові дані
-- ---------------------------------------------------------------------
-- прибирання попередніх запусків демонстрації: рейси впізнаємо
-- за напрямками, які збережені в журналі навіть після видалення рейсу
DELETE FROM booking_archive
 WHERE flight_id IN (SELECT flight_id FROM flight_audit
                      WHERE old_route LIKE '%Тест%' OR new_route LIKE '%Тест%');
DELETE FROM booking_price_log
 WHERE flight_id IN (SELECT flight_id FROM flight_audit
                      WHERE old_route LIKE '%Тест%' OR new_route LIKE '%Тест%');
DELETE FROM booking
 WHERE flight_id IN (SELECT flight_id FROM flight
                      WHERE departure_city LIKE '%Тест%'
                         OR arrival_city   LIKE '%Тест%');
DELETE FROM service
 WHERE flight_id IN (SELECT flight_id FROM flight
                      WHERE departure_city LIKE '%Тест%'
                         OR arrival_city   LIKE '%Тест%');
DELETE FROM flight
 WHERE departure_city LIKE '%Тест%' OR arrival_city LIKE '%Тест%';
DELETE FROM flight_audit
 WHERE old_route LIKE '%Тест%' OR new_route LIKE '%Тест%';

-- два клієнти для демонстрації
INSERT INTO users (first_name, last_name, email)
VALUES ('Ivan', 'Demo', 'trigger.demo.1@mail.test')
ON CONFLICT ON CONSTRAINT uq_users_email DO NOTHING;

INSERT INTO users (first_name, last_name, email)
VALUES ('Olena', 'Demo', 'trigger.demo.2@mail.test')
ON CONFLICT ON CONSTRAINT uq_users_email DO NOTHING;

-- рейс A: 3 бронювання, з них 1 оплачене
INSERT INTO flight (departure_city, arrival_city, departure, ticket_price)
VALUES ('Тестград', 'Тестопіль', now() + interval '10 days', 400.00);

-- рейс B: 2 неоплачені бронювання
INSERT INTO flight (departure_city, arrival_city, departure, ticket_price)
VALUES ('Тестопіль', 'Тестоград', now() + interval '12 days', 650.00);

INSERT INTO booking (user_id, flight_id, date_booking, seat, is_paid)
SELECT u.user_id, f.flight_id, now() - interval '2 days', s.seat, s.paid
FROM (VALUES (1, false), (2, false), (1, true)) AS s(seat, paid)
CROSS JOIN (SELECT flight_id FROM flight WHERE departure_city = 'Тестград') f
CROSS JOIN (SELECT user_id FROM users WHERE email = 'trigger.demo.1@mail.test') u;

INSERT INTO booking (user_id, flight_id, date_booking, seat, is_paid)
SELECT u.user_id, f.flight_id, now() - interval '1 day', s.seat, false
FROM (VALUES (1), (2)) AS s(seat)
CROSS JOIN (SELECT flight_id FROM flight WHERE departure_city = 'Тестопіль' LIMIT 1) f
CROSS JOIN (SELECT user_id FROM users WHERE email = 'trigger.demo.2@mail.test') u;

-- призначення транспорту на рейс B (для перевірки ON DELETE CASCADE)
INSERT INTO service (transport_id, flight_id, service_date)
SELECT (SELECT min(transport_id) FROM transport),
       f.flight_id,
       f.departure - interval '2 hours'
FROM flight f
WHERE f.departure_city = 'Тестопіль'
LIMIT 1;

SELECT f.flight_id, f.departure_city || ' -> ' || f.arrival_city AS route,
       f.ticket_price,
       count(b.booking_id) AS bookings,
       count(*) FILTER (WHERE b.is_paid) AS paid
FROM flight f
LEFT JOIN booking b ON b.flight_id = f.flight_id
WHERE f.departure_city IN ('Тестград', 'Тестопіль')
GROUP BY f.flight_id, f.departure_city, f.arrival_city, f.ticket_price
ORDER BY f.flight_id;

-- =====================================================================
--  СЦЕНАРІЙ 1. UPDATE: нормалізація NEW, перерахунок оплачених квитків
--  Рейс A має 1 оплачене бронювання, тому напрямок не змінюється
--  (лише регістр і пробіли), а ціна зростає з 400 до 700 (+75 %).
-- =====================================================================
UPDATE flight
   SET ticket_price   = 700.00,
       departure_city = '  тестград ',
       arrival_city   = 'ТЕСТОПІЛЬ'
 WHERE departure_city = 'Тестград';

-- Результат 1а: у рядку збережено нормалізовані назви, ціна 700.00
SELECT flight_id, departure_city, arrival_city, ticket_price
FROM flight
WHERE departure_city = 'Тестград';

-- Результат 1б: один запис журналу з підрахунком оплачених бронювань
SELECT audit_id, flight_id, operation, old_route, new_route,
       old_price, new_price, paid_bookings, revenue_delta, note
FROM flight_audit
WHERE flight_id = (SELECT flight_id FROM flight WHERE departure_city = 'Тестград')
ORDER BY audit_id DESC;

-- Результат 1в: перерахунок кожного оплаченого бронювання (курсорний цикл)
SELECT booking_id, flight_id, old_price, new_price, delta
FROM booking_price_log
WHERE flight_id = (SELECT flight_id FROM flight WHERE departure_city = 'Тестград')
ORDER BY log_id;

-- =====================================================================
--  СЦЕНАРІЙ 2 (помилковий). UPDATE напрямку рейсу з оплаченим квитком
--  Очікування: ERROR 23514 (check_violation), рядок не змінюється.
-- =====================================================================
UPDATE flight
   SET arrival_city = 'Одеса'
 WHERE departure_city = 'Тестград';

-- Результат 2: напрямок і ціна залишились попередніми
SELECT flight_id, departure_city, arrival_city, ticket_price
FROM flight
WHERE departure_city = 'Тестград';

-- =====================================================================
--  СЦЕНАРІЙ 3 (граничний). UPDATE напрямку рейсу БЕЗ оплачених квитків
--  Рейс B має лише неоплачені бронювання — правило не спрацьовує,
--  зміна дозволена, у журналі позначка «змінено напрямок».
-- =====================================================================
UPDATE flight
   SET arrival_city = 'Львів'
 WHERE departure_city = 'Тестопіль';

SELECT flight_id, departure_city, arrival_city, ticket_price
FROM flight
WHERE departure_city = 'Тестопіль';

SELECT audit_id, operation, old_route, new_route, paid_bookings, note
FROM flight_audit
WHERE flight_id = (SELECT flight_id FROM flight WHERE departure_city = 'Тестопіль')
ORDER BY audit_id DESC;

-- =====================================================================
--  СЦЕНАРІЙ 4. DELETE рейсу B: архівування неоплачених бронювань
--  Очікування: 2 рядки в booking_archive, рейс видалено,
--  призначення транспорту вилучено каскадно.
-- =====================================================================
DELETE FROM flight WHERE departure_city = 'Тестопіль';

-- Результат 4а: рейсів B більше немає
SELECT count(*) AS flights_left
FROM flight WHERE departure_city = 'Тестопіль';

-- Результат 4б: обидва бронювання перенесено в архів
SELECT archive_id, booking_id, flight_id, seat, is_paid, reason
FROM booking_archive
ORDER BY archive_id DESC
LIMIT 2;

-- Результат 4в: каскадне видалення призначення транспорту
SELECT count(*) AS service_rows_left
FROM service s
WHERE NOT EXISTS (SELECT 1 FROM flight f WHERE f.flight_id = s.flight_id);

-- =====================================================================
--  СЦЕНАРІЙ 5 (помилковий). DELETE рейсу A з оплаченим бронюванням
--  У циклі спрацьовує chk_booking_archive_unpaid, виняток обробляється
--  блоком EXCEPTION, лічильник v_blocked > 0 — операція відхиляється
--  з SQLSTATE 23001 (restrict_violation).
-- =====================================================================
DELETE FROM flight WHERE departure_city = 'Тестград';

-- Результат 5: рейс і всі його бронювання на місці
SELECT f.flight_id, f.departure_city || ' -> ' || f.arrival_city AS route,
       count(b.booking_id) AS bookings,
       count(*) FILTER (WHERE b.is_paid) AS paid
FROM flight f
LEFT JOIN booking b ON b.flight_id = f.flight_id
WHERE f.departure_city = 'Тестград'
GROUP BY f.flight_id, f.departure_city, f.arrival_city;

-- Підсумковий стан журналу
SELECT operation, count(*) AS rows
FROM flight_audit
GROUP BY operation
ORDER BY operation;
