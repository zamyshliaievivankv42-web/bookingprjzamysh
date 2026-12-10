-- =====================================================================
--  Скрипт 03. Пакетна генерація тестових даних засобами SQL (пункт 2).
--  Усі операції виконуються на сервері (PL/pgSQL + generate_series),
--  кількість рядків передається параметром, назовні повертається
--  фактична кількість вставлених рядків.
--
--  Використання:
--      SELECT public.gen_users(20000);
--      SELECT public.gen_transport(2000);
--      SELECT public.gen_flight(30000);
--      SELECT public.gen_service(40000);
--      SELECT public.gen_booking(120000);
-- =====================================================================

-- ---------------------------------------------------------------------
-- 0. Перевірка параметра
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.assert_positive_count(p_count integer)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_count IS NULL OR p_count <= 0 THEN
        RAISE EXCEPTION 'count must be a positive integer, got %', p_count
            USING ERRCODE = '22023';
    END IF;
    IF p_count > 500000 THEN
        RAISE EXCEPTION 'count % is too large for a single call (max 500000)', p_count
            USING ERRCODE = '22023';
    END IF;
END;
$$;

-- ---------------------------------------------------------------------
-- 1. Клієнти
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.gen_users(p_count integer)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_first text[] := ARRAY['Ivan','Petro','Olena','Maria','Andrii','Sofiia',
                            'Dmytro','Kateryna','Oleh','Natalia','Yurii','Iryna',
                            'Bohdan','Tetiana','Maksym','Anna','Serhii','Viktoria'];
    v_last  text[] := ARRAY['Shevchenko','Koval','Bondar','Melnyk','Tkachenko',
                            'Kravchenko','Boyko','Polishchuk','Lysenko','Marchenko',
                            'Savchenko','Rudenko','Moroz','Levchenko','Klymenko'];
    v_inserted integer := 0;
BEGIN
    PERFORM public.assert_positive_count(p_count);

    WITH src AS (
        SELECT gs AS n,
               v_first[1 + (random() * (array_length(v_first, 1) - 1))::int] AS f,
               v_last [1 + (random() * (array_length(v_last,  1) - 1))::int] AS l
        FROM generate_series(1, p_count) AS gs
    )
    INSERT INTO public.users (first_name, last_name, email, date_registration)
    SELECT s.f,
           s.l,
           lower(s.f) || '.' || lower(s.l) || '.' || s.n || '.' ||
                substr(md5(random()::text), 1, 6) || '@mail.test',
           timestamptz '2026-01-01 00:00+02'
               + (random() * 330) * interval '1 day'
    FROM src s
    ON CONFLICT ON CONSTRAINT uq_users_email DO NOTHING;

    GET DIAGNOSTICS v_inserted = ROW_COUNT;
    RETURN v_inserted;
END;
$$;

-- ---------------------------------------------------------------------
-- 2. Транспортні засоби
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.gen_transport(p_count integer)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_types    text[] := ARRAY['Bus','Minibus','Train','Plane'];
    v_carriers text[] := ARRAY['KyivAvtoTrans','ExpressLine','Ukrzaliznytsia',
                               'SkyExpress','WestTrans','DniproBus','InterCity'];
    v_inserted integer := 0;
BEGIN
    PERFORM public.assert_positive_count(p_count);

    WITH src AS (
        SELECT gs AS n,
               v_types[1 + (random() * (array_length(v_types, 1) - 1))::int]       AS tp,
               v_carriers[1 + (random() * (array_length(v_carriers, 1) - 1))::int] AS cr
        FROM generate_series(1, p_count) AS gs
    )
    INSERT INTO public.transport (type_transport, number_transport, capacity, carrier)
    SELECT s.tp,
           chr(65 + (random() * 25)::int) || chr(65 + (random() * 25)::int) || ' ' ||
           lpad((random() * 9999)::int::text, 4, '0') || ' ' ||
           chr(65 + (random() * 25)::int) || chr(65 + (random() * 25)::int),
           (20 + random() * 160)::smallint,
           s.cr
    FROM src s
    ON CONFLICT ON CONSTRAINT uq_transport_number DO NOTHING;

    GET DIAGNOSTICS v_inserted = ROW_COUNT;
    RETURN v_inserted;
END;
$$;

-- ---------------------------------------------------------------------
-- 3. Рейси
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.gen_flight(p_count integer)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_cities text[] := ARRAY['Kyiv','Lviv','Odesa','Kharkiv','Dnipro',
                             'Zaporizhzhia','Vinnytsia','Poltava','Chernivtsi','Uzhhorod'];
    v_inserted integer := 0;
BEGIN
    PERFORM public.assert_positive_count(p_count);

    WITH src AS (
        SELECT gs AS n,
               v_cities[1 + (random() * (array_length(v_cities, 1) - 1))::int] AS a,
               v_cities[1 + (random() * (array_length(v_cities, 1) - 1))::int] AS b
        FROM generate_series(1, p_count) AS gs
    )
    INSERT INTO public.flight (departure_city, arrival_city, departure, ticket_price)
    SELECT s.a,
           CASE WHEN s.a = s.b
                THEN v_cities[1 + (array_position(v_cities, s.a) % array_length(v_cities, 1))]
                ELSE s.b
           END,
           timestamptz '2026-01-01 00:00+02'
               + (random() * 729) * interval '1 day 6 hour',
           round((180 + random() * 4820)::numeric, 2)
    FROM src s;

    GET DIAGNOSTICS v_inserted = ROW_COUNT;
    RETURN v_inserted;
END;
$$;

-- ---------------------------------------------------------------------
-- 4. Призначення транспорту на рейси (M:N)
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.gen_service(p_count integer)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_transports integer;
    v_flights    integer;
    v_inserted   integer := 0;
BEGIN
    PERFORM public.assert_positive_count(p_count);

    SELECT count(*) INTO v_transports FROM public.transport;
    SELECT count(*) INTO v_flights    FROM public.flight;
    IF v_transports = 0 OR v_flights = 0 THEN
        RAISE EXCEPTION 'transport and flight tables must be filled first'
            USING ERRCODE = '22023';
    END IF;

    WITH pool AS (
        SELECT (SELECT array_agg(transport_id ORDER BY transport_id)
                FROM public.transport) AS tids,
               (SELECT array_agg(flight_id ORDER BY flight_id)
                FROM public.flight) AS fids
    ), src AS (
        SELECT p.tids[1 + (random() * (array_length(p.tids, 1) - 1))::int] AS tid,
               p.fids[1 + (random() * (array_length(p.fids, 1) - 1))::int] AS fid
        FROM pool p, generate_series(1, p_count) AS gs
    )
    INSERT INTO public.service (transport_id, flight_id, service_date)
    SELECT s.tid,
           s.fid,
           (SELECT f.departure FROM public.flight f WHERE f.flight_id = s.fid)
               - make_interval(hours => 1 + (random() * 6)::int)
    FROM src s
    ON CONFLICT ON CONSTRAINT service_pkey DO NOTHING;

    GET DIAGNOSTICS v_inserted = ROW_COUNT;
    RETURN v_inserted;
END;
$$;

-- ---------------------------------------------------------------------
-- 5. Бронювання
--     Номер місця продовжує наявний максимум по рейсу, тому
--     унікальність (flight_id, seat) не порушується навіть при
--     повторних викликах функції.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.gen_booking(p_count integer)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_users    integer;
    v_flights  integer;
    v_per      integer;
    v_inserted integer := 0;
BEGIN
    PERFORM public.assert_positive_count(p_count);

    SELECT count(*) INTO v_users   FROM public.users;
    SELECT count(*) INTO v_flights FROM public.flight;
    IF v_users = 0 OR v_flights = 0 THEN
        RAISE EXCEPTION 'users and flight tables must be filled first'
            USING ERRCODE = '22023';
    END IF;

    v_per := (p_count / v_flights) + 2;

    WITH base AS (
        SELECT f.flight_id,
               COALESCE((SELECT max(b.seat)
                         FROM public.booking b
                         WHERE b.flight_id = f.flight_id), 0) AS last_seat
        FROM public.flight f
    ), cand AS (
        SELECT b.flight_id, b.last_seat + gs AS seat
        FROM base b, generate_series(1, v_per) AS gs
    ), picked AS (
        SELECT c.flight_id, c.seat
        FROM cand c
        ORDER BY random()
        LIMIT p_count
    ), pool AS (
        SELECT (SELECT array_agg(user_id ORDER BY user_id)
                FROM public.users) AS uids
    )
    INSERT INTO public.booking (user_id, flight_id, date_booking, seat, is_paid)
    SELECT p.uids[1 + (random() * (array_length(p.uids, 1) - 1))::int],
           k.flight_id,
           now() - make_interval(days => (random() * 60)::int,
                                 mins => (random() * 1440)::int),
           k.seat,
           random() < 0.45
    FROM picked k, pool p;

    GET DIAGNOSTICS v_inserted = ROW_COUNT;
    RETURN v_inserted;
END;
$$;

-- ---------------------------------------------------------------------
-- Демонстраційний запуск (можна закоментувати):
--   SELECT public.gen_users(20000);
--   SELECT public.gen_transport(2000);
--   SELECT public.gen_flight(30000);
--   SELECT public.gen_service(40000);
--   SELECT public.gen_booking(120000);
-- ---------------------------------------------------------------------
