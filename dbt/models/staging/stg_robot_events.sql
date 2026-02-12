select
  event_id,
  event_ts,
  robot_id,
  case_id,
  subsystem,
  latency_ms,
  error_code,
  firmware_version,
  ingest_run_id,
  ingest_ts
from {{ source('raw', 'robot_events') }}
