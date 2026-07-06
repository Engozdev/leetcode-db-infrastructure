#!/bin/bash

set -e

IFS=',' read -ra USERS <<< "$ANALYST_NAMES"


for user in "${USERS[@]}"; do
    password="${user}_123"

    psql -d pg_design -v ON_ERROR_STOP=1 <<SQL
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '$user') THEN
        CREATE ROLE $user LOGIN PASSWORD '$password';
        GRANT analytic TO $user;
    END IF;
END
\$\$;
SQL
done
