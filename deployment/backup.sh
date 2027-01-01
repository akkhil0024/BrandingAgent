#!/bin/sh
set -eu
umask 077
target="${1:?backup filename required}"
test ! -e "$target"
docker compose -f compose.production.yaml exec -T postgres pg_dump -U branding -d branding -Fc > "$target.tmp"
mv "$target.tmp" "$target"
