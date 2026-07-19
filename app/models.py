from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

IncidentStatus = Literal["down", "degraded", "recovered"]
MonitorType = Literal["http", "keyword", "json", "tcp", "dns", "tls", "other"]
Severity = Literal["info", "low", "medium", "high", "critical"]
AnalysisSource = Literal["fallback", "llm"]


class Incident(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    incident_id: str = Field(min_length=3, max_length=120, pattern=r"^[A-Za-z0-9._:-]+$")
    service: str = Field(min_length=1, max_length=160)
    status: IncidentStatus
    monitor_type: MonitorType
    target: str = Field(min_length=1, max_length=500)
    occurred_at: datetime
    consecutive_failures: int = Field(default=1, ge=0, le=1000)
    response_code: int | None = Field(default=None, ge=100, le=599)
    latency_ms: float | None = Field(default=None, ge=0, le=3_600_000)
    error: str | None = Field(default=None, max_length=2000)
    tls_days_remaining: int | None = Field(default=None, ge=-3650, le=3650)
    tags: list[str] = Field(default_factory=list, max_length=20)
    metadata: dict[str, str | int | float | bool | None] = Field(default_factory=dict)

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, value: list[str]) -> list[str]:
        normalized = []
        for tag in value:
            clean = tag.strip().lower()
            if not clean or len(clean) > 60:
                raise ValueError("tags must contain between 1 and 60 characters")
            if clean not in normalized:
                normalized.append(clean)
        return normalized


class LLMAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    summary: str = Field(min_length=1, max_length=800)
    probable_causes: list[str] = Field(min_length=1, max_length=5)
    recommended_actions: list[str] = Field(min_length=1, max_length=7)
    confidence: float = Field(ge=0, le=1)

    @field_validator("probable_causes", "recommended_actions")
    @classmethod
    def validate_list_items(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value]
        if any(not item or len(item) > 500 for item in cleaned):
            raise ValueError("list items must contain between 1 and 500 characters")
        return cleaned


class IncidentAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    incident_id: str
    service: str
    status: IncidentStatus
    severity: Severity
    summary: str
    evidence: list[str]
    probable_causes: list[str]
    recommended_actions: list[str]
    confidence: float = Field(ge=0, le=1)
    source: AnalysisSource
    model: str | None = None
    analyzed_at: datetime
