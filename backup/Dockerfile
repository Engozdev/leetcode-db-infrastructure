FROM postgres:latest

# Установка cron и необходимых утилит
RUN apt-get update && \
    apt-get install -y cron gzip && \
    rm -rf /var/lib/apt/lists/*

# Создание директории для бэкапов
RUN mkdir -p /backups

# Копирование скрипта бэкапа
COPY backup.sh /usr/local/bin/backup.sh
RUN chmod +x /usr/local/bin/backup.sh

# Создание скрипта запуска
RUN echo '#!/bin/bash\n\
# Экспорт переменных окружения для cron\n\
printenv | grep -E "^(POSTGRES_|BACKUP_|PGPASSWORD)" > /etc/environment\n\
\n\
# Создание cron задачи\n\
echo "${BACKUP_INTERVAL_CRON:-0 2 * * *} . /etc/environment; /usr/local/bin/backup.sh >> /var/log/backup.log 2>&1" > /etc/cron.d/backup-job\n\
\n\
# Установка прав на cron файл\n\
chmod 0644 /etc/cron.d/backup-job\n\
\n\
# Применение cron задачи\n\
crontab /etc/cron.d/backup-job\n\
\n\
# Создание лог файла\n\
touch /var/log/backup.log\n\
\n\
# Запуск cron в foreground режиме\n\
echo "Backup service started with schedule: ${BACKUP_INTERVAL_CRON:-0 2 * * *}"\n\
cron -f' > /start-backup-service.sh

RUN chmod +x /start-backup-service.sh

CMD ["/start-backup-service.sh"]
