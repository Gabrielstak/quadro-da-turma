#!/usr/bin/env bash
# Gera tráfego (com alguns erros de propósito) para alimentar o dashboard.
# Uso: bash scripts/gerar_trafego.sh [URL] [SEGUNDOS]
set -uo pipefail
URL="${1:-http://localhost:8000}"
FIM=$(( $(date +%s) + ${2:-120} ))
echo "Gerando tráfego em $URL até $(date -d @$FIM +%H:%M:%S 2>/dev/null || echo 'o fim')..."
while [ "$(date +%s)" -lt "$FIM" ]; do
  curl -s -o /dev/null "$URL/"
  curl -s -o /dev/null "$URL/api/tarefas"
  curl -s -o /dev/null -X POST "$URL/api/tarefas" -H 'Content-Type: application/json' -d "{\"titulo\":\"carga $RANDOM\"}"
  curl -s -o /dev/null -X POST "$URL/api/tarefas" -H 'Content-Type: application/json' -d '{"titulo":""}'   # 400
  curl -s -o /dev/null "$URL/api/tarefas/999999" -X DELETE                                                 # 404
  sleep 0.3
done
echo "Pronto."
