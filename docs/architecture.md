# Architecture

```mermaid
flowchart LR
  A["Synthetic Data Generator"] --> B["Contract Validation"]
  B --> C["raw.robot_events"]
  B --> D["raw.manufacturing_qc_events"]
  B --> E["raw.bad_records"]
  C --> F["dbt staging models"]
  D --> F
  F --> G["mart_robot_reliability"]
  F --> H["mart_case_summary"]
  F --> I["mart_pipeline_sla"]
  F --> J["mart_anomalies"]
  G --> K["FastAPI"]
  H --> K
  I --> K
  J --> K
```

## Reliability controls
- JSON Schema contract validation before load.
- Invalid records are quarantined with reason code.
- Idempotency via primary keys and `ON CONFLICT DO NOTHING`.
- Pipeline run metadata stored in `raw.pipeline_runs`.
- dbt tests enforce null/unique/value constraints.

## Tradeoffs
- PostgreSQL is used as the local warehouse stand-in for Snowflake.
- Airflow DAG is included as orchestration definition; scripted execution is used for deterministic local demo.
