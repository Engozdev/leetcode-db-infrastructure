#!/bin/bash

# Настройки по умолчанию
BACKUP_RETENTION_COUNT=${BACKUP_RETENTION_COUNT:-7}
POSTGRES_HOST=${POSTGRES_HOST:-db}
POSTGRES_USER=${POSTGRES_USER:-user}
POSTGRES_DB=${POSTGRES_DB:-pg_design}
BACKUP_DIR="/backups"

# Создание директории для бэкапов
mkdir -p $BACKUP_DIR

# Генерация имени файла с временной меткой
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/pg_backup_$TIMESTAMP.sql"

echo "$(date): Начало создания бэкапа базы данных $POSTGRES_DB"

# Создание дампа базы данных
PGPASSWORD=$POSTGRES_PASSWORD pg_dump -h $POSTGRES_HOST -U $POSTGRES_USER -d $POSTGRES_DB > $BACKUP_FILE

# Проверка успешности создания бэкапа
if [ $? -eq 0 ] && [ -s $BACKUP_FILE ]; then
    echo "$(date): Бэкап успешно создан: $BACKUP_FILE"
    
    # Сжатие бэкапа для экономии места
    gzip $BACKUP_FILE
    BACKUP_FILE="$BACKUP_FILE.gz"
    echo "$(date): Бэкап сжат: $BACKUP_FILE"
    
    # Удаление старых бэкапов (оставляем только последние N)
    cd $BACKUP_DIR
    ls -t pg_backup_*.sql.gz | tail -n +$((BACKUP_RETENTION_COUNT + 1)) | xargs -r rm -f
    
    REMAINING_COUNT=$(ls -1 pg_backup_*.sql.gz 2>/dev/null | wc -l)
    echo "$(date): Очистка завершена. Осталось бэкапов: $REMAINING_COUNT"
else
    echo "$(date): ОШИБКА: Не удалось создать бэкап"
    rm -f $BACKUP_FILE
    exit 1
fi

echo "$(date): Процесс бэкапа завершен"

# Тестовый запуск: docker compose exec backup /usr/local/bin/backup.sh