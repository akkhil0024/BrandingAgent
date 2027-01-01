#!/bin/sh
set -eu
umask 077
archive="${1:?encrypted backup required}"
identity="${2:?age identity required}"
db="restore_drill_$(date +%s)_$$"
dc(){ docker compose -f compose.production.yaml exec -T postgres "$@"; }
tmp=$(mktemp)
trap 'rm -f "$tmp"; dc dropdb -U branding --if-exists "$db"' EXIT
age -d -i "$identity" -o "$tmp" "$archive"
dc createdb -U branding "$db"
dc pg_restore -U branding -d "$db" --exit-on-error < "$tmp"
dc psql -U branding -d "$db" -v ON_ERROR_STOP=1 -c 'SELECT count(*) FROM brand_runs; SELECT count(*) FROM brand_publications; SELECT count(*) FROM brand_schema_history;'
