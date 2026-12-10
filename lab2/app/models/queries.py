"""SQL параметризованих пошукових запитів (пункт 3).

Усі запити використовують іменовані параметри %(name)s — значення
передаються окремо від тексту SQL, тому конкатенації немає.
Ті самі запити продубльовано в sql/04_queries.sql для перевірки в pgAdmin.
"""
from __future__ import annotations

QUERY_ROUTES = """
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
LIMIT %(limit)s
"""

QUERY_BOOKINGS = """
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
LIMIT %(limit)s
"""

QUERY_CARRIER_REVENUE = """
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
       count(*)                                           AS flights,
       sum(pf.paid_bookings)                              AS paid_bookings,
       round(sum(pf.ticket_price * pf.paid_bookings), 2)  AS revenue
FROM per_flight pf
JOIN transport t ON t.transport_id = pf.transport_id
GROUP BY t.carrier
HAVING sum(pf.paid_bookings) >= %(min_bookings)s::integer
ORDER BY revenue DESC
LIMIT %(limit)s
"""

QUERY_ROUTE_LOAD = """
SELECT f.departure_city || ' -> ' || f.arrival_city AS route,
       count(*)                                      AS flights,
       count(b.booking_id)                           AS bookings,
       count(*) FILTER (WHERE b.is_paid)             AS paid_bookings,
       round(avg(b.seat), 1)                         AS avg_seat,
       max(f.ticket_price)                           AS max_price
FROM flight f
LEFT JOIN booking b ON b.flight_id = f.flight_id
WHERE f.departure BETWEEN %(date_from)s::timestamptz AND %(date_to)s::timestamptz
GROUP BY f.departure_city, f.arrival_city
HAVING count(*) >= %(min_flights)s::integer
ORDER BY bookings DESC, route
LIMIT %(limit)s
"""

# Колонки для виводу результатів: (ключ, заголовок, ширина)
RESULT_COLUMNS = {
    "routes": (
        ("flight_id", "ID", 8),
        ("route", "Напрямок", 20),
        ("departure", "Відправлення", 20),
        ("ticket_price", "Ціна, грн", 10),
        ("transport_types", "Транспорт", 22),
    ),
    "bookings": (
        ("booking_id", "ID", 8),
        ("client", "Клієнт", 22),
        ("route", "Рейс", 18),
        ("departure", "Відправлення", 20),
        ("seat", "Місце", 6),
        ("is_paid", "Оплачено", 9),
        ("date_booking", "Заброньовано", 20),
    ),
    "carriers": (
        ("carrier", "Перевізник", 20),
        ("flights", "Рейсів", 9),
        ("paid_bookings", "Оплат", 8),
        ("revenue", "Виручка, грн", 14),
    ),
    "load": (
        ("route", "Напрямок", 20),
        ("flights", "Рейсів", 8),
        ("bookings", "Бронювань", 10),
        ("paid_bookings", "Оплачених", 10),
        ("avg_seat", "Сер. місце", 10),
        ("max_price", "Макс. ціна", 11),
    ),
}
