with base as (
  select
    robot_id,
    count(*) as total_events,
    sum(case when error_code like 'ERR_%' then 1 else 0 end) as error_events,
    percentile_cont(0.95) within group (order by latency_ms) as p95_latency_ms,
    max(event_ts) as last_event_ts
  from {{ ref('stg_robot_events') }}
  group by robot_id
)
select
  robot_id,
  total_events,
  error_events,
  round(error_events::numeric / nullif(total_events, 0), 4) as error_rate,
  round(p95_latency_ms::numeric, 2) as p95_latency_ms,
  last_event_ts
from base
