# Quadro da Turma

Aplicação web simples para o grupo anotar tarefas e marcar o que já foi entregue. Projeto da disciplina **Integração DevOps** (Ciência da Computação, CEUB, 2026_2, Prof. Danilo Silva).

## O que tem no projeto

| Entrega | Fase | Onde está |
|---|---|---|
| Código-fonte, interface e banco | A1 | `app/` (Python + Flask), `app/templates/index.html`, PostgreSQL |
| Testes automatizados | A1 | `tests/` (pytest, 13 testes) |
| Pipeline de CI | A1 | `.github/workflows/ci.yml` |
| Dockerfile e Docker Compose | A2 | `Dockerfile` (2 etapas, sem root, healthcheck), `docker-compose.yml` |
| Pipeline de CD e segredos | A2 | `.github/workflows/cd.yml`, GitHub Secrets |
| Versionamento e rollback | A2 | tags `vX.Y.Z`, `rollback.yml`, [`docs/rollback.md`](docs/rollback.md) |
| **Pipeline DevSecOps** | A3 | `.github/workflows/security.yml` (Bandit, pip-audit, Trivy) + scan da imagem no CI/CD |
| **Observabilidade** | A3 | `app/observabilidade.py`, pasta `observabilidade/` (Prometheus, Loki, Alloy, Grafana) |
| **Documentação técnica** | A3 | este README |

## Arquitetura da solução

```mermaid
flowchart LR
    U[Usuário / navegador] -->|HTTP :8000| APP[app<br/>Flask + Gunicorn]
    APP -->|SQL| DB[(db<br/>PostgreSQL 16)]
    PROM[Prometheus :9090] -->|lê /metrics a cada 5s| APP
    APP -.->|logs JSON no stdout| ALLOY[Alloy]
    ALLOY -->|envia logs| LOKI[Loki :3100]
    GRAF[Grafana :3000] --> PROM
    GRAF --> LOKI
```

- **app**: API REST + página web. Expõe `/metrics` (formato Prometheus) e escreve uma linha de log JSON por requisição (método, rota, status, duração, versão).
- **db**: PostgreSQL com volume persistente.
- **Prometheus**: coleta as métricas da aplicação.
- **Alloy + Loki**: o Alloy lê os logs dos contêineres pelo Docker e envia para o Loki.
- **Grafana**: dashboard "Quadro da Turma - Observabilidade", já provisionado, com os quatro sinais de ouro:

| Indicador | Métrica / consulta |
|---|---|
| Latência | `flask_http_request_duration_seconds` (p50, p95, p99 e p95 por rota) |
| Taxa de erros | `flask_http_request_total` com status 4xx e 5xx ÷ total |
| Tráfego | requisições por segundo, separadas por status |
| Consumo de recursos | `process_cpu_seconds_total` e `process_resident_memory_bytes` |
| Logs | painel do Loki com `{service="app"}` |
| Versão | `app_info{versao=...}` (mostra qual release está no ar) |

## Diagrama do pipeline

```mermaid
flowchart LR
    C[Commit / Pull Request] --> T[Testes<br/>pytest]
    T --> S1[SAST<br/>Bandit]
    T --> S2[Dependências e segredos<br/>pip-audit + Trivy fs]
    S1 --> B[Build da imagem<br/>+ Trivy image]
    S2 --> B
    B --> M{merge na main}
    M --> TAG[Tag vX.Y.Z]
    TAG --> CD1[Testes + Segurança]
    CD1 --> CD2[Build + scan<br/>+ publicação no GHCR]
    CD2 --> CD3[Deploy em homologação<br/>+ teste rápido + /metrics]
    CD3 --> OBS[Grafana]
    CD3 -. falhou .-> RB[Rollback manual<br/>rollback.yml]
```

| Workflow | Quando roda | O que faz |
|---|---|---|
| `ci.yml` | push na `main` e todo Pull Request | testes → segurança → build e scan da imagem |
| `security.yml` | chamado pelo CI e pelo CD | **SAST** com Bandit; **dependências** com pip-audit; **Trivy fs** (vulnerabilidades, segredos vazados e erros no Dockerfile) |
| `cd.yml` | tag `v*.*.*` | testes → segurança → build → **Trivy image** → publica no GHCR → deploy em homologação |
| `rollback.yml` | manual | volta homologação para uma versão anterior |

**Regras de bloqueio:** o pipeline falha se o Bandit achar problema de severidade média ou alta, se houver vulnerabilidade conhecida nas bibliotecas Python, se o Trivy achar vulnerabilidade ALTA/CRÍTICA com correção disponível nas dependências, um segredo no código, ou vulnerabilidade CRÍTICA corrigível na imagem. Vulnerabilidades ALTAS da imagem aparecem no relatório do job, sem bloquear.

## Como rodar na sua máquina (precisa do Docker Desktop)

1. Copie `.env.example` para `.env` e troque as senhas.
2. Rode `docker compose up --build`.
3. Abra:
   - Aplicação: <http://localhost:8000>
   - Grafana: <http://localhost:3000> (usuário `admin`, senha `GRAFANA_PASSWORD` do `.env`)
   - Prometheus: <http://localhost:9090>
4. Para ver o dashboard se mexendo: `bash scripts/gerar_trafego.sh` (gera tráfego por 2 minutos, com alguns erros 400/404 de propósito).

Para parar: `Ctrl + C` e depois `docker compose down`.

Para subir uma versão já publicada no GHCR: `bash scripts/deploy_local.sh 1.2.0`.

### Rodar testes e verificações de segurança sem Docker

```
pip install -r requirements-dev.txt
python -m pytest
bandit -r app -ll
pip install pip-audit && pip-audit -r requirements.txt
```

## Rotas

| Rota | O que faz |
|---|---|
| `GET /` | Página do quadro |
| `GET /health` | Mostra se a API está viva |
| `GET /version` | Mostra a versão em execução |
| `GET /metrics` | Métricas no formato Prometheus |
| `GET /api/tarefas` | Lista as tarefas |
| `POST /api/tarefas` | Cria tarefa (`{"titulo": "..."}`) |
| `PUT /api/tarefas/<id>` | Marca como concluída (`{"concluida": true}`) |
| `DELETE /api/tarefas/<id>` | Apaga a tarefa |

## Análise de riscos

| Risco | Prob. | Impacto | Mitigação no projeto |
|---|---|---|---|
| Biblioteca com vulnerabilidade conhecida | Média | Alto | pip-audit e Trivy no CI bloqueiam o merge. Na A3 isso já aconteceu: Flask 3.0.3 e Gunicorn 22.0.0 foram atualizados para 3.1.3 e 23.0.0 |
| Senha ou token no código | Baixa | Alto | GitHub Secrets, `.env` no `.gitignore`, varredura de segredos do Trivy |
| Erro de configuração que os testes não pegam (ex.: porta) | Média | Alto | Teste rápido depois do deploy e rollback para a imagem anterior em segundos |
| Imagem base com falhas do sistema operacional | Média | Médio | Imagem `slim`, usuário sem root, Trivy na imagem antes de publicar |
| Lentidão ou erros em produção sem ninguém perceber | Média | Médio | Dashboard com latência, erros, tráfego e recursos, e logs centralizados |
| Perda de dados do banco | Baixa | Alto | Volume persistente. Ponto de melhoria: backup automático com `pg_dump` |
| Ferramenta do pipeline comprometida (cadeia de suprimentos) | Baixa | Alto | Versões fixas das ferramentas (ex.: `aquasec/trivy:0.58.1`, `bandit==1.7.10`) |

## Post-mortem: deploy da v1.1.0

**Resumo:** a v1.1.0 foi publicada com o servidor escutando na porta 9000 em vez de 8000. O CI passou, mas o deploy em homologação falhou. Evidências completas em [`docs/rollback.md`](docs/rollback.md).

| | |
|---|---|
| **Impacto** | Homologação fora do ar; produção não foi afetada |
| **Detecção** | Automática, pelo teste rápido (`smoke_test.sh`) no job de deploy |
| **Causa raiz** | Mudança na porta do `Dockerfile`. Os testes unitários rodam a aplicação sem o Gunicorn, então não verificam a porta |
| **Resolução** | Rollback manual para a 1.0.0 (cerca de 30 s), seguido da correção na v1.1.1 |
| **Tempo até recuperar** | ~30 s depois de acionar o rollback |

**O que funcionou:** o teste rápido barrou a versão antes de chegar mais longe, e ter cada versão guardada no GHCR tornou o rollback trivial.

**O que melhoramos depois:** o deploy agora também confirma que `/metrics` responde, e o dashboard mostra a versão em execução e a taxa de erros, o que deixa uma falha desse tipo visível na hora.

**Próximos passos:** rollback automático quando o teste rápido falhar, e alertas no Grafana para taxa de erros acima de 5%.

## Organização

Divisão de funções em [`docs/divisao-grupo.md`](docs/divisao-grupo.md) e padrão de trabalho (Trunk-Based, Conventional Commits, Pull Requests) em [`CONTRIBUTING.md`](CONTRIBUTING.md).
