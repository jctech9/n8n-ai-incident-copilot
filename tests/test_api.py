from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings


def build_settings() -> Settings:
    return Settings(
        _env_file=None,
        incident_webhook_token="test-token",
        llm_base_url="",
        llm_model="",
    )


def build_incident(**overrides: object) -> dict[str, object]:
    incident: dict[str, object] = {
        "incident_id": "test-api-001",
        "service": "API de teste",
        "status": "down",
        "monitor_type": "http",
        "target": "https://api.example.com/health",
        "occurred_at": "2026-07-19T14:30:00-03:00",
        "consecutive_failures": 3,
        "response_code": 503,
        "error": "Service Unavailable",
        "tags": ["production"],
    }
    incident.update(overrides)
    return incident


def client() -> TestClient:
    settings = build_settings()
    return TestClient(create_app(lambda: settings))


def test_health_does_not_require_token() -> None:
    response = client().get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze_requires_valid_token() -> None:
    response = client().post("/analyze", json=build_incident())

    assert response.status_code == 401


def test_down_production_incident_is_critical_and_uses_fallback() -> None:
    response = client().post(
        "/analyze",
        json=build_incident(),
        headers={"X-Incident-Token": "test-token"},
    )

    assert response.status_code == 200
    analysis = response.json()
    assert analysis["severity"] == "critical"
    assert analysis["source"] == "fallback"
    assert analysis["model"] is None
    assert any("503" in evidence for evidence in analysis["evidence"])


def test_recovery_is_informational() -> None:
    response = client().post(
        "/analyze",
        json=build_incident(
            status="recovered",
            consecutive_failures=0,
            response_code=200,
        ),
        headers={"X-Incident-Token": "test-token"},
    )

    assert response.status_code == 200
    assert response.json()["severity"] == "info"


def test_tls_expiring_in_five_days_is_high() -> None:
    response = client().post(
        "/analyze",
        json=build_incident(
            status="degraded",
            monitor_type="tls",
            consecutive_failures=1,
            response_code=None,
            tls_days_remaining=5,
            tags=[],
        ),
        headers={"X-Incident-Token": "test-token"},
    )

    assert response.status_code == 200
    assert response.json()["severity"] == "high"


def test_unknown_fields_are_rejected() -> None:
    response = client().post(
        "/analyze",
        json=build_incident(unexpected="value"),
        headers={"X-Incident-Token": "test-token"},
    )

    assert response.status_code == 422
