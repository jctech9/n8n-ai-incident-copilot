import secrets
from collections.abc import Callable

from fastapi import Depends, FastAPI, Header, HTTPException, status

from app import __version__
from app.models import Incident, IncidentAnalysis
from app.service import analyze_incident
from app.settings import Settings, get_settings


def create_app(settings_factory: Callable[[], Settings] = get_settings) -> FastAPI:
    application = FastAPI(
        title="n8n AI Incident Copilot",
        version=__version__,
        description="Incident analysis with deterministic severity and optional AI enrichment.",
    )

    async def require_incident_token(
        x_incident_token: str | None = Header(default=None),
    ) -> None:
        settings = settings_factory()
        configured = (
            settings.incident_webhook_token.get_secret_value()
            if settings.incident_webhook_token
            else ""
        )
        if configured and (
            not x_incident_token or not secrets.compare_digest(configured, x_incident_token)
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid incident token",
            )

    @application.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @application.get("/ready", tags=["system"])
    async def ready() -> dict[str, bool | str]:
        settings = settings_factory()
        return {
            "status": "ready",
            "llm_enabled": settings.llm_enabled,
        }

    @application.post(
        "/analyze",
        response_model=IncidentAnalysis,
        dependencies=[Depends(require_incident_token)],
        tags=["incidents"],
    )
    async def analyze(incident: Incident) -> IncidentAnalysis:
        return await analyze_incident(incident, settings_factory())

    return application


app = create_app()
