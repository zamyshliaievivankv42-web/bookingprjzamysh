BEGIN;

-- Порядок видалення: спочатку таблиці, що містять зовнішні ключі.
DROP TABLE IF EXISTS public.service   CASCADE;
DROP TABLE IF EXISTS public.booking   CASCADE;
DROP TABLE IF EXISTS public.flight    CASCADE;
DROP TABLE IF EXISTS public.transport CASCADE;
DROP TABLE IF EXISTS public.users     CASCADE;


-- ---------------------------------------------------------------------
-- 1. Сутність «Користувач» -> таблиця users
-- ---------------------------------------------------------------------
CREATE TABLE public.users (
    user_id           integer      GENERATED ALWAYS AS IDENTITY,  -- сурогатний PK
    first_name        varchar(50)  NOT NULL,
    last_name         varchar(50)  NOT NULL,
    email             varchar(100) NOT NULL,
    date_registration timestamptz  NOT NULL DEFAULT now(),

    CONSTRAINT pk_users        PRIMARY KEY (user_id),
    -- email — природний ключ-кандидат: двічі однакова пошта неможлива
    CONSTRAINT uq_users_email  UNIQUE (email),
    CONSTRAINT chk_users_email CHECK (email LIKE '_%@_%._%')
);


-- ---------------------------------------------------------------------
-- 2. Сутність «Транспортний засіб» -> таблиця transport
-- ---------------------------------------------------------------------
CREATE TABLE public.transport (
    transport_id     integer     GENERATED ALWAYS AS IDENTITY,
    type_transport   varchar(20) NOT NULL,
    number_transport varchar(20) NOT NULL,
    capacity         smallint    NOT NULL,
    carrier          varchar(50) NOT NULL,

    CONSTRAINT pk_transport           PRIMARY KEY (transport_id),
    -- державний номер однозначно ідентифікує транспортний засіб
    CONSTRAINT uq_transport_number    UNIQUE (number_transport),
    CONSTRAINT chk_transport_type     CHECK (type_transport IN ('Bus','Minibus','Train','Plane')),
    CONSTRAINT chk_transport_capacity CHECK (capacity > 0)
);


-- ---------------------------------------------------------------------
-- 3. Сутність «Рейс» -> таблиця flight
--    Складений атрибут «маршрут» розбито на departure_city та
--    arrival_city: атомарність (вимога 1НФ).
--    Рядок flight — це конкретний рейс із конкретною датою відправлення.
-- ---------------------------------------------------------------------
CREATE TABLE public.flight (
    flight_id      integer       GENERATED ALWAYS AS IDENTITY,
    departure_city varchar(50)   NOT NULL,
    arrival_city   varchar(50)   NOT NULL,
    departure      timestamptz   NOT NULL,
    ticket_price   numeric(10,2) NOT NULL,

    CONSTRAINT pk_flight         PRIMARY KEY (flight_id),
    CONSTRAINT chk_flight_price  CHECK (ticket_price >= 0),
    CONSTRAINT chk_flight_cities CHECK (departure_city <> arrival_city)
);


-- ---------------------------------------------------------------------
-- 4. Сутність «Бронювання» -> таблиця booking
--    Реалізує два зв'язки 1:N: «Користувач–Бронювання» та
--    «Рейс–Бронювання» через зовнішні ключі.
-- ---------------------------------------------------------------------
CREATE TABLE public.booking (
    booking_id   integer     GENERATED ALWAYS AS IDENTITY,
    user_id      integer     NOT NULL,
    flight_id    integer     NOT NULL,
    date_booking timestamptz NOT NULL DEFAULT now(),
    seat         integer     NOT NULL,

    CONSTRAINT pk_booking PRIMARY KEY (booking_id),

    -- одне й те саме місце на одному рейсі не можна забронювати двічі;
    -- ця пара є ключем-кандидатом таблиці
    CONSTRAINT uq_booking_seat UNIQUE (flight_id, seat),
    CONSTRAINT chk_booking_seat CHECK (seat > 0),

    -- RESTRICT: не можна видалити користувача або рейс, на які є бронювання
    CONSTRAINT fk_booking_user FOREIGN KEY (user_id)
        REFERENCES public.users (user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_booking_flight FOREIGN KEY (flight_id)
        REFERENCES public.flight (flight_id) ON UPDATE CASCADE ON DELETE RESTRICT
);
-- Примітка: перевірку seat <= transport.capacity реалізують тригером,
-- бо CHECK не може звертатися до іншої таблиці.


-- ---------------------------------------------------------------------
-- 5. Зв'язок N:M «Обслуговування» (Транспортний засіб – Рейс)
--    з атрибутом service_date -> таблиця service
--    Складений первинний ключ (transport_id, flight_id).
-- ---------------------------------------------------------------------
CREATE TABLE public.service (
    transport_id integer     NOT NULL,
    flight_id    integer     NOT NULL,
    service_date timestamptz NOT NULL,   -- атрибут зв'язку

    CONSTRAINT pk_service PRIMARY KEY (transport_id, flight_id),

    CONSTRAINT fk_service_transport FOREIGN KEY (transport_id)
        REFERENCES public.transport (transport_id) ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_service_flight FOREIGN KEY (flight_id)
        REFERENCES public.flight (flight_id) ON UPDATE CASCADE ON DELETE CASCADE
);


-- =====================================================================
--  Тестові дані.
--  Ідентифікатори НЕ вказуються: GENERATED ALWAYS AS IDENTITY
--  генерує їх сам, тому setval(...) наприкінці не потрібен.
-- =====================================================================

INSERT INTO public.users (first_name, last_name, email, date_registration) VALUES
    ('Danylo', 'Bondarenko', 'd.bondarenko@example.com', '2026-02-14 11:20:00+02'),
    ('Sofiia', 'Melnyk',    's.melnyk@example.com',     '2026-04-19 16:45:00+03'),
    ('Taras',  'Tkachenko', 't.tkachenko@example.com',  '2026-07-03 08:50:00+03');

INSERT INTO public.transport (type_transport, number_transport, capacity, carrier) VALUES
    ('Bus',     'KA 7845 EP', 55, 'Ecolines'),
    ('Bus',     'BC 3412 KM', 48, 'FlixBus'),
    ('Minibus', 'BH 9021 XT', 22, 'EuroClub');

INSERT INTO public.flight (departure_city, arrival_city, departure, ticket_price) VALUES
    ('Lviv', 'Warsaw',  '2026-09-12 06:30:00+03', 1850.00),
    ('Kyiv', 'Kharkiv', '2026-10-18 21:00:00+03',  620.00),
    ('Kyiv', 'Prague',  '2026-11-25 09:10:00+02', 4200.00);

INSERT INTO public.booking (user_id, flight_id, date_booking, seat) VALUES
    (1, 1, '2026-09-01 14:15:00+03', 11),
    (2, 2, '2026-10-10 19:30:00+03', 24),
    (3, 3, '2026-11-15 10:05:00+02',  5);

INSERT INTO public.service (transport_id, flight_id, service_date) VALUES
    (1, 1, '2026-09-12 05:30:00+03'),
    (2, 2, '2026-10-18 20:00:00+03'),
    (3, 3, '2026-11-25 08:15:00+02');

COMMIT;


-- =====================================================================
--  Перевірочні запити
-- =====================================================================

-- 1) Вміст усіх таблиць
-- SELECT * FROM public.users;
-- SELECT * FROM public.transport;
-- SELECT * FROM public.flight;
-- SELECT * FROM public.booking;
-- SELECT * FROM public.service;

-- 2) Хто, куди і яким транспортом їде (з'єднання 5 таблиць)
-- SELECT b.booking_id,
--        u.first_name || ' ' || u.last_name AS passenger,
--        f.departure_city || ' -> ' || f.arrival_city AS route,
--        f.departure, b.seat, f.ticket_price,
--        t.type_transport, t.number_transport, s.service_date
--   FROM public.booking b
--   JOIN public.users     u ON u.user_id      = b.user_id
--   JOIN public.flight    f ON f.flight_id    = b.flight_id
--   JOIN public.service   s ON s.flight_id    = f.flight_id
--   JOIN public.transport t ON t.transport_id = s.transport_id
--   ORDER BY b.booking_id;

-- 3) Перевірка обмежень (має завершитися помилкою)
-- INSERT INTO public.booking (user_id, flight_id, seat) VALUES (1, 1, 11);  -- дубль місця
-- INSERT INTO public.users (first_name, last_name, email) VALUES ('A','B','d.bondarenko@example.com'); -- дубль email
-- INSERT INTO public.transport (type_transport, number_transport, capacity, carrier)
--        VALUES ('Bus','KA 7845 EP', 50, 'X');  -- дубль держномера
