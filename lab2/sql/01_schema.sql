-- =====================================================================
--  РГР. Предметна область "Бронювання квитків на транспорт"
--  Скрипт 01. Створення структури бази даних (PostgreSQL 14+)
--  Виконати в pgAdmin 4 (Query Tool) у базі booking_db.
-- =====================================================================

DROP TABLE IF EXISTS service   CASCADE;
DROP TABLE IF EXISTS booking   CASCADE;
DROP TABLE IF EXISTS flight    CASCADE;
DROP TABLE IF EXISTS transport CASCADE;
DROP TABLE IF EXISTS users     CASCADE;

-- ---------------------------------------------------------------------
-- Клієнти системи бронювання
-- ---------------------------------------------------------------------
CREATE TABLE users (
    user_id           integer      GENERATED ALWAYS AS IDENTITY,
    first_name        varchar(50)  NOT NULL,
    last_name         varchar(50)  NOT NULL,
    email             varchar(100) NOT NULL,
    date_registration timestamptz  NOT NULL DEFAULT now(),
    CONSTRAINT users_pkey        PRIMARY KEY (user_id),
    CONSTRAINT uq_users_email    UNIQUE (email),
    CONSTRAINT chk_users_email   CHECK (email LIKE '%@%.%'),
    CONSTRAINT chk_users_name    CHECK (length(trim(first_name)) > 0
                                    AND length(trim(last_name))  > 0)
);

COMMENT ON TABLE  users IS 'Зареєстровані клієнти системи бронювання';
COMMENT ON COLUMN users.date_registration IS 'Момент реєстрації клієнта';

-- ---------------------------------------------------------------------
-- Транспортні засоби перевізників
-- ---------------------------------------------------------------------
CREATE TABLE transport (
    transport_id   integer     GENERATED ALWAYS AS IDENTITY,
    type_transport varchar(20) NOT NULL,
    number_transport varchar(20) NOT NULL,
    capacity       smallint    NOT NULL,
    carrier        varchar(50) NOT NULL,
    CONSTRAINT transport_pkey     PRIMARY KEY (transport_id),
    CONSTRAINT uq_transport_number UNIQUE (number_transport),
    CONSTRAINT chk_transport_type CHECK (type_transport IN
              ('Bus', 'Minibus', 'Train', 'Plane')),
    CONSTRAINT chk_transport_capacity CHECK (capacity > 0),
    CONSTRAINT chk_transport_carrier  CHECK (length(trim(carrier)) > 0)
);

COMMENT ON TABLE  transport IS 'Транспортні засоби, що виконують рейси';
COMMENT ON COLUMN transport.capacity IS 'Кількість місць у салоні';

-- ---------------------------------------------------------------------
-- Рейси (напрямок + дата/час відправлення + ціна квитка)
-- ---------------------------------------------------------------------
CREATE TABLE flight (
    flight_id       integer       GENERATED ALWAYS AS IDENTITY,
    departure_city  varchar(50)   NOT NULL,
    arrival_city    varchar(50)   NOT NULL,
    departure       timestamptz   NOT NULL,
    ticket_price    numeric(10,2) NOT NULL,
    CONSTRAINT flight_pkey      PRIMARY KEY (flight_id),
    CONSTRAINT chk_flight_price CHECK (ticket_price >= 0),
    CONSTRAINT chk_flight_cities CHECK (departure_city <> arrival_city)
);

COMMENT ON TABLE  flight IS 'Розклад рейсів';
COMMENT ON COLUMN flight.ticket_price IS 'Вартість квитка на рейс, грн';

-- ---------------------------------------------------------------------
-- Бронювання місця на рейсі конкретним клієнтом
-- ---------------------------------------------------------------------
CREATE TABLE booking (
    booking_id   integer     GENERATED ALWAYS AS IDENTITY,
    user_id      integer     NOT NULL,
    flight_id    integer     NOT NULL,
    date_booking timestamptz NOT NULL DEFAULT now(),
    seat         integer     NOT NULL,
    is_paid      boolean     NOT NULL DEFAULT false,
    CONSTRAINT booking_pkey    PRIMARY KEY (booking_id),
    CONSTRAINT uq_booking_seat UNIQUE (flight_id, seat),
    CONSTRAINT chk_booking_seat CHECK (seat > 0),
    CONSTRAINT fk_booking_user   FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_booking_flight FOREIGN KEY (flight_id)
        REFERENCES flight (flight_id) ON DELETE RESTRICT ON UPDATE CASCADE
);

COMMENT ON TABLE  booking IS 'Бронювання: клієнт + рейс + номер місця';
COMMENT ON COLUMN booking.is_paid IS 'Ознака оплати бронювання (true/false)';

-- ---------------------------------------------------------------------
-- Асоціативна сутність: який транспорт обслуговує який рейс
-- ---------------------------------------------------------------------
CREATE TABLE service (
    transport_id integer     NOT NULL,
    flight_id    integer     NOT NULL,
    service_date timestamptz NOT NULL,
    CONSTRAINT service_pkey PRIMARY KEY (transport_id, flight_id),
    CONSTRAINT fk_service_transport FOREIGN KEY (transport_id)
        REFERENCES transport (transport_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_service_flight FOREIGN KEY (flight_id)
        REFERENCES flight (flight_id) ON DELETE CASCADE ON UPDATE CASCADE
);

COMMENT ON TABLE service IS 'Призначення транспорту на рейс (M:N)';

-- ---------------------------------------------------------------------
-- Індекси під пошукові запити пункту 3
-- ---------------------------------------------------------------------
CREATE INDEX idx_flight_departure ON flight  USING btree (departure);
CREATE INDEX idx_flight_route     ON flight  USING btree (departure_city, arrival_city);
CREATE INDEX idx_booking_user     ON booking USING btree (user_id);
CREATE INDEX idx_booking_date     ON booking USING btree (date_booking);
CREATE INDEX idx_booking_paid     ON booking USING btree (is_paid);
CREATE INDEX idx_users_last_name  ON users   USING btree (last_name);
