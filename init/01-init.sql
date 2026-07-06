CREATE DATABASE pg_design;
-- Создаем пользователя миграций (если не существует)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'migrator') THEN
        CREATE USER migrator WITH PASSWORD 'supersecretpassword';
    END IF;
END
$$;

-- Предоставляем права на базу pg_design
GRANT ALL PRIVILEGES ON DATABASE pg_design TO migrator;
ALTER DATABASE pg_design OWNER TO migrator;

-- Предоставляем права на схему public
GRANT ALL ON SCHEMA public TO migrator;