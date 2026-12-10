-- =====================================================================
--  Скрипт 06. Очищення даних без перестворення структури.
--  Ідентифікатори скидаються, щоб демонстраційні запити були
--  відтворюваними.
-- =====================================================================
TRUNCATE TABLE service, booking, flight, transport, users
    RESTART IDENTITY CASCADE;

SELECT 'users' AS table_name, count(*) FROM users
UNION ALL SELECT 'transport', count(*) FROM transport
UNION ALL SELECT 'flight',    count(*) FROM flight
UNION ALL SELECT 'booking',   count(*) FROM booking
UNION ALL SELECT 'service',   count(*) FROM service
ORDER BY 1;
