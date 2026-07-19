from datetime import UTC, datetime

from app.models import Incident
from app.rules import collect_evidence, determine_severity, safe_text


def make_incident(**overrides: object) -> Incident:
    values: dict[str, object] = {
        "incident_id": "rules-001",
        "service": "Serviço",
        "status": "down",
        "monitor_type": "dns",
        "target": "example.com",
        "occurred_at": datetime.now(UTC),
        "consecutive_failures": 1,
    }
    values.update(overrides)
    return Incident.model_validate(values)


def test_single_non_production_failure_is_high() -> None:
    assert determine_severity(make_incident()) == "high"


def test_three_failures_are_critical() -> None:
    assert determine_severity(make_incident(consecutive_failures=3)) == "critical"


def test_expired_certificate_is_critical() -> None:
    incident = make_incident(
        monitor_type="tls",
        status="degraded",
        tls_days_remaining=-1,
    )
    assert determine_severity(incident) == "critical"


def test_control_characters_are_removed_from_evidence() -> None:
    incident = make_incident(error="timeout\x00\x07 from upstream")
    evidence = collect_evidence(incident)

    assert all("\x00" not in item and "\x07" not in item for item in evidence)
    assert safe_text("a\x00b") == "a b"
