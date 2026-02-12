#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[verify] Starting postgres"
docker compose up -d postgres

echo "[verify] Waiting for postgres health"
for i in $(seq 1 40); do
  status="$(docker inspect --format='{{json .State.Health.Status}}' "$(docker compose ps -q postgres)" 2>/dev/null || echo '"starting"')"
  if [[ "$status" == '"healthy"' ]]; then
    break
  fi
  sleep 1
done

echo "[verify] Resetting database schemas for deterministic run"
docker compose exec -T postgres psql -U pipeline -d pipeline -v ON_ERROR_STOP=1 <<'SQL'
DROP SCHEMA IF EXISTS raw CASCADE;
DROP SCHEMA IF EXISTS analytics CASCADE;
DROP SCHEMA IF EXISTS analytics_analytics CASCADE;
CREATE SCHEMA raw;
CREATE SCHEMA analytics;
SQL

echo "[verify] Building latest runner image"
docker compose build runner

echo "[verify] Running first pipeline execution"
docker compose run --rm runner python scripts/run_pipeline.py

echo "[verify] Running dbt models"
docker compose run --rm runner dbt run --project-dir /app/dbt --profiles-dir /app/dbt/profiles

echo "[verify] Running dbt tests"
docker compose run --rm runner dbt test --project-dir /app/dbt --profiles-dir /app/dbt/profiles

echo "[verify] Running second pipeline execution for idempotency proof"
docker compose run --rm runner python scripts/run_pipeline.py --no-generate

ROBOT_COUNT_1=$(docker compose exec -T postgres psql -U pipeline -d pipeline -tAc "select count(*) from raw.robot_events;")
QC_COUNT_1=$(docker compose exec -T postgres psql -U pipeline -d pipeline -tAc "select count(*) from raw.manufacturing_qc_events;")

echo "[verify] Running pipeline third time to assert unchanged row counts"
docker compose run --rm runner python scripts/run_pipeline.py --no-generate >/dev/null

ROBOT_COUNT_2=$(docker compose exec -T postgres psql -U pipeline -d pipeline -tAc "select count(*) from raw.robot_events;")
QC_COUNT_2=$(docker compose exec -T postgres psql -U pipeline -d pipeline -tAc "select count(*) from raw.manufacturing_qc_events;")

if [[ "$ROBOT_COUNT_1" != "$ROBOT_COUNT_2" || "$QC_COUNT_1" != "$QC_COUNT_2" ]]; then
  echo "[verify] Idempotency check failed"
  exit 1
fi

echo "[verify] Starting API"
docker compose up -d --build api

for i in $(seq 1 40); do
  if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

echo "[verify] Validating API endpoints"
python3 - <<'PY'
import json
import urllib.request

base = "http://localhost:8000"

def get(path: str):
    with urllib.request.urlopen(base + path) as r:
        return json.loads(r.read().decode("utf-8"))

health = get("/health")
status = get("/api/v1/pipeline/status")
robot = get("/api/v1/robots/R-001/reliability?hours=24")
case = get("/api/v1/cases/C-1001/summary")
anomalies = get("/api/v1/anomalies?severity=high")

assert health["status"] == "ok"
assert status["status"] in {"success", "running", "failed"}
assert robot["robot_id"] == "R-001"
assert case["case_id"] == "C-1001"
assert isinstance(anomalies, list)
assert len(anomalies) >= 1

print("API checks passed")
PY

echo "[verify] Running unit/integration tests in container"
docker compose run --rm runner pytest -q

echo "[verify] SUCCESS"
