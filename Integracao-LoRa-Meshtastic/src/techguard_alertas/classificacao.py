from __future__ import annotations

from typing import Any


NIVEIS_RISCO = ("safe", "attention", "alert", "critical")

ROTULOS_RISCO = {
    "safe": "Seguro",
    "attention": "Atenção",
    "alert": "Alerta",
    "critical": "Crítico",
}

PESO_RISCO = {
    "safe": 0,
    "attention": 1,
    "alert": 2,
    "critical": 3,
}

LIMIARES = {
    "nivel_agua": (60.0, 100.0, 150.0),
    "chuva_acumulada": (10.0, 30.0, 50.0),
    "taxa_subida": (2.0, 5.0, 10.0),
    "umidade_solo": (55.0, 75.0, 90.0),
}

DESCRICAO_SENSOR = {
    "nivel_agua": "nível de água",
    "chuva_acumulada": "chuva acumulada",
    "taxa_subida": "taxa de subida",
    "umidade_solo": "umidade do solo",
}


def classificar_risco(sensor_type: str, sensor_value: float) -> str:
    """Classifica risco por limiares simples e auditáveis."""
    chave = normalizar_tipo_sensor(sensor_type)
    limiares = LIMIARES.get(chave)
    if limiares is None:
        return "attention"

    baixo, medio, alto = limiares
    if sensor_value >= alto:
        return "critical"
    if sensor_value >= medio:
        return "alert"
    if sensor_value >= baixo:
        return "attention"
    return "safe"


def normalizar_tipo_sensor(sensor_type: str) -> str:
    return sensor_type.strip().lower().replace("-", "_").replace(" ", "_")


def risco_maximo(niveis: list[str]) -> str:
    if not niveis:
        return "safe"
    return max(niveis, key=lambda nivel: PESO_RISCO.get(nivel, -1))


def gerar_mensagem_alerta(payload: dict[str, Any], risk_level: str) -> str:
    node_name = str(payload.get("node_name") or payload.get("device_id") or "nó remoto")
    sensor_type = normalizar_tipo_sensor(str(payload.get("sensor_type", "sensor")))
    sensor_nome = DESCRICAO_SENSOR.get(sensor_type, sensor_type.replace("_", " "))
    valor = payload.get("sensor_value", 0)
    unidade = payload.get("unit", "")
    leitura = f"{formatar_valor(valor)} {unidade}".strip()

    if risk_level == "critical":
        return f"Crítico: {sensor_nome} em {leitura} no ponto {node_name}. Evite a área e acione resposta."
    if risk_level == "alert":
        return f"Alerta: {sensor_nome} em {leitura} no ponto {node_name}. Risco de alagamento."
    if risk_level == "attention":
        return f"Atenção: {sensor_nome} em {leitura} no ponto {node_name}. Manter monitoramento."
    return f"Seguro: {sensor_nome} em {leitura} no ponto {node_name}. Situação normal."


def formatar_valor(valor: Any) -> str:
    if isinstance(valor, float):
        return f"{valor:.1f}".replace(".0", "")
    return str(valor)

