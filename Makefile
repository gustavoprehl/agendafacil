# AgendaFácil – atalhos de desenvolvimento.
# No Windows use Git Bash + make (ex.: `winget install ezwinports.make`) ou rode os comandos equivalentes.

ifeq ($(OS),Windows_NT)
	VENV_BIN := .venv/Scripts
else
	VENV_BIN := .venv/bin
endif
PY := $(VENV_BIN)/python
HOST ?= 0.0.0.0
PORT ?= 8000
export PYTHONUTF8 := 1

.PHONY: help venv install run seed lint format test bdd fault perf-a perf-b cov clean

help:  ## Lista os alvos disponíveis
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-10s %s\n", $$1, $$2}'

venv:
	@test -d .venv || python -m venv .venv

install: venv  ## Cria o venv e instala app + dependências de dev/perf + hooks
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -e ".[dev,perf]"
	$(VENV_BIN)/pre-commit install || true

run:  ## Sobe a API com reload (Swagger em http://localhost:8000/docs)
	$(VENV_BIN)/uvicorn agendafacil.main:create_app --factory --reload --host $(HOST) --port $(PORT)

seed:  ## Cria o schema e popula os serviços padrão
	$(PY) -m agendafacil.seed

lint:  ## ruff (lint + verificação de formatação)
	$(VENV_BIN)/ruff check .
	$(VENV_BIN)/ruff format --check .

format:  ## Formata e corrige automaticamente
	$(VENV_BIN)/ruff format .
	$(VENV_BIN)/ruff check --fix .

test:  ## Testes unitários, de integração e de fault injection
	$(PY) -m pytest

bdd:  ## Cenários BDD (behave, em português)
	$(VENV_BIN)/behave

fault:  ## Somente a suíte de Fault Injection (Desafio 2)
	$(PY) -m pytest tests/fault_injection -v; status=$$?; [ $$status -eq 0 ] || [ $$status -eq 5 ]

perf-a:  ## Experimento A – 10 usuários, 1 min (requer `make run` em outro terminal)
	PATH="$(VENV_BIN):$$PATH" bash performance/run_experiment_a.sh

perf-b:  ## Experimento B – 30 usuários, 1 min (requer `make run` em outro terminal)
	PATH="$(VENV_BIN):$$PATH" bash performance/run_experiment_b.sh

cov:  ## Testes com relatório de cobertura (terminal + htmlcov/)
	$(PY) -m pytest --cov=agendafacil --cov-report=term-missing --cov-report=html --cov-report=xml

clean:  ## Remove artefatos gerados
	rm -rf .pytest_cache .ruff_cache htmlcov coverage.xml reports *.db
