"""Métricas (Prometheus) e logs estruturados (JSON) da aplicação."""
import json
import logging
import os
import sys
import time

from flask import g, request
from prometheus_client import CollectorRegistry, PlatformCollector, ProcessCollector
from prometheus_flask_exporter import PrometheusMetrics

logger = logging.getLogger("quadro")


def _configurar_logs():
    if logger.handlers:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def registrar_observabilidade(app):
    """Expõe /metrics e grava uma linha de log JSON por requisição."""
    # Registro próprio por app: evita métricas duplicadas nos testes,
    # que criam a aplicação várias vezes.
    registry = CollectorRegistry()
    ProcessCollector(registry=registry)  # CPU e memória do processo
    PlatformCollector(registry=registry)
    metrics = PrometheusMetrics(app, registry=registry, group_by="url_rule")
    metrics.info("app_info", "Versão da aplicação", versao=os.getenv("APP_VERSION", "dev"))

    _configurar_logs()

    @app.before_request
    def _inicio():
        g._inicio = time.perf_counter()

    @app.after_request
    def _log(resposta):
        if request.path != "/metrics":
            duracao = time.perf_counter() - g.get("_inicio", time.perf_counter())
            nivel = logging.ERROR if resposta.status_code >= 500 else (
                logging.WARNING if resposta.status_code >= 400 else logging.INFO
            )
            logger.log(nivel, json.dumps({
                "nivel": logging.getLevelName(nivel),
                "metodo": request.method,
                "rota": request.path,
                "status": resposta.status_code,
                "duracao_ms": round(duracao * 1000, 2),
                "versao": os.getenv("APP_VERSION", "dev"),
            }, ensure_ascii=False))
        return resposta

    return metrics
