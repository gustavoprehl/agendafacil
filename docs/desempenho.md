# Desafio 3 – Teste de desempenho

## Configuração

| Item | Valor |
|---|---|
| Ferramenta | Locust (headless) – [`performance/locustfile.py`](../performance/locustfile.py) |
| Endpoint avaliado | `GET /appointments/availability` (padrão) <!-- ou POST /appointments --> |
| Cenário Locust | `AGENDAFACIL_PERF_SCENARIO=availability` |
| Experimento A | 10 usuários, spawn 10/s, 1 min – `make perf-a` |
| Experimento B | 30 usuários, spawn 30/s, 1 min – `make perf-b` |
| Host | `http://127.0.0.1:8000` (no Windows, `localhost` tenta IPv6 antes e soma ~2 s à 1ª conexão) |
| Tempo de espera por usuário | 0,5 s a 1,5 s |
| Máquina | <!-- CPU, RAM, SO --> |
| API | <!-- uvicorn, nº de workers, versão --> |
| Banco | SQLite em arquivo, populado com o seed padrão <!-- + N agendamentos --> |

Os dois experimentos rodam **nas mesmas condições**: mesma máquina, banco recém-populado e
nenhuma outra carga relevante.

## Resultados

| Métrica | Experimento A (10 usuários) | Experimento B (30 usuários) | Variação |
|---|---|---|---|
| Requisições totais | | | |
| Tempo médio de resposta (ms) | | | |
| Mediana (ms) | | | |
| p95 (ms) | | | |
| Máximo (ms) | | | |
| Requisições por segundo (RPS) | | | |
| Taxa de erro (%) | | | |

Arquivos brutos: `performance/results/exp_a_stats.csv`, `exp_a.html`, `exp_b_stats.csv`, `exp_b.html`.

## Análise

<!-- Como o tempo de resposta e o RPS se comportaram com 3× mais usuários? Houve erros?
     Onde está o gargalo (CPU, GIL, SQLite com escrita serializada, consulta sem índice...)? -->

## Propostas de melhoria

<!-- Ex.: índices, cache da disponibilidade, mais workers no uvicorn, banco servidor (PostgreSQL),
     paginação, etc. -->
