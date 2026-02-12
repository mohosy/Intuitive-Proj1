# Recruiter-Proof Data Pipeline MVP

This project demonstrates a reliability-first data pipeline aligned with Intuitive's Data Services stack.

## Stack
- Python
- PostgreSQL
- Airflow-style DAG definition (in `airflow/dags/pipeline_dag.py`)
- dbt (models + tests)
- FastAPI
- Docker Compose

## What it proves
- Deterministic seeded input generation
- Contract validation with JSON Schema
- Quarantine path for malformed records
- Idempotent ingestion (`ON CONFLICT DO NOTHING`)
- dbt transformation + data quality tests
- API metrics directly backed by SQL marts
- One-command end-to-end verification

## Quick start
```bash
make verify
```

## Useful commands
```bash
make up
make run-pipeline
make dbt-run
make dbt-test
docker compose up -d api
curl http://localhost:8000/health
make test
make down
```

## API endpoints
- `GET /health`
- `GET /api/v1/pipeline/status`
- `GET /api/v1/robots/{robot_id}/reliability?hours=24`
- `GET /api/v1/cases/{case_id}/summary`
- `GET /api/v1/anomalies?severity=high`

## Interview talking points
- Built an idempotent telemetry ingestion flow with strict contract validation and quarantine handling.
- Implemented dbt-modeled marts and service APIs to expose reliability/freshness KPIs.
- Added one-command reproducible verification for demo credibility.
