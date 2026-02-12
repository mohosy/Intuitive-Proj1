import os
from typing import Any

import psycopg
from fastapi import FastAPI, HTTPException, Query
from psycopg.rows import dict_row

app = FastAPI(title="Intuitive Project API", version="1.0.0")


def _db_url() -> str:
    return os.getenv("DATABASE_URL", "postgresql://pipeline:pipeline@localhost:5432/pipeline")


def _fetch_one(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    with psycopg.connect(_db_url(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone()


def _fetch_all(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with psycopg.connect(_db_url(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


def _analytics_schema() -> str:
    with psycopg.connect(_db_url(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT table_schema
                FROM information_schema.tables
                WHERE table_name = 'mart_pipeline_sla'
                  AND table_schema IN ('analytics', 'analytics_analytics')
                ORDER BY CASE WHEN table_schema = 'analytics' THEN 0 ELSE 1 END
                LIMIT 1
                """
            )
            row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Analytics schema not initialized")
    return row["table_schema"]


@app.get("/health")
def health() -> dict[str, str]:
    try:
        row = _fetch_one("SELECT 'ok' as db_status")
        return {"status": "ok", "database": row["db_status"]}
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/api/v1/pipeline/status")
def pipeline_status() -> dict[str, Any]:
    schema = _analytics_schema()
    row = _fetch_one(f"SELECT * FROM {schema}.mart_pipeline_sla LIMIT 1")
    if not row:
        raise HTTPException(status_code=404, detail="Pipeline status unavailable")
    return row


@app.get("/api/v1/robots/{robot_id}/reliability")
def robot_reliability(robot_id: str, hours: int = Query(default=24, ge=1, le=168)) -> dict[str, Any]:
    schema = _analytics_schema()
    row = _fetch_one(
        f"""
        SELECT *
        FROM {schema}.mart_robot_reliability
        WHERE robot_id = %s
        """,
        (robot_id,),
    )
    if not row:
        raise HTTPException(status_code=404, detail="Robot not found")
    row["window_hours"] = hours
    return row


@app.get("/api/v1/cases/{case_id}/summary")
def case_summary(case_id: str) -> dict[str, Any]:
    schema = _analytics_schema()
    row = _fetch_one(
        f"""
        SELECT *
        FROM {schema}.mart_case_summary
        WHERE case_id = %s
        """,
        (case_id,),
    )
    if not row:
        raise HTTPException(status_code=404, detail="Case not found")
    return row


@app.get("/api/v1/anomalies")
def anomalies(severity: str = Query(default="high", pattern="^(high|medium|low)$")) -> list[dict[str, Any]]:
    schema = _analytics_schema()
    rows = _fetch_all(
        f"""
        SELECT *
        FROM {schema}.mart_anomalies
        WHERE severity = %s
        ORDER BY event_ts DESC
        LIMIT 100
        """,
        (severity,),
    )
    return rows
