"""Airflow DAG definition for the reliability pipeline.

This DAG intentionally reuses the same pipeline module used by local scripts so behavior
is identical between scheduled and ad-hoc runs.
"""

from datetime import timedelta
import os

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator
except ImportError:  # Allows local repo usage without requiring Airflow runtime.
    DAG = None

from src.ingestion.pipeline import run_pipeline


def _ingest_validate_load() -> None:
    database_url = os.getenv("DATABASE_URL", "postgresql://pipeline:pipeline@postgres:5432/pipeline")
    run_pipeline(database_url=database_url, generate_input=True)


def _run_dbt() -> None:
    os.system("dbt run --project-dir /app/dbt --profiles-dir /app/dbt/profiles")
    os.system("dbt test --project-dir /app/dbt --profiles-dir /app/dbt/profiles")


def _publish_metrics() -> None:
    # Metrics are persisted in raw.pipeline_runs by pipeline module.
    return None


if DAG is not None:
    with DAG(
        dag_id="reliability_pipeline",
        start_date=None,
        schedule="*/30 * * * *",
        catchup=False,
        default_args={
            "retries": 2,
            "retry_delay": timedelta(seconds=20),
            "execution_timeout": timedelta(minutes=10),
        },
        description="Ingest -> validate -> quarantine -> load_raw -> run_dbt -> publish_metrics",
    ) as dag:
        ingest_validate_load = PythonOperator(task_id="ingest_validate_load", python_callable=_ingest_validate_load, sla=timedelta(minutes=2))
        run_dbt = PythonOperator(task_id="run_dbt", python_callable=_run_dbt, sla=timedelta(minutes=2))
        publish_metrics = PythonOperator(task_id="publish_metrics", python_callable=_publish_metrics, sla=timedelta(minutes=1))

        ingest_validate_load >> run_dbt >> publish_metrics
