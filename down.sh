#!/bin/sh
docker rm -f -v mc-sandbox-app mc-sandbox-db mc-sandbox-redis >/dev/null 2>&1
docker network rm mc-sandbox >/dev/null 2>&1
docker network rm mc-sandbox-int >/dev/null 2>&1
exit 0
