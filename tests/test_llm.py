import asyncio
from datetime import UTC, datetime
from typing import Any

from app.llm import request_llm_analysis
from app.models import Incident
from app.settings import Settings


class FakeResponse:
    def __init__(self, content: str) -> None:
        self.content = content

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict[str, Any]:
        return {"choices": [{"message": {"content": self.content}}]}


class FakeAsyncClient:
    def __init__(self, content: str, **_: Any) -> None:
        self.response = FakeResponse(content)
        self.last_request: dict[str, Any] | None = None

    async def __aenter__(self) -> "FakeAsyncClient":
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    async def post(self, url: str, **kwargs: Any) -> FakeResponse:
        self.last_request = {"url": url, **kwargs}
        return self.response


def incident() -> Incident:
    return Incident(
        incident_id="llm-001",
        service="API",
        status="down",
        monitor_type="http",
        target="https://api.example.com/health",
        occurred_at=datetime.now(UTC),
        consecutive_failures=3,
        response_code=503,
    )


def settings() -> Settings:
    return Settings(
        _env_file=None,
        llm_base_url="https://llm.example/v1",
        llm_api_key="secret-for-test",
        llm_model="test-model",
    )


def test_valid_llm_response_is_accepted(monkeypatch: Any) -> None:
    content = (
        '{"summary":"Falha provável na origem.",'
        '"probable_causes":["Aplicação indisponível."],'
        '"recommended_actions":["Revisar os logs."],"confidence":0.75}'
    )
    fake_client = FakeAsyncClient(content)
    monkeypatch.setattr(
        "app.llm.httpx.AsyncClient",
        lambda **kwargs: fake_client,
    )

    result = asyncio.run(
        request_llm_analysis(
            incident(),
            "critical",
            ["Código HTTP observado: 503."],
            settings(),
        )
    )

    assert result is not None
    assert result.confidence == 0.75
    assert fake_client.last_request is not None
    assert fake_client.last_request["url"] == "https://llm.example/v1/chat/completions"
    assert fake_client.last_request["headers"]["Authorization"] == "Bearer secret-for-test"


def test_invalid_llm_response_uses_fallback_signal(monkeypatch: Any) -> None:
    fake_client = FakeAsyncClient("not-json")
    monkeypatch.setattr(
        "app.llm.httpx.AsyncClient",
        lambda **kwargs: fake_client,
    )

    result = asyncio.run(
        request_llm_analysis(
            incident(),
            "critical",
            ["Código HTTP observado: 503."],
            settings(),
        )
    )

    assert result is None
