with latest_run as (
  select *
  from {{ ref('stg_pipeline_runs') }}
  order by started_at desc
  limit 1
),
latest_event as (
  select max(event_ts) as latest_event_ts
  from {{ ref('stg_robot_events') }}
),
bad_count as (
  select count(*) as total_bad_records
  from {{ source('raw', 'bad_records') }}
)
select
  r.run_id,
  r.started_at,
  r.finished_at,
  r.status,
  r.valid_robot_count,
  r.valid_qc_count,
  r.bad_record_count,
  b.total_bad_records,
  e.latest_event_ts,
  round(extract(epoch from (now() - e.latest_event_ts)) / 60.0, 2) as freshness_lag_minutes
from latest_run r
cross join latest_event e
cross join bad_count b
