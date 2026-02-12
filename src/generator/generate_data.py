import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _iso(ts: datetime) -> str:
    return ts.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def generate(robot_path: Path, qc_path: Path, seed: int = 42) -> None:
    rng = random.Random(seed)
    base = datetime(2026, 2, 1, 12, 0, 0, tzinfo=timezone.utc)

    robot_rows = []
    qc_rows = []

    robots = ["R-001", "R-002", "R-003"]
    subsystems = ["vision", "arm", "network", "control"]
    components = ["arm_joint", "camera", "controller", "power_unit"]

    for i in range(60):
        ts = base + timedelta(minutes=i * 3)
        robot_id = robots[i % len(robots)]
        event = {
            "event_id": f"E-{i:04d}",
            "event_ts": _iso(ts),
            "robot_id": robot_id,
            "case_id": f"C-{1000 + (i % 8):04d}",
            "subsystem": subsystems[i % len(subsystems)],
            "latency_ms": 20 + (i % 50) + rng.randint(0, 15),
            "error_code": "OK" if i % 9 else "WARN_CALIBRATION",
            "firmware_version": "2.4.1"
        }
        if i in (11, 37):
            event["error_code"] = "ERR_CRITICAL"
            event["latency_ms"] = 180
        robot_rows.append(event)

    for i in range(24):
        ts = base + timedelta(minutes=i * 7)
        qc_rows.append(
            {
                "qc_event_id": f"Q-{i:04d}",
                "event_ts": _iso(ts),
                "robot_id": robots[i % len(robots)],
                "component": components[i % len(components)],
                "measurement": round(0.75 + rng.random() * 0.2, 4),
                "status": "fail" if i % 11 == 0 else "pass",
                "batch_id": f"B-{100 + (i % 5):03d}"
            }
        )

    # Intentional malformed records for quarantine-path demo.
    robot_rows.append(
        {
            "event_id": "E-BAD-1",
            "event_ts": _iso(base),
            "robot_id": "R-999",
            "case_id": "C-1001",
            "subsystem": "vision",
            "latency_ms": -5,
            "error_code": "OK",
            "firmware_version": "2.4.1"
        }
    )
    qc_rows.append(
        {
            "qc_event_id": "Q-BAD-1",
            "event_ts": _iso(base),
            "robot_id": "R-001",
            "component": "camera",
            "measurement": 0.82,
            "status": "unknown",
            "batch_id": "B-100"
        }
    )

    robot_path.parent.mkdir(parents=True, exist_ok=True)
    qc_path.parent.mkdir(parents=True, exist_ok=True)

    with robot_path.open("w", encoding="utf-8") as f:
        for row in robot_rows:
            f.write(json.dumps(row) + "\n")

    with qc_path.open("w", encoding="utf-8") as f:
        for row in qc_rows:
            f.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    generate(Path("data/generated/robot_events.jsonl"), Path("data/generated/qc_events.jsonl"))
