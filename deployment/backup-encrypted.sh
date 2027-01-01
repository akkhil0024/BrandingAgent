#!/bin/sh
set -eu
umask 077
target="${1:?output age file required}"
recipient="${BACKUP_AGE_RECIPIENT:?age public recipient required}"
test ! -e "$target"
tmp=$(mktemp)
trap 'rm -f "$tmp" "$target.partial"' EXIT
docker compose -f compose.production.yaml exec -T postgres pg_dump -U branding -d branding -Fc > "$tmp"
age -r "$recipient" -o "$target.partial" "$tmp"
mv "$target.partial" "$target"
