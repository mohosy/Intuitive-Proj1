select
  event_id,
  event_ts,
  robot_id,
  case_id,
  subsystem,
  latency_ms,
  error_code,
  case
    when latency_ms >= 170 or error_code like 'ERR_%' then 'high'
    when latency_ms >= 120 then 'medium'
    else 'low'
  end as severity
from {{ ref('stg_robot_events') }}
where latency_ms >= 120
   or error_code like 'ERR_%'
