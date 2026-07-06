FROM postgres:15-alpine

# Install dependencies
RUN apk add --no-cache \
    python3 \
    py3-pip \
    gcc \
    musl-dev \
    python3-dev \
    postgresql-dev \
    linux-headers \
    gettext \
    su-exec \
    bash

# Install Python packages globally
RUN pip3 install --break-system-packages \
    patroni[etcd3]==3.2.2 \
    psycopg2-binary==2.9.9 \
    python-etcd==0.4.5 \
    urllib3 \
    cdiff

# Create directories
RUN mkdir -p /etc/patroni /var/log/patroni /home/postgres

# Copy configuration
COPY patroni.yml /etc/patroni/patroni.yml
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Don't switch user here - handle it in entrypoint
EXPOSE 5432 8008

RUN adduser -D -s /bin/sh migrator

ENTRYPOINT ["/entrypoint.sh"]