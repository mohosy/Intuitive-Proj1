select
  case_id,
  min(event_ts) as case_start_ts,
  max(event_ts) as case_end_ts,
  count(*) as event_count,
  round(avg(latency_ms)::numeric, 2) as avg_latency_ms,
  sum(case when error_code like 'ERR_%' then 1 else 0 end) as error_count
from {{ ref('stg_robot_events') }}
group by case_id
