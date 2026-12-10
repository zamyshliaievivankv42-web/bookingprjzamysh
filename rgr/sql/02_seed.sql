-- =====================================================================
--  Скрипт 02. Мінімальний набір демонстраційних даних
--  (щоб застосунок було з чим запускати одразу після 01_schema.sql).
--  Великі обсяги для пункту 2 генеруються скриптом 03_generate.sql.
-- =====================================================================

INSERT INTO users (first_name, last_name, email, date_registration) VALUES
    ('Ivan',   'Zamysh',    'ivan.zamysh@mail.test',    '2026-02-11 10:15+02'),
    ('Olena',  'Koval',     'olena.koval@mail.test',    '2026-03-02 12:40+02'),
    ('Petro',  'Shevchenko','petro.shevchenko@mail.test','2026-03-18 09:05+02'),
    ('Maria',  'Bondar',    'maria.bondar@mail.test',   '2026-04-01 18:30+03'),
    ('Andrii', 'Melnyk',    'andrii.melnyk@mail.test',  '2026-04-22 08:00+03');

INSERT INTO transport (type_transport, number_transport, capacity, carrier) VALUES
    ('Bus',     'AI 4471 KA', 48, 'KyivAvtoTrans'),
    ('Minibus', 'AA 9032 IO', 19, 'ExpressLine'),
    ('Train',   'D-741',      96, 'Ukrzaliznytsia'),
    ('Plane',   'PS-204',    180, 'SkyExpress');

INSERT INTO flight (departure_city, arrival_city, departure, ticket_price) VALUES
    ('Kyiv',    'Lviv',    '2026-01-14 07:30+02',  550.00),
    ('Kyiv',    'Odesa',   '2026-01-14 12:00+02',  480.00),
    ('Lviv',    'Kyiv',    '2026-01-15 06:45+02',  560.00),
    ('Odesa',   'Kharkiv', '2026-01-16 22:10+02',  720.00),
    ('Kyiv',    'Dnipro',  '2026-01-17 15:20+02',  640.00),
    ('Kharkiv', 'Kyiv',    '2026-01-18 09:00+02',  690.00);

INSERT INTO service (transport_id, flight_id, service_date) VALUES
    (1, 1, '2026-01-14 06:50+02'),
    (2, 2, '2026-01-14 11:20+02'),
    (3, 3, '2026-01-15 06:10+02'),
    (4, 4, '2026-01-16 21:25+02'),
    (1, 5, '2026-01-17 14:35+02'),
    (3, 6, '2026-01-18 08:15+02');

INSERT INTO booking (user_id, flight_id, date_booking, seat, is_paid) VALUES
    (1, 1, '2026-01-05 11:00+02',  5, true),
    (2, 1, '2026-01-05 11:12+02', 12, false),
    (3, 2, '2026-01-06 09:30+02',  3, true),
    (4, 3, '2026-01-07 20:05+02', 21, false),
    (5, 4, '2026-01-08 14:45+02', 44, true),
    (1, 5, '2026-01-09 08:20+02',  7, false);

-- Аналітичний запит-перевірка: скільки рядків у кожній таблиці
SELECT 'users' AS table_name, count(*) FROM users
UNION ALL SELECT 'transport', count(*) FROM transport
UNION ALL SELECT 'flight',    count(*) FROM flight
UNION ALL SELECT 'booking',   count(*) FROM booking
UNION ALL SELECT 'service',   count(*) FROM service
ORDER BY 1;
