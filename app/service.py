from datetime import UTC, datetime

from app.llm import request_llm_analysis
from app.models import Incident, IncidentAnalysis
from app.rules import (
    collect_evidence,
    determine_severity,
    fallback_actions,
    fallback_causes,
)
from app.settings import Settings


async def analyze_incident(incident: Incident, settings: Settings) -> IncidentAnalysis:
    severity = determine_severity(incident)
    evidence = collect_evidence(incident)
    llm_analysis = await request_llm_analysis(incident, severity, evidence, settings)

    if llm_analysis is not None:
        summary = llm_analysis.summary
        probable_causes = llm_analysis.probable_causes
        recommended_actions = llm_analysis.recommended_actions
        confidence = llm_analysis.confidence
        source = "llm"
        model = settings.llm_model
    else:
        if incident.status == "recovered":
            summary = f"{incident.service} voltou a responder e está em recuperação."
        else:
            summary = (
                f"{incident.service} apresenta estado {incident.status}; "
                f"severidade {severity} calculada por regras locais."
            )
        probable_causes = fallback_causes(incident)
        recommended_actions = fallback_actions(incident)
        confidence = 0.55
        source = "fallback"
        model = None

    return IncidentAnalysis(
        incident_id=incident.incident_id,
        service=incident.service,
        status=incident.status,
        severity=severity,
        summary=summary,
        evidence=evidence,
        probable_causes=probable_causes,
        recommended_actions=recommended_actions,
        confidence=confidence,
        source=source,
        model=model,
        analyzed_at=datetime.now(UTC),
    )
