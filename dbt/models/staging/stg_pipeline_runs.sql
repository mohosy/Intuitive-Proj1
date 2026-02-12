select
  run_id,
  started_at,
  finished_at,
  status,
  valid_robot_count,
  valid_qc_count,
  bad_record_count,
  notes
from {{ source('raw', 'pipeline_runs') }}
