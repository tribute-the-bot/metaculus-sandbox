#!/bin/sh
# Run your metac-bot-template bot against the sandbox: fake LLM, no internet, no token, no cost.
# Usage: ./up.sh && ./test-bot.sh /path/to/your/bot      (the directory with main.py)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
bot=$(cd "${1:?usage: ./test-bot.sh /path/to/your/bot}" && pwd)
port=${PORT:-8765}
[ -f "$bot/main.py" ] || { echo "no main.py in $bot" >&2; exit 2; }
docker build -q -t mc-sandbox-bot - < "$here/template-bot/Dockerfile" >/dev/null
token=$(docker exec mc-sandbox-app python manage.py shell -c \
  "from authentication.models import ApiKey; print(ApiKey.objects.get(user__username='testbot').key)" | tail -1)
# An internal network has no way out: the bot can reach the sandbox server and nothing else.
docker network create --internal mc-sandbox-int >/dev/null 2>&1 || true
docker network connect --alias sandbox.metaculus.com mc-sandbox-int mc-sandbox-app 2>/dev/null || true
status=0
docker run --rm --network mc-sandbox-int --cap-drop ALL --security-opt no-new-privileges \
  --memory 1g --pids-limit 256 -v "$bot:/tpl:ro" -v "$here/template-bot:/h:ro" -w /tmp \
  -e METACULUS_TOKEN="$token" -e METACULUS_API_BASE_URL=http://sandbox.metaculus.com:8000/api \
  -e OPENAI_API_KEY=fake -e LITELLM_LOCAL_MODEL_COST_MAP=True mc-sandbox-bot python -B /h/run.py || status=$?
PORT=$port "$here/missed.py" "$token" || status=1
exit $status
