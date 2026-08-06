from __future__ import annotations

from datetime import datetime
from typing import Any

from .classificacao import NIVEIS_RISCO


CAMPOS_BASE = (
    "device_id",
    "node_name",
    "timestamp",
    "latitude",
    "longitude",
    "sensor_type",
    "sensor_value",
    "unit",
    "source",
)

CAMPOS_COMPLETOS = CAMPOS_BASE + ("risk_level", "alert_message")


def validar_payload(payload: Any, completo: bool = True) -> list[str]:
    """Retorna uma lista de erros; lista vazia significa payload válido."""
    erros: list[str] = []
    if not isinstance(payload, dict):
        return ["O payload deve ser um objeto JSON."]

    campos = CAMPOS_COMPLETOS if completo else CAMPOS_BASE
    for campo in campos:
        if campo not in payload:
            erros.append(f"Campo obrigatório ausente: {campo}.")

    for campo in ("device_id", "node_name", "sensor_type", "unit", "source"):
        if campo in payload and (not isinstance(payload.get(campo), str) or not payload[campo].strip()):
            erros.append(f"Campo {campo} deve ser texto não vazio.")

    timestamp = payload.get("timestamp")
    if "timestamp" in payload and (not isinstance(timestamp, str) or not _timestamp_iso_valido(timestamp)):
        erros.append("Campo timestamp deve estar em ISO 8601, por exemplo 2026-07-18T22:00:00Z.")

    latitude = payload.get("latitude")
    longitude = payload.get("longitude")
    if "latitude" in payload and (not _numero(latitude) or not -90 <= float(latitude) <= 90):
        erros.append("Campo latitude deve ser numérico e estar entre -90 e 90.")
    if "longitude" in payload and (not _numero(longitude) or not -180 <= float(longitude) <= 180):
        erros.append("Campo longitude deve ser numérico e estar entre -180 e 180.")

    sensor_value = payload.get("sensor_value")
    if "sensor_value" in payload and not _numero(sensor_value):
        erros.append("Campo sensor_value deve ser numérico.")

    if completo:
        risk_level = payload.get("risk_level")
        if "risk_level" in payload and risk_level not in NIVEIS_RISCO:
            erros.append(f"Campo risk_level deve ser um destes valores: {', '.join(NIVEIS_RISCO)}.")
        alert_message = payload.get("alert_message")
        if "alert_message" in payload and (not isinstance(alert_message, str) or not alert_message.strip()):
            erros.append("Campo alert_message deve ser texto não vazio.")

    return erros


def _numero(valor: Any) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _timestamp_iso_valido(valor: str) -> bool:
    try:
        datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True
