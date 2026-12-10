# Histórico de versões

## 1.2.0
- Métricas no formato Prometheus em `/metrics` e logs estruturados em JSON.
- Stack de observabilidade: Prometheus, Loki, Alloy e Grafana com dashboard pronto.
- Pipeline DevSecOps: Bandit (SAST), pip-audit e Trivy (dependências, segredos, Dockerfile e imagem).
- Segurança: Flask 3.0.3 → 3.1.3 e Gunicorn 22.0.0 → 23.0.0 por vulnerabilidades conhecidas.

## 1.1.1
- Correção: porta do servidor de volta para 8000.

## 1.1.0
- Versão com falha proposital de porta (usada na simulação de rollback).

## 1.0.0
- Primeira versão: quadro de tarefas com API, página web e banco PostgreSQL.
- Pipeline de CI, Dockerfile, Docker Compose e pipeline de CD.
