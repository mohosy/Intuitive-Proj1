import json
from pathlib import Path
from typing import Any, Dict

from jsonschema import Draft202012Validator, FormatChecker


class ContractValidator:
    def __init__(self, contracts_dir: Path) -> None:
        self._schemas = {
            "robot": self._load_schema(contracts_dir / "robot_event.jsonschema"),
            "qc": self._load_schema(contracts_dir / "manufacturing_qc_event.jsonschema"),
        }

    @staticmethod
    def _load_schema(path: Path) -> Draft202012Validator:
        with path.open("r", encoding="utf-8") as f:
            schema = json.load(f)
        return Draft202012Validator(schema, format_checker=FormatChecker())

    def validate(self, event_type: str, payload: Dict[str, Any]) -> str | None:
        validator = self._schemas[event_type]
        errors = sorted(validator.iter_errors(payload), key=lambda e: e.path)
        if not errors:
            return None
        return "; ".join(error.message for error in errors)
