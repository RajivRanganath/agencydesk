#!/bin/sh
# Starts PostgreSQL from the template made in the Dockerfile, then runs the app.
# In demo mode the app adds the sample data itself, at startup and every few hours.
set -e

# PostgreSQL refuses to run as root, so switch user if the host starts the container as root
if [ "$(id -u)" = 0 ]; then
  exec setpriv --reuid=app --regid=app --clear-groups env HOME=/home/app sh "$0"
fi

RUN_DIR=/tmp/agencydesk

# Always begin from the template (tables, no rows), so a restart puts the demo back to its first state
rm -rf "$RUN_DIR"
mkdir -m 700 "$RUN_DIR"
cp -r "$HOME/pgtemplate" "$RUN_DIR/data"

# Only reachable through a socket inside the container. Durability is off because the data is throwaway.
pg_ctl start -w -D "$RUN_DIR/data" -l "$RUN_DIR/postgres.log" -o "-k $RUN_DIR -c listen_addresses='' \
  -c shared_buffers=32MB -c max_connections=30 -c fsync=off -c full_page_writes=off -c synchronous_commit=off" \
  || { cat "$RUN_DIR/postgres.log"; exit 1; }

exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-7860}" --proxy-headers --forwarded-allow-ips '*'
