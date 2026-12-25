#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if [ ! -f .env ]; then
  ( set -C
    printf "DB_PASSWORD=%s\nTOKEN_SECRET=%s\nMONITOR_PASSWORD=%s\n" \
      "$(openssl rand -hex 24)" "$(openssl rand -hex 32)" "$(openssl rand -hex 16)" >.env
  )
fi
case "${1:-start}" in
  stop) docker compose --profile monitoring stop; exit ;;
  start) docker compose up -d db spring web ;;
  monitoring) docker compose --profile monitoring up -d ;;
  *) echo 'demo.sh [start|monitoring|stop]' >&2; exit 2 ;;
esac
url="https://localhost:${HSMS_DEMO_PORT:-18443}"
for i in $(seq 1 60); do
  if curl --max-time 3 -ksf "$url/actuator/health/readiness" | grep -q '"status":"UP"'; then
    echo "СУСХ готова. Откройте $url в Chrome. Caddy использует локальный сертификат."
    exit 0
  fi
  sleep 2
done
docker compose logs --tail=40 spring
exit 1
