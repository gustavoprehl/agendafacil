# Desafio 3 – Teste de desempenho

## Configuração

| Item | Valor |
|---|---|
| Ferramenta | Locust 2.48.0 (headless) – [`performance/locustfile.py`](../performance/locustfile.py) |
| Endpoint avaliado | `GET /appointments/availability` (RF05), serviço e data aleatórios nos próximos 14 dias |
| Cenário Locust | `AGENDAFACIL_PERF_SCENARIO=availability` |
| Experimento A | 10 usuários, spawn 10/s, 1 min – `make perf-a` |
| Experimento B | 30 usuários, spawn 30/s, 1 min – `make perf-b` |
| Host | `http://127.0.0.1:8000` (no Windows, `localhost` tenta IPv6 antes e soma ~2 s à 1ª conexão) |
| Tempo de espera por usuário | 0,5 s a 1,5 s |
| Máquina | Intel Core i7-13620H (10v núcleos / 16 threads), 7,6 GB de RAM (~0,8 GB livres), Windows 11 Enterprise |
| API | Python 3.14.7, FastAPI 0.165.2, uvicorn 0.55.0 com 1 worker e sem `--reload`, log em nível `INFO` |
| Banco | SQLite em arquivo, recriado antes de cada experimento só com o seed padrão (4 serviços, 0 agendamentos) |
| Data da execução | 08/12/2026 |

Os dois experimentos rodaram **nas mesmas condições**: mesma máquina, API reiniciada do zero,
banco novo e nenhuma outra carga relevante. Locust e API rodaram na mesma máquina.

### Como reproduzir

```bash
# terminal 1 – API (equivalente ao make run, mas sem --reload)
uvicorn agendafacil.main:create_app --factory --host 127.0.0.1 --port 8000

# terminal 2
make perf-a   # ou: bash performance/run_experiment_a.sh
# reiniciar a API com o banco apagado e então:
make perf-b   # ou: bash performance/run_experiment_b.sh
```

## Resultados

Valores do endpoint `GET /appointments/availability`, medidos pelo Locust (lado do cliente).

| Métrica | Experimento A (10 usuários) | Experimento B (30 usuários) | Variação |
|---|---|---|---|
| Requisições totais | 594 | 1.777 | ×2,99 |
| Tempo médio de resposta (ms) | 9,9 | 10,3 | +0,4 ms (+4%) |
| Mediana (ms) | 8 | 7 | −1 ms |
| p95 (ms) | 16 | 16 | 0 |
| p99 (ms) | 63 | 110 | +75% |
| Máximo (ms) | 67,7 | 121,9 | +80% |
| Requisições por segundo (RPS) | 10,0 | 29,9 | ×2,99 |
| Taxa de erro (%) | 0 | 0 | – |

A linha `Aggregated` dos CSVs também inclui o `GET /services` feito uma vez por usuário no início
(`/services (setup)`), por isso tem valores um pouco diferentes.

Tempo gasto **dentro da API**, calculado pelo campo `duration_ms` do log de acesso:

| Trecho | A – média / p95 / máx (ms) | B – média / p95 / máx (ms) |
|---|---|---|
| Execução inteira | 7,1 / 12,3 / 60,4 | 7,8 / 11,9 / 113,8 |
| Primeiros 2 s | 24,2 / – / 60,4 | 46,5 / – / 113,8 |
| A partir de 5 s (regime estável) | 6,4 / 11,1 / 27,5 | 6,1 / 10,7 / 36,3 |

Arquivos brutos em `performance/results/`: `exp_a.html`, `exp_a_stats.csv`,
`exp_a_stats_history.csv`, `exp_a_failures.csv`, `exp_a_exceptions.csv` e os equivalentes `exp_b_*`.

## Análise

- **O throughput cresceu na mesma proporção dos usuários** (×2,99 para ×3 usuários). Cada usuário
  espera em média 1 s entre requisições, então o máximo teórico é ~1 req/s por usuário (~10 e ~30
  RPS). A API atendeu toda a demanda gerada; o limite do RPS foi o tempo de espera do teste, não o
  servidor.
- **O tempo de resposta típico não mudou.** Média, mediana e p95 ficaram praticamente iguais em A e
  B. Em regime estável, o tempo dentro da API foi ~6 ms de média e ~11 ms de p95 nos dois casos. A
  diferença de ~3 ms entre o Locust e o log da API é o custo de rede local e do próprio cliente.
- **A piora está só na cauda (p99 e máximo) e se concentra no início.** Todos os usuários são criados
  no mesmo segundo e cada um chama `/services` e a disponibilidade em seguida, com a API ainda fria
  (primeiras conexões com o banco, primeiras consultas). Com 30 usuários essa rajada é 3× maior: o
  tempo médio na API nos 2 primeiros segundos foi de 46,5 ms em B contra 24,2 ms em A. Depois de
  ~5 s o p99 no servidor cai para ~22 ms nos dois experimentos.
- **Nenhum erro** em 2.371 requisições de disponibilidade.
- **Os experimentos não chegaram ao limite da aplicação.** Com 30 usuários a API ainda não mostra
  sinal de saturação, então A e B não permitem apontar o gargalo com medição. Pela arquitetura, os
  candidatos são: um único processo Python (GIL) executando as rotas síncronas no pool de threads, e
  o SQLite, que serializa escritas (relevante no cenário `create`, não no de leitura).

### Limitações do experimento

- Locust e API dividiram a mesma CPU e a memória livre era baixa (~0,8 GB), o que pode inflar a cauda.
- O banco tinha só o seed, sem agendamentos: a consulta de conflitos sempre volta vazia. Com a
  agenda cheia o custo por requisição tende a subir um pouco.
- Um minuto por experimento e uma única execução de cada; os números da cauda (p99, máximo) são os
  mais sensíveis a ruído.
- Ao encerrar o experimento A, o Locust registrou um erro interno ao fechar o CSV
  (`I/O operation on closed file`). É um problema do Locust no desligamento: os CSVs foram gravados
  por completo e não há falhas nem exceções registradas.

## Propostas de melhoria

1. **Encontrar o limite real**: um experimento com carga crescente (ex.: 100, 200 e 500 usuários, ou
   sem tempo de espera), com o Locust em outra máquina e monitorando CPU da API. Só assim dá para
   medir o gargalo, em vez de inferir.
2. **Aquecimento e rampa**: usar spawn rate menor (ex.: 5 usuários/s) e descartar os primeiros
   segundos da medição, ou aquecer a API na subida (abrir conexão e executar uma consulta no
   `lifespan`). Isso reduz o pico de p99/máximo visto no início.
3. **Mais workers no uvicorn** (`--workers N`) quando a CPU de um processo saturar, contornando o GIL.
   Com SQLite, ativar o modo WAL para que leituras não bloqueiem escritas entre processos.
4. **PostgreSQL** para o cenário de escrita (`create`): concorrência real e possibilidade de uma
   restrição de exclusão para o RN04, resolvendo também a limitação de concorrência descrita em
   [regras-de-negocio.md](regras-de-negocio.md#limitação-conhecida-concorrência).
5. **Repetir com a agenda populada** (centenas de agendamentos) e com o cenário `create`, para medir
   o efeito do índice `ix_appointments_status_interval` e da escrita.
6. **Cache da disponibilidade** por serviço e data, invalidado na criação e no cancelamento, só se os
   experimentos acima mostrarem que a consulta virou gargalo. Nos números atuais não há ganho que
   justifique a complexidade.
