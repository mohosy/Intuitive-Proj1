import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import psycopg
from psycopg.rows import dict_row

from src.generator.generate_data import generate
from src.ingestion.contracts import ContractValidator


SCHEMA_SQL = """
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS raw.robot_events (
  event_id TEXT PRIMARY KEY,
  event_ts TIMESTAMPTZ NOT NULL,
  robot_id TEXT NOT NULL,
  case_id TEXT NOT NULL,
  subsystem TEXT NOT NULL,
  latency_ms INTEGER NOT NULL,
  error_code TEXT NOT NULL,
  firmware_version TEXT NOT NULL,
  ingest_run_id TEXT NOT NULL,
  ingest_ts TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.manufacturing_qc_events (
  qc_event_id TEXT PRIMARY KEY,
  event_ts TIMESTAMPTZ NOT NULL,
  robot_id TEXT NOT NULL,
  component TEXT NOT NULL,
  measurement NUMERIC(10,4) NOT NULL,
  status TEXT NOT NULL,
  batch_id TEXT NOT NULL,
  ingest_run_id TEXT NOT NULL,
  ingest_ts TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.bad_records (
  id BIGSERIAL PRIMARY KEY,
  source_type TEXT NOT NULL,
  source_file TEXT NOT NULL,
  payload JSONB NOT NULL,
  reason TEXT NOT NULL,
  ingest_run_id TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw.pipeline_runs (
  run_id TEXT PRIMARY KEY,
  started_at TIMESTAMPTZ NOT NULL,
  finished_at TIMESTAMPTZ,
  status TEXT NOT NULL,
  valid_robot_count INTEGER NOT NULL DEFAULT 0,
  valid_qc_count INTEGER NOT NULL DEFAULT 0,
  bad_record_count INTEGER NOT NULL DEFAULT 0,
  notes TEXT
);
"""


@dataclass
class PipelineResult:
    run_id: str
    valid_robot_count: int
    valid_qc_count: int
    bad_record_count: int


def _now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_schema(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()


def _iter_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def _insert_pipeline_run(conn: psycopg.Connection, run_id: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO raw.pipeline_runs (run_id, started_at, status)
            VALUES (%s, %s, 'running')
            ON CONFLICT (run_id) DO NOTHING
            """,
            (run_id, _now()),
        )
    conn.commit()


def _finalize_pipeline_run(conn: psycopg.Connection, result: PipelineResult) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE raw.pipeline_runs
            SET finished_at = %s,
                status = 'success',
                valid_robot_count = %s,
                valid_qc_count = %s,
                bad_record_count = %s
            WHERE run_id = %s
            """,
            (
                _now(),
                result.valid_robot_count,
                result.valid_qc_count,
                result.bad_record_count,
                result.run_id,
            ),
        )
    conn.commit()


def _mark_failed(conn: psycopg.Connection, run_id: str, note: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE raw.pipeline_runs
            SET finished_at = %s,
                status = 'failed',
                notes = %s
            WHERE run_id = %s
            """,
            (_now(), note[:4000], run_id),
        )
    conn.commit()


def _load_data(conn: psycopg.Connection, run_id: str, robot_path: Path, qc_path: Path) -> PipelineResult:
    validator = ContractValidator(Path("contracts"))
    valid_robot = 0
    valid_qc = 0
    bad = 0

    with conn.cursor() as cur:
        for row in _iter_jsonl(robot_path):
            err = validator.validate("robot", row)
            if err:
                bad += 1
                cur.execute(
                    """
                    INSERT INTO raw.bad_records (source_type, source_file, payload, reason, ingest_run_id)
                    VALUES (%s, %s, %s::jsonb, %s, %s)
                    """,
                    ("robot", robot_path.name, json.dumps(row), err, run_id),
                )
                continue

            cur.execute(
                """
                INSERT INTO raw.robot_events
                (event_id, event_ts, robot_id, case_id, subsystem, latency_ms, error_code, firmware_version, ingest_run_id)
                VALUES (%(event_id)s, %(event_ts)s, %(robot_id)s, %(case_id)s, %(subsystem)s,
                        %(latency_ms)s, %(error_code)s, %(firmware_version)s, %(ingest_run_id)s)
                ON CONFLICT (event_id) DO NOTHING
                """,
                {**row, "ingest_run_id": run_id},
            )
            if cur.rowcount == 1:
                valid_robot += 1

        for row in _iter_jsonl(qc_path):
            err = validator.validate("qc", row)
            if err:
                bad += 1
                cur.execute(
                    """
                    INSERT INTO raw.bad_records (source_type, source_file, payload, reason, ingest_run_id)
                    VALUES (%s, %s, %s::jsonb, %s, %s)
                    """,
                    ("qc", qc_path.name, json.dumps(row), err, run_id),
                )
                continue

            cur.execute(
                """
                INSERT INTO raw.manufacturing_qc_events
                (qc_event_id, event_ts, robot_id, component, measurement, status, batch_id, ingest_run_id)
                VALUES (%(qc_event_id)s, %(event_ts)s, %(robot_id)s, %(component)s, %(measurement)s,
                        %(status)s, %(batch_id)s, %(ingest_run_id)s)
                ON CONFLICT (qc_event_id) DO NOTHING
                """,
                {**row, "ingest_run_id": run_id},
            )
            if cur.rowcount == 1:
                valid_qc += 1

    conn.commit()
    return PipelineResult(run_id=run_id, valid_robot_count=valid_robot, valid_qc_count=valid_qc, bad_record_count=bad)


def run_pipeline(database_url: str, generate_input: bool = True, data_dir: str = "data/generated") -> PipelineResult:
    run_id = str(uuid.uuid4())
    robot_path = Path(data_dir) / "robot_events.jsonl"
    qc_path = Path(data_dir) / "qc_events.jsonl"

    if generate_input or not (robot_path.exists() and qc_path.exists()):
        generate(robot_path, qc_path, seed=42)

    with psycopg.connect(database_url, autocommit=False, row_factory=dict_row) as conn:
        ensure_schema(conn)
        _insert_pipeline_run(conn, run_id)
        try:
            result = _load_data(conn, run_id, robot_path, qc_path)
            _finalize_pipeline_run(conn, result)
            return result
        except Exception as exc:  # pragma: no cover
            _mark_failed(conn, run_id, repr(exc))
            raise


def fetch_counts(database_url: str) -> dict[str, int]:
    with psycopg.connect(database_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                  (SELECT COUNT(*) FROM raw.robot_events) AS robot_count,
                  (SELECT COUNT(*) FROM raw.manufacturing_qc_events) AS qc_count,
                  (SELECT COUNT(*) FROM raw.bad_records) AS bad_count
                """
            )
            return cur.fetchone()


def run_dbt(database_url: str) -> None:
    os.environ["DATABASE_URL"] = database_url
    os.system("dbt run --project-dir /app/dbt --profiles-dir /app/dbt/profiles")
    os.system("dbt test --project-dir /app/dbt --profiles-dir /app/dbt/profiles")
