#!/usr/bin/env bash
# Experimento A – 10 usuários simultâneos, spawn rate 10/s, duração de 1 minuto.
# Pré-requisito: API rodando (make run) com o banco populado (make seed).
# Uso: HOST=http://localhost:8000 AGENDAFACIL_PERF_SCENARIO=availability ./performance/run_experiment_a.sh
set -euo pipefail

cd "$(dirname "$0")/.."
HOST="${HOST:-http://localhost:8000}"
OUT="performance/results/exp_a"
mkdir -p performance/results

echo "Experimento A | host=$HOST | cenário=${AGENDAFACIL_PERF_SCENARIO:-availability} | usuários=10"
locust -f performance/locustfile.py \
  --headless -u 10 -r 10 -t 1m \
  --host "$HOST" \
  --csv "$OUT" --html "$OUT.html" \
  --only-summary
