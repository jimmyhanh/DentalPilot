#!/bin/sh
set -eu
umask 077
: "${1:?output path required}"
docker compose exec -T db pg_dump -U postgres -Fc dental > "$1.tmp"
mv "$1.tmp" "$1"
