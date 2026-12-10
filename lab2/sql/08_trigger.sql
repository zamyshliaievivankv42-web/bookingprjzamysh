-- =====================================================================
--  ЛР2. Варіант 5. Тригер BEFORE UPDATE, DELETE на таблиці flight.
--  Скрипт 08. Таблиці журналу, тригерна функція, тригер.
--
--  Правило предметної області:
--    * рейс, на який є оплачені бронювання, не можна переносити на інший
--      напрямок (оплачений квиток — зобов'язання перед клієнтом);
--    * назви міст нормалізуються (пробіли, регістр), ціна округлюється
--      до копійок, а кожна зміна ціни протоколюється окремо для кожного
--      оплаченого бронювання (перерахунок вартості);
--    * рейс можна видалити лише тоді, коли в нього немає оплачених
--      бронювань; неоплачені бронювання перед видаленням архівуються.
--
--  Обидві події (UPDATE і DELETE) обслуговує одна функція: гілки
--  розділяються за TG_OP.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Таблиці, які заповнює тригер
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS flight_audit (
    audit_id      bigint      GENERATED ALWAYS AS IDENTITY,
    flight_id     integer     NOT NULL,
    operation     text        NOT NULL,
    old_route     text,
    new_route     text,
    old_price     numeric(10,2),
    new_price     numeric(10,2),
    old_departure timestamptz,
    new_departure timestamptz,
    paid_bookings integer     NOT NULL DEFAULT 0,
    revenue_delta numeric(12,2) NOT NULL DEFAULT 0,
    note          text,
    changed_at    timestamptz NOT NULL DEFAULT now(),
    changed_by    text        NOT NULL DEFAULT current_user,
    CONSTRAINT flight_audit_pkey PRIMARY KEY (audit_id),
    CONSTRAINT chk_flight_audit_op CHECK (operation IN ('UPDATE', 'DELETE'))
);

COMMENT ON TABLE flight_audit IS
    'Журнал змін і видалень рейсів, який веде тригер trg_flight_before_change';

CREATE TABLE IF NOT EXISTS booking_price_log (
    log_id     bigint      GENERATED ALWAYS AS IDENTITY,
    booking_id integer     NOT NULL,
    flight_id  integer     NOT NULL,
    old_price  numeric(10,2) NOT NULL,
    new_price  numeric(10,2) NOT NULL,
    delta      numeric(10,2) NOT NULL,
    changed_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT booking_price_log_pkey PRIMARY KEY (log_id)
);

COMMENT ON TABLE booking_price_log IS
    'Перерахунок вартості кожного оплаченого бронювання при зміні ціни рейсу';

CREATE TABLE IF NOT EXISTS booking_archive (
    archive_id   bigint      GENERATED ALWAYS AS IDENTITY,
    booking_id   integer     NOT NULL,
    user_id      integer     NOT NULL,
    flight_id    integer     NOT NULL,
    date_booking timestamptz NOT NULL,
    seat         integer     NOT NULL,
    is_paid      boolean     NOT NULL,
    archived_at  timestamptz NOT NULL DEFAULT now(),
    reason       text        NOT NULL,
    CONSTRAINT booking_archive_pkey PRIMARY KEY (archive_id),
    CONSTRAINT uq_booking_archive_booking UNIQUE (booking_id),
    -- оплачені бронювання в архів не потрапляють: саме це обмеження
    -- спрацьовує в тригері й обробляється блоком EXCEPTION
    CONSTRAINT chk_booking_archive_unpaid CHECK (is_paid = false)
);

COMMENT ON TABLE booking_archive IS
    'Архів бронювань, вилучених разом із рейсом (лише неоплачені)';

-- ---------------------------------------------------------------------
-- 2. Тригерна функція
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_flight_before_change()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_flight_id integer;
    v_paid      integer := 0;      -- кількість оплачених бронювань
    v_archived  integer := 0;      -- скільки бронювань заархівовано
    v_blocked   integer := 0;      -- скільки оплачених не вдалося заархівувати
    v_delta     numeric(12,2) := 0;-- сумарний перерахунок оплачених квитків
    v_note      text := '';
    v_seats     text := '';
    rec         record;
    cur_bookings CURSOR (p_flight_id integer) FOR
        SELECT booking_id, user_id, date_booking, seat, is_paid
          FROM booking
         WHERE flight_id = p_flight_id
         ORDER BY seat;
BEGIN
    v_flight_id := CASE TG_OP WHEN 'DELETE' THEN OLD.flight_id
                                           ELSE NEW.flight_id END;

    -- =================================================================
    -- Гілка UPDATE: нормалізація NEW і протоколювання змін
    -- =================================================================
    IF TG_OP = 'UPDATE' THEN
        NEW.departure_city := initcap(btrim(NEW.departure_city));
        NEW.arrival_city   := initcap(btrim(NEW.arrival_city));
        NEW.ticket_price   := round(NEW.ticket_price, 2);

        SELECT count(*) FILTER (WHERE is_paid)
          INTO v_paid
          FROM booking
         WHERE flight_id = OLD.flight_id;

        IF (NEW.departure_city, NEW.arrival_city)
           IS DISTINCT FROM (OLD.departure_city, OLD.arrival_city) THEN
            IF v_paid > 0 THEN
                RAISE EXCEPTION
                    'Рейс %: напрямок змінити неможливо, оплачених бронювань — %',
                    OLD.flight_id, v_paid
                    USING ERRCODE = 'check_violation',
                          HINT = 'Скасуйте оплачені бронювання або створіть новий рейс.';
            END IF;
            v_note := 'змінено напрямок';
        END IF;

        IF NEW.ticket_price <> OLD.ticket_price THEN
            OPEN cur_bookings(OLD.flight_id);
            LOOP
                FETCH cur_bookings INTO rec;
                EXIT WHEN NOT FOUND;
                IF rec.is_paid THEN
                    v_delta := v_delta + (NEW.ticket_price - OLD.ticket_price);
                    INSERT INTO booking_price_log
                           (booking_id, flight_id, old_price, new_price, delta)
                    VALUES (rec.booking_id, OLD.flight_id, OLD.ticket_price,
                            NEW.ticket_price, NEW.ticket_price - OLD.ticket_price);
                END IF;
            END LOOP;
            CLOSE cur_bookings;

            CASE
                WHEN NEW.ticket_price > OLD.ticket_price * 1.5 THEN
                    v_note := concat_ws('; ', nullif(v_note, ''),
                                        'ціна зросла більш ніж на 50 %');
                WHEN NEW.ticket_price < OLD.ticket_price * 0.5 THEN
                    v_note := concat_ws('; ', nullif(v_note, ''),
                                        'ціна зменшена більш ніж на 50 %');
                ELSE
                    v_note := concat_ws('; ', nullif(v_note, ''), 'змінено ціну');
            END CASE;
        ELSIF v_note = '' THEN
            v_note := 'змінено реквізити без зміни ціни й напрямку';
        END IF;

        INSERT INTO flight_audit (flight_id, operation, old_route, new_route,
                                  old_price, new_price, old_departure,
                                  new_departure, paid_bookings, revenue_delta, note)
        VALUES (OLD.flight_id, 'UPDATE',
                OLD.departure_city || ' -> ' || OLD.arrival_city,
                NEW.departure_city || ' -> ' || NEW.arrival_city,
                OLD.ticket_price, NEW.ticket_price,
                OLD.departure, NEW.departure,
                v_paid, v_delta, v_note);

        RETURN NEW;
    END IF;

    -- =================================================================
    -- Гілка DELETE: архівування неоплачених бронювань
    -- =================================================================
    OPEN cur_bookings(OLD.flight_id);
    LOOP
        FETCH cur_bookings INTO rec;
        EXIT WHEN NOT FOUND;

        BEGIN
            INSERT INTO booking_archive (booking_id, user_id, flight_id,
                                         date_booking, seat, is_paid, reason)
            VALUES (rec.booking_id, rec.user_id, OLD.flight_id,
                    rec.date_booking, rec.seat, rec.is_paid,
                    'видалення рейсу ' || OLD.flight_id);

            DELETE FROM booking WHERE booking_id = rec.booking_id;
            v_archived := v_archived + 1;
        EXCEPTION
            WHEN check_violation THEN
                -- спрацювало chk_booking_archive_unpaid: бронювання оплачене
                v_blocked := v_blocked + 1;
                v_seats   := v_seats || rec.seat::text || ' ';
            WHEN unique_violation THEN
                v_note := concat_ws('; ', nullif(v_note, ''),
                                    'бронювання ' || rec.booking_id || ' уже в архіві');
        END;
    END LOOP;
    CLOSE cur_bookings;

    IF v_blocked > 0 THEN
        RAISE EXCEPTION
            'Рейс % не видалено: оплачених бронювань — % (місця: %)',
            OLD.flight_id, v_blocked, btrim(v_seats)
            USING ERRCODE = 'restrict_violation',
                  HINT = 'Видалення рейсу з оплаченими бронюваннями заборонено.';
    END IF;

    INSERT INTO flight_audit (flight_id, operation, old_route, old_price,
                              old_departure, paid_bookings, note)
    VALUES (OLD.flight_id, 'DELETE',
            OLD.departure_city || ' -> ' || OLD.arrival_city,
            OLD.ticket_price, OLD.departure, 0,
            'заархівовано бронювань: ' || v_archived
            || coalesce('; ' || nullif(v_note, ''), ''));

    RETURN OLD;
END;
$$;

COMMENT ON FUNCTION fn_flight_before_change() IS
    'BEFORE UPDATE OR DELETE на flight: контроль напрямку, нормалізація, '
    'протоколювання змін і архівне вилучення бронювань';

-- ---------------------------------------------------------------------
-- 3. Тригер: одна функція на дві події, рівень рядка
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_flight_before_change ON flight;

CREATE TRIGGER trg_flight_before_change
    BEFORE UPDATE OR DELETE ON flight
    FOR EACH ROW
    EXECUTE FUNCTION fn_flight_before_change();

-- ---------------------------------------------------------------------
-- 4. Перевірка: тригер зареєстровано
-- ---------------------------------------------------------------------
SELECT tgname AS trigger_name,
       tgtype,
       CASE WHEN (tgtype & 2)  > 0 THEN 'BEFORE' ELSE 'AFTER' END AS timing,
       CASE WHEN (tgtype & 4)  > 0 THEN 'INSERT ' ELSE '' END ||
       CASE WHEN (tgtype & 8)  > 0 THEN 'DELETE ' ELSE '' END ||
       CASE WHEN (tgtype & 16) > 0 THEN 'UPDATE ' ELSE '' END AS events,
       'FOR EACH ROW' AS level
FROM pg_trigger
WHERE tgrelid = 'flight'::regclass
  AND NOT tgisinternal;
