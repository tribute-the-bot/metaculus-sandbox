#!/bin/sh
# Local Metaculus server with one test tournament, "local-test", and a bot token.
# Usage: ./up.sh    (stop and delete everything: ./down.sh)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
port=${PORT:-8765}
src=$here/metaculus
[ -d "$src" ] || git clone --depth 1 https://github.com/Metaculus/Metaculus.git "$src"
docker build -q -f "$here/Dockerfile" -t mc-sandbox "$src"
"$here/down.sh"
# The server is someone else's code: it gets no host files and no secrets.
docker network create mc-sandbox >/dev/null
docker run -d --name mc-sandbox-db --network mc-sandbox -e POSTGRES_DB=metaculus \
  -e POSTGRES_USER=u -e POSTGRES_PASSWORD=p pgvector/pgvector:pg16 >/dev/null
docker run -d --name mc-sandbox-redis --network mc-sandbox redis:latest >/dev/null
docker run -d --name mc-sandbox-app --network mc-sandbox -p "127.0.0.1:$port:8000" \
  -e DATABASE_URL=postgres://u:p@mc-sandbox-db:5432/metaculus \
  -e REDIS_URL=redis://mc-sandbox-redis:6379 \
  -e SECRET_KEY=local-test-only -e DEBUG=false mc-sandbox \
  gunicorn metaculus_web.wsgi -b 0.0.0.0:8000 >/dev/null
# over TCP: the temporary server used during database init does not listen there
until docker exec mc-sandbox-db pg_isready -q -h 127.0.0.1 -U u -d metaculus; do sleep 2; done
docker exec mc-sandbox-app python manage.py migrate -v 0
token=$(docker exec -i mc-sandbox-app python manage.py shell < "$here/seed.py" | awk '/^TOKEN /{print $2}')
[ -n "$token" ] || { echo "seeding failed" >&2; exit 1; }
echo "API:        http://127.0.0.1:$port/api"
echo "Tournament: local-test"
echo "Token:      $token"
