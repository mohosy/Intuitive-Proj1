select
  qc_event_id,
  event_ts,
  robot_id,
  component,
  measurement,
  status,
  batch_id,
  ingest_run_id,
  ingest_ts
from {{ source('raw', 'manufacturing_qc_events') }}
