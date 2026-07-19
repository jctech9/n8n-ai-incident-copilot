import json
import re
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
SECRET_PATTERN = re.compile(r"(?:sk|ghp|gho|github_pat)_[A-Za-z0-9_-]{16,}")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_json(path: Path, schema_path: Path) -> None:
    schema = load_json(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(load_json(path)), key=lambda error: list(error.path))
    if errors:
        details = "; ".join(error.message for error in errors)
        raise ValueError(f"{path.relative_to(ROOT)}: {details}")


def validate_workflow(path: Path) -> None:
    workflow = load_json(path)
    required = {"name", "nodes", "connections", "active", "settings"}
    missing = required - workflow.keys()
    if missing:
        raise ValueError(f"{path.relative_to(ROOT)}: missing keys {sorted(missing)}")
    if workflow["active"] is not False:
        raise ValueError(f"{path.relative_to(ROOT)}: exported workflow must be inactive")

    node_names = [node.get("name") for node in workflow["nodes"]]
    node_ids = [node.get("id") for node in workflow["nodes"]]
    if None in node_names or len(node_names) != len(set(node_names)):
        raise ValueError(f"{path.relative_to(ROOT)}: node names must be present and unique")
    if None in node_ids or len(node_ids) != len(set(node_ids)):
        raise ValueError(f"{path.relative_to(ROOT)}: node ids must be present and unique")

    known_names = set(node_names)
    for source, outputs in workflow["connections"].items():
        if source not in known_names:
            raise ValueError(f"{path.relative_to(ROOT)}: unknown source node {source}")
        for connection_type in outputs.values():
            for branch in connection_type:
                for connection in branch or []:
                    if connection.get("node") not in known_names:
                        raise ValueError(
                            f"{path.relative_to(ROOT)}: unknown target node "
                            f"{connection.get('node')}"
                        )

    serialized = json.dumps(workflow)
    if SECRET_PATTERN.search(serialized):
        raise ValueError(f"{path.relative_to(ROOT)}: possible secret found")


def main() -> int:
    incident_schema = ROOT / "schemas" / "incident.schema.json"
    analysis_schema = ROOT / "schemas" / "analysis.schema.json"

    for path in sorted((ROOT / "samples").glob("incident-*.json")):
        validate_json(path, incident_schema)
        print(f"validated {path.relative_to(ROOT)}")

    validate_json(ROOT / "samples" / "analysis-example.json", analysis_schema)
    print("validated samples/analysis-example.json")

    for path in sorted((ROOT / "workflows").glob("*.json")):
        validate_workflow(path)
        print(f"validated {path.relative_to(ROOT)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
