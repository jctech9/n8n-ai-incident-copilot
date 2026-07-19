import re

from app.models import Incident, Severity

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def safe_text(value: str, max_chars: int = 500) -> str:
    """Remove control characters and bound text copied into prompts or responses."""
    return _CONTROL_CHARACTERS.sub(" ", value).strip()[:max_chars]


def determine_severity(incident: Incident) -> Severity:
    """Calculate severity without using a language model."""
    if incident.status == "recovered":
        return "info"

    if incident.tls_days_remaining is not None:
        if incident.tls_days_remaining <= 0:
            return "critical"
        if incident.tls_days_remaining <= 7:
            return "high"
        if incident.tls_days_remaining <= 30:
            return "medium"

    if incident.status == "degraded":
        return "high" if "production" in incident.tags else "medium"

    if incident.consecutive_failures >= 3 or "production" in incident.tags:
        return "critical"

    return "high"


def collect_evidence(incident: Incident) -> list[str]:
    evidence = [f"Monitor {incident.monitor_type} reportou estado {incident.status}."]

    if incident.response_code is not None:
        evidence.append(f"Código HTTP observado: {incident.response_code}.")
    if incident.latency_ms is not None:
        evidence.append(f"Latência observada: {incident.latency_ms:.0f} ms.")
    if incident.consecutive_failures:
        evidence.append(f"Falhas consecutivas: {incident.consecutive_failures}.")
    if incident.tls_days_remaining is not None:
        evidence.append(f"Dias restantes do certificado TLS: {incident.tls_days_remaining}.")
    if incident.error:
        evidence.append(f"Erro reportado: {safe_text(incident.error)}")

    return evidence


def fallback_causes(incident: Incident) -> list[str]:
    if incident.status == "recovered":
        return ["O serviço voltou a responder; a causa raiz ainda precisa ser confirmada."]
    if incident.monitor_type == "dns":
        return [
            "Falha de resolução DNS ou indisponibilidade do resolvedor.",
            "Registro ausente, incorreto ou ainda em propagação.",
        ]
    if incident.monitor_type == "tls":
        return [
            "Certificado expirado, próximo do vencimento ou cadeia TLS inválida.",
            "Configuração incorreta do certificado no proxy ou servidor de origem.",
        ]
    if incident.response_code is not None and incident.response_code >= 500:
        return [
            "Erro interno ou indisponibilidade temporária da aplicação de origem.",
            "Dependência, banco de dados ou serviço upstream indisponível.",
        ]
    if incident.monitor_type == "tcp":
        return [
            "Porta fechada, processo parado ou bloqueio de rede/firewall.",
            "Host indisponível ou rota de rede interrompida.",
        ]
    return [
        "Falha transitória de rede ou indisponibilidade do serviço monitorado.",
        "Configuração ou dependência externa precisa ser verificada.",
    ]


def fallback_actions(incident: Incident) -> list[str]:
    if incident.status == "recovered":
        return [
            "Confirmar a estabilidade com novas verificações.",
            "Registrar a duração e revisar logs do intervalo do incidente.",
        ]

    actions = [
        "Repetir a verificação a partir de outra origem de rede.",
        "Revisar logs do serviço no horário do incidente.",
    ]
    if incident.monitor_type in {"http", "json", "keyword"}:
        actions.append("Verificar aplicação, proxy reverso e dependências upstream.")
    elif incident.monitor_type == "dns":
        actions.append("Consultar registros em resolvedores autoritativos e públicos.")
    elif incident.monitor_type == "tls":
        actions.append("Validar validade, hostname e cadeia completa do certificado.")
    elif incident.monitor_type == "tcp":
        actions.append("Verificar processo, porta, firewall e rota até o host.")
    actions.append("Escalar para uma pessoa responsável antes de qualquer correção automática.")
    return actions
