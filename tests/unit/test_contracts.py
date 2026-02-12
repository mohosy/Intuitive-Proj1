from pathlib import Path

from src.ingestion.contracts import ContractValidator


def test_robot_contract_accepts_valid_payload() -> None:
    validator = ContractValidator(Path("contracts"))
    payload = {
        "event_id": "E-0001",
        "event_ts": "2026-02-01T12:00:00Z",
        "robot_id": "R-001",
        "case_id": "C-1001",
        "subsystem": "vision",
        "latency_ms": 50,
        "error_code": "OK",
        "firmware_version": "2.4.1",
    }
    assert validator.validate("robot", payload) is None


def test_robot_contract_rejects_invalid_payload() -> None:
    validator = ContractValidator(Path("contracts"))
    payload = {
        "event_id": "E-0002",
        "event_ts": "not-a-ts",
        "robot_id": "R-001",
        "case_id": "C-1001",
        "subsystem": "vision",
        "latency_ms": -1,
        "error_code": "OK",
        "firmware_version": "2.4.1",
    }
    assert validator.validate("robot", payload) is not None
