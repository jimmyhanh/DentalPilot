#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname dental --set=pw="$APP_DB_PASSWORD" <<'SQL'
CREATE ROLE dental_app LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD :'pw';
GRANT USAGE, CREATE ON SCHEMA public TO dental_app;
SQL
