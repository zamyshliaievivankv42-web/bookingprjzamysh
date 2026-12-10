-- =====================================================================
--  Скрипт 04. Параметризовані пошукові запити (пункт 3).
--
--  Запити виконуються застосунком через psycopg 3 з іменованими
--  параметрами %(name)s — значення ніколи не склеюються з текстом SQL.
--  Нижче в коментарі до кожного запиту наведено приклад літеральних
--  значень, щоб запит можна було перевірити в pgAdmin 4.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Q1. Рейси за напрямком (LIKE), діапазоном дат і діапазоном цін.
--     Таблиці: flight + service + transport (3 таблиці).
--     Приклад: route_from='Ky%', route_to='%%', date_from='2026-01-01',
--              date_to='2027-12-31', price_min=400, price_max=900, limit=20
-- ---------------------------------------------------------------------
SELECT f.flight_id,
       f.departure_city || ' -> ' || f.arrival_city AS route,
       f.departure,
       f.ticket_price,
       COALESCE(t.types, '-') AS transport_types
FROM flight f
LEFT JOIN LATERAL (
    SELECT string_agg(DISTINCT tr.type_transport, ', ' ORDER BY tr.type_transport) AS types
    FROM service s
    JOIN transport tr ON tr.transport_id = s.transport_id
    WHERE s.flight_id = f.flight_id
) t ON true
WHERE f.departure_city ILIKE %(route_from)s
  AND f.arrival_city   ILIKE %(route_to)s
  AND f.departure BETWEEN %(date_from)s::timestamptz AND %(date_to)s::timestamptz
  AND f.ticket_price BETWEEN %(price_min)s::numeric AND %(price_max)s::numeric
ORDER BY f.departure
LIMIT %(limit)s;

-- ---------------------------------------------------------------------
-- Q2. Бронювання за прізвищем (LIKE), діапазоном місць, діапазоном
--     дат відправлення та булевою ознакою оплати.
--     Таблиці: booking + users + flight (3 таблиці).
--     Приклад: surname='Kov%', seat_min=1, seat_max=60,
--              date_from='2026-01-01', date_to='2027-12-31',
--              is_paid=true, limit=20
-- ---------------------------------------------------------------------
SELECT b.booking_id,
       u.last_name || ' ' || u.first_name AS client,
       f.departure_city || ' -> ' || f.arrival_city AS route,
       f.departure,
       b.seat,
       b.is_paid,
       b.date_booking
FROM booking b
JOIN users  u ON u.user_id   = b.user_id
JOIN flight f ON f.flight_id = b.flight_id
WHERE u.last_name ILIKE %(surname)s
  AND b.seat BETWEEN %(seat_min)s::integer AND %(seat_max)s::integer
  AND f.departure BETWEEN %(date_from)s::timestamptz AND %(date_to)s::timestamptz
  AND b.is_paid = %(is_paid)s::boolean
ORDER BY u.last_name, f.departure, b.seat
LIMIT %(limit)s;

-- ---------------------------------------------------------------------
-- Q3. Виручка перевізників: GROUP BY + HAVING.
--     Таблиці: transport + service + flight + booking (4 таблиці).
--     Оскільки рейс може обслуговуватися кількома перевізниками (M:N),
--     рейс закріплюється за одним перевізником (DISTINCT ON за
--     найранішою датою обслуговування) — інакше виручка подвоювалася б.
--     Приклад: min_bookings=1, limit=10
-- ---------------------------------------------------------------------
WITH assigned AS (
    SELECT DISTINCT ON (s.flight_id)
           s.flight_id,
           s.transport_id
    FROM service s
    ORDER BY s.flight_id, s.service_date
), per_flight AS (
    SELECT a.transport_id,
           f.flight_id,
           f.ticket_price,
           count(b.booking_id) AS paid_bookings
    FROM assigned a
    JOIN flight f ON f.flight_id = a.flight_id
    LEFT JOIN booking b ON b.flight_id = f.flight_id AND b.is_paid
    GROUP BY a.transport_id, f.flight_id, f.ticket_price
)
SELECT t.carrier,
       count(*)                                   AS flights,
       sum(pf.paid_bookings)                      AS paid_bookings,
       round(sum(pf.ticket_price * pf.paid_bookings), 2) AS revenue
FROM per_flight pf
JOIN transport t ON t.transport_id = pf.transport_id
GROUP BY t.carrier
HAVING sum(pf.paid_bookings) >= %(min_bookings)s::integer
ORDER BY revenue DESC
LIMIT %(limit)s;

-- ---------------------------------------------------------------------
-- Q4. Завантаженість напрямків: GROUP BY + HAVING + FILTER.
--     Таблиці: flight + booking (2 таблиці).
--     Приклад: date_from='2026-01-01', date_to='2027-12-31',
--              min_flights=1, limit=10
-- ---------------------------------------------------------------------
SELECT f.departure_city || ' -> ' || f.arrival_city AS route,
       count(*)                                     AS flights,
       count(b.booking_id)                          AS bookings,
       count(*) FILTER (WHERE b.is_paid)            AS paid_bookings,
       round(avg(b.seat), 1)                        AS avg_seat,
       max(f.ticket_price)                          AS max_price
FROM flight f
LEFT JOIN booking b ON b.flight_id = f.flight_id
WHERE f.departure BETWEEN %(date_from)s::timestamptz AND %(date_to)s::timestamptz
GROUP BY f.departure_city, f.arrival_city
HAVING count(*) >= %(min_flights)s::integer
ORDER BY bookings DESC, route
LIMIT %(limit)s;
