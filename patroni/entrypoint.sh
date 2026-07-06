#!/bin/bash
set -e

# Убедимся, что переменная окружения задана
: "${PATRONI_POSTGRESQL_DATA_DIR:?Need to set PATRONI_POSTGRESQL_DATA_DIR}"

# Создаем каталог данных, если его нет
if [ ! -d "$PATRONI_POSTGRESQL_DATA_DIR" ]; then
    mkdir -p "$PATRONI_POSTGRESQL_DATA_DIR"
fi

# Назначаем владельцем пользователя postgres
chown -R postgres:postgres "$PATRONI_POSTGRESQL_DATA_DIR" || true
chmod 700 "$PATRONI_POSTGRESQL_DATA_DIR" || true

# Удаляем сбойные инициализации
rm -rf "${PATRONI_POSTGRESQL_DATA_DIR}.failed" 2>/dev/null || true

# Фиксим права на другие директории
chown -R postgres:postgres /etc/patroni /var/log/patroni /home/postgres || true

# Подставляем переменные окружения в конфиг
envsubst < /etc/patroni/patroni.yml > /tmp/patroni.yml
chown postgres:postgres /tmp/patroni.yml

# Запускаем Patroni от имени postgres
exec su-exec postgres patroni /tmp/patroni.yml
