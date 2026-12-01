#!/bin/sh
set -eu
: "${1:?backup path required}"
name="dental_restore_$(date +%s)"
docker compose exec -T db createdb -U postgres "$name"
docker compose exec -T db pg_restore -U postgres --exit-on-error -d "$name" < "$1"
docker compose exec -T db psql -U postgres -d "$name" -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM clinics; SELECT count(*) FROM patient_v2;"
echo "Restored into isolated database $name; inspect and remove manually."
