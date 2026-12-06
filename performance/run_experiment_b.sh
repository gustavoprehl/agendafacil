#!/usr/bin/env bash
# Experimento B – 30 usuários simultâneos, spawn rate 30/s, duração de 1 minuto.
# Mesmas condições do experimento A (mesmo host, banco recém-populado, mesmo cenário).
# Uso: HOST=http://127.0.0.1:8000 AGENDAFACIL_PERF_SCENARIO=availability ./performance/run_experiment_b.sh
set -euo pipefail

cd "$(dirname "$0")/.."
HOST="${HOST:-http://127.0.0.1:8000}"  # 127.0.0.1: on Windows "localhost" tries IPv6 first (~2 s delay)
OUT="performance/results/exp_b"
mkdir -p performance/results

echo "Experimento B | host=$HOST | cenário=${AGENDAFACIL_PERF_SCENARIO:-availability} | usuários=30"
locust -f performance/locustfile.py \
  --headless -u 30 -r 30 -t 1m \
  --host "$HOST" \
  --csv "$OUT" --html "$OUT.html" \
  --only-summary
