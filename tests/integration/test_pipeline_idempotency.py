import os

import psycopg

from src.ingestion.pipeline import fetch_counts, run_pipeline


def test_idempotent_ingestion() -> None:
    db = os.getenv("DATABASE_URL")
    assert db
    with psycopg.connect(db, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("DROP SCHEMA IF EXISTS raw CASCADE;")
            cur.execute("DROP SCHEMA IF EXISTS analytics CASCADE;")
            cur.execute("DROP SCHEMA IF EXISTS analytics_analytics CASCADE;")
            cur.execute("CREATE SCHEMA raw;")
            cur.execute("CREATE SCHEMA analytics;")

    first = run_pipeline(database_url=db, generate_input=True)
    counts_after_first = fetch_counts(db)

    second = run_pipeline(database_url=db, generate_input=False)
    counts_after_second = fetch_counts(db)

    assert first.valid_robot_count > 0
    assert first.bad_record_count > 0

    # The second run should not add duplicate raw events.
    assert second.valid_robot_count == 0
    assert second.valid_qc_count == 0
    assert counts_after_first["robot_count"] == counts_after_second["robot_count"]
    assert counts_after_first["qc_count"] == counts_after_second["qc_count"]
