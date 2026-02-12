# 3-Minute Demo Script

1. `make verify`
- Explain this is a one-command credibility gate.

2. Show quarantine path
- Query `raw.bad_records` and show malformed records + reasons.

3. Show idempotency proof
- Re-run pipeline and show raw table counts unchanged.

4. Show dbt lineage
- Open `dbt/models/` and explain raw -> staging -> marts.

5. Hit API endpoints
- `/api/v1/pipeline/status`
- `/api/v1/robots/R-001/reliability?hours=24`
- `/api/v1/anomalies?severity=high`

6. Close with role mapping
- Reliability, testing, automation, and cloud-native patterns.
