#!/usr/bin/env bash
# "Deploy" da versão publicada no GHCR na máquina da demonstração.
# Uso: bash scripts/deploy_local.sh 1.2.0
set -euo pipefail
VERSAO="${1:?informe a versão, ex.: 1.2.0}"
export APP_IMAGE="ghcr.io/gabrielstak/quadro-da-turma:$VERSAO"
echo "Baixando $APP_IMAGE ..."
docker compose pull app
docker compose up -d --no-build
bash "$(dirname "$0")/smoke_test.sh" http://localhost:8000 "$VERSAO"
echo "Abra o Grafana em http://localhost:3000"
