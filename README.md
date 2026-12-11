# AgendaFácil

[![CI](https://github.com/gustavoprehl/agendafacil/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/gustavoprehl/agendafacil/actions/workflows/ci.yml)

API REST de agendamento de serviços, base do trabalho final da disciplina de **Teste de Software** (PUC).
O sistema é deliberadamente simples. O foco é ter código **testável** em três frentes:

| Desafio | Técnica | Onde |
|---|---|---|
| 1 | **BDD** com behave, cenários em português | [`features/`](features/) · [docs/bdd.md](docs/bdd.md) |
| 2 | **Fault Injection** com pytest + `unittest.mock` + `dependency_overrides` | [`tests/fault_injection/`](tests/fault_injection/) · [docs/fault-injection.md](docs/fault-injection.md) |
| 3 | **Teste de desempenho** com Locust headless | [`performance/`](performance/) · [docs/desempenho.md](docs/desempenho.md) |

- Kanban: <https://github.com/users/gustavoprehl/projects/9>
- Swagger (com a API rodando): <http://localhost:8000/docs>
- Vídeo de apresentação: _link a adicionar após a gravação (#27)_

## Integrantes

| Nome | GitHub |
|---|---|
| Arthur Panzera | [@ArthurPanzera13](https://github.com/ArthurPanzera13) |
| Diogo C Brunoro | [@DiogoBrunoro](https://github.com/DiogoBrunoro) |
| Felipe Pereira | [@felipeaps46](https://github.com/felipeaps46) |
| Gabriel Reis | [@GabrielReiiss](https://github.com/GabrielReiiss) |
| Gustavo Prehl | [@gustavoprehl](https://github.com/gustavoprehl) |

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.12 |
| API | FastAPI + Uvicorn (Swagger em `/docs`) |
| Validação / configuração | Pydantic v2 + pydantic-settings |
| Persistência | SQLAlchemy 2.x + SQLite (arquivo em dev, `:memory:` nos testes) |
| Testes | pytest, pytest-cov, httpx (TestClient) |
| BDD | behave (`# language: pt`) |
| Fault Injection | pytest + `unittest.mock` + `app.dependency_overrides` |
| Desempenho | Locust |
| Qualidade | ruff (lint + format), pre-commit |
| Infra | Docker, docker-compose, GitHub Actions |

Decisões e alternativas descartadas: [docs/adr/0001-escolha-de-stack.md](docs/adr/0001-escolha-de-stack.md).
Arquitetura: [docs/arquitetura.md](docs/arquitetura.md).

## Funcionalidades

| Método | Rota | Requisito | Status |
|---|---|---|---|
| GET | `/health` | – | ✅ |
| GET | `/services` | RF01 | ✅ |
| POST | `/appointments` | RF02 | ✅ |
| GET | `/appointments` | RF03 | ✅ |
| GET | `/appointments/{id}` | RF03 | ✅ |
| PATCH | `/appointments/{id}/cancel` | RF04 | ✅ |
| GET | `/appointments/availability?service_id=&date=` | RF05 | ✅ |

Regras de negócio RN01–RN07 e decisões de domínio: [docs/regras-de-negocio.md](docs/regras-de-negocio.md).

Erros seguem sempre o mesmo formato:

```json
{"error": {"code": "SLOT_UNAVAILABLE", "message": "O horário ... conflita com outro agendamento."}}
```

## Como rodar

Pré-requisitos: Python 3.12 e `make`. No Windows use o Git Bash e instale o make com
`winget install ezwinports.make`, ou rode os comandos da coluna "sem make".

```bash
cp .env.example .env      # opcional: os valores padrão já funcionam
make install              # cria .venv e instala app + dev + perf + pre-commit
make run                  # API em http://localhost:8000 (Swagger em /docs)
```

| Alvo | O que faz | Sem make (com o venv ativado) |
|---|---|---|
| `make install` | venv + dependências | `pip install -e ".[dev,perf]"` |
| `make run` | sobe a API com reload | `uvicorn agendafacil.main:create_app --factory --reload` |
| `make seed` | cria o schema e popula os serviços | `python -m agendafacil.seed` |
| `make lint` | ruff check + format check | `ruff check . && ruff format --check .` |
| `make format` | formata/corrige | `ruff format . && ruff check --fix .` |
| `make test` | unit + integração + fault injection | `pytest` |
| `make bdd` | cenários BDD | `behave` |
| `make fault` | só Fault Injection | `pytest tests/fault_injection -v` |
| `make cov` | cobertura (terminal + `htmlcov/`) | `pytest --cov=agendafacil --cov-report=html` |
| `make perf-a` | Locust: 10 usuários, 1 min | `bash performance/run_experiment_a.sh` |
| `make perf-b` | Locust: 30 usuários, 1 min | `bash performance/run_experiment_b.sh` |

Os experimentos de desempenho precisam da API rodando em outro terminal (`make run`).
Os resultados (CSV + HTML) vão para `performance/results/`.

### Docker

Validado com Docker 29.10 (Docker Desktop no Windows): healthcheck, seed persistido em volume e
Locust no profile `perf`.

```bash
docker compose up --build                          # API em http://localhost:8000
docker compose --profile perf run --rm locust      # carga opcional contra o container
```

### requirements.txt

`requirements.txt` (runtime) e `requirements-dev.txt` (testes + desempenho) são gerados a partir do
`pyproject.toml` para quem prefere `pip install -r`.

## Estrutura

```
src/agendafacil/
  api/            routers (HTTP ↔ serviço) e injeção de dependências
  services/       regras de negócio
  repositories/   interfaces (Protocol) + implementação SQLAlchemy
  domain/         entidades, enums e exceções de domínio
  schemas/        modelos Pydantic de request/response
  core/           config, banco/transação, clock, logging, tratamento de erros
tests/            unit/, integration/, fault_injection/
features/         BDD (behave)
performance/      Locust + scripts dos experimentos
docs/             documentação, ADRs e evidências
```

## Fluxo de trabalho

- `main` é protegida e só recebe PR. `develop` é a branch de integração.
- Branches: `feat/<issue>-descricao`, `test/<issue>-descricao`, `docs/<issue>-descricao`.
- Commits em [Conventional Commits](https://www.conventionalcommits.org/) referenciando a issue,
  ex.: `feat(appointments): add conflict check (#7)`.
- O CI (ruff + pytest com cobertura + behave) roda em push e PR para `main` e `develop`.
