from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import csv
import io
import sys
from typing import Any

from .data_loader import load_json, load_jsonl, load_text_if_exists
from .settings import INTEGRACAO_OUTPUTS, INTEGRACAO_SRC, URBAN_FLOOD_OUTPUTS


if str(INTEGRACAO_SRC) not in sys.path:
    sys.path.insert(0, str(INTEGRACAO_SRC))

from techguard_alertas.classificacao import (  # noqa: E402
    PESO_RISCO,
    ROTULOS_RISCO,
    classificar_risco,
    risco_maximo,
)
from techguard_alertas.pipeline import processar_payloads  # noqa: E402


RISK_LEVELS = ("safe", "attention", "alert", "critical")

RISK_COLORS = {
    "safe": "#1f7a4d",
    "attention": "#a16207",
    "alert": "#c2410c",
    "critical": "#b91c1c",
}


def build_state() -> dict[str, Any]:
    dataset = load_json("municipios.json")
    raw_sensor_payloads = load_jsonl("leituras_sensores.jsonl")
    processed_payloads, sensor_errors = processar_payloads(raw_sensor_payloads)

    municipalities = [
        _build_municipality_state(municipality, processed_payloads, sensor_errors)
        for municipality in dataset["municipalities"]
    ]
    global_risk = risco_maximo([municipality["risk_level"] for municipality in municipalities])

    return {
        "generated_at": dataset["generated_at"],
        "mode": dataset["mode"],
        "sources": dataset["sources"],
        "summary": {
            "municipalities_total": len(municipalities),
            "active_alerts": sum(1 for item in municipalities if item["risk_level"] in ("attention", "alert", "critical")),
            "critical_alerts": sum(1 for item in municipalities if item["risk_level"] == "critical"),
            "global_risk": global_risk,
            "global_risk_label": ROTULOS_RISCO[global_risk],
            "processed_readings": len(processed_payloads),
            "sensor_errors": len(sensor_errors),
        },
        "data_status": {
            "is_realtime": False,
            "label": "Dados demonstrativos",
            "description": "Sensores simulados em JSONL local e bases oficiais representadas por cache local; sem ingestão em tempo real.",
            "map_label": "Sentinel-2 limpo recente",
            "map_description": "O mapa operacional busca cenas Sentinel-2 L2A recentes, estima nuvem local no recorte municipal e calcula RGB/NDVI/NDWI/MNDWI/NDBI com bandas multiespectrais reais.",
            "spectral_index_description": "Índices calculados com bandas reais Sentinel-2 L2A. Não é tempo real: a aplicação prioriza uma cena recente com menor nuvem local e mostra a data usada.",
        },
        "municipalities": municipalities,
        "evidence": build_evidence_index(),
    }


def get_municipality(slug: str) -> dict[str, Any] | None:
    for municipality in build_state()["municipalities"]:
        if municipality["slug"] == slug:
            return municipality
    return None


def build_evidence_index() -> dict[str, Any]:
    integration_summary = _load_json_file(INTEGRACAO_OUTPUTS / "resumo_execucao.json")
    metrics_csv = load_text_if_exists(URBAN_FLOOD_OUTPUTS / "metricas.csv")
    nowcasting_metrics = _parse_csv(metrics_csv) if metrics_csv else []

    return {
        "integration_outputs": {
            "summary": integration_summary,
            "jsonl": str(INTEGRACAO_OUTPUTS / "alertas_processados.jsonl"),
            "csv": str(INTEGRACAO_OUTPUTS / "alertas_processados.csv"),
            "log": str(INTEGRACAO_OUTPUTS / "execucao.log"),
        },
        "nowcasting_metrics": nowcasting_metrics,
        "spectral_source": {
            "provider": "Element84 Earth Search",
            "collection": "sentinel-2-l2a",
            "sensor": "Sentinel-2 MSI",
            "is_realtime": False,
            "selection": "Cena recente com menor nuvem local no recorte do município, usando SCL quando disponível.",
        },
        "spectral_indices": [
            {
                "id": "rgb",
                "label": "Satélite",
                "short_label": "RGB",
                "formula": "RGB visual",
                "required_bands": ["Red", "Green", "Blue"],
                "is_true_index": True,
                "note": "Composição visual calculada com bandas Sentinel-2 B04, B03 e B02.",
            },
            {
                "id": "ndvi",
                "label": "NDVI",
                "short_label": "NDVI",
                "formula": "(NIR - Red) / (NIR + Red)",
                "required_bands": ["NIR", "Red"],
                "is_true_index": True,
                "note": "Vigor de vegetação calculado com B08 e B04.",
            },
            {
                "id": "ndwi",
                "label": "NDWI",
                "short_label": "NDWI",
                "formula": "(Green - NIR) / (Green + NIR)",
                "required_bands": ["Green", "NIR"],
                "is_true_index": True,
                "note": "Água superficial calculada com B03 e B08.",
            },
            {
                "id": "mndwi",
                "label": "MNDWI",
                "short_label": "MNDWI",
                "formula": "(Green - SWIR) / (Green + SWIR)",
                "required_bands": ["Green", "SWIR"],
                "is_true_index": True,
                "note": "Água em área urbanizada calculada com B03 e B11.",
            },
            {
                "id": "ndbi",
                "label": "NDBI",
                "short_label": "NDBI",
                "formula": "(SWIR - NIR) / (SWIR + NIR)",
                "required_bands": ["SWIR", "NIR"],
                "is_true_index": True,
                "note": "Superfície construída calculada com B11 e B08.",
            },
        ],
    }


def _build_municipality_state(
    municipality: dict[str, Any],
    processed_payloads: list[dict[str, Any]],
    sensor_errors: list[dict[str, Any]],
) -> dict[str, Any]:
    item = deepcopy(municipality)
    slug = item["slug"]
    item["official_cache"].pop("hand", None)
    sensor_payloads = [
        payload
        for payload in processed_payloads
        if payload.get("municipality_slug") == slug
        or payload.get("device_id") == item["monitoring_point"]["device_id"]
    ]
    external_evidence = _build_external_evidence(item)
    sensor_evidence = _build_sensor_evidence(sensor_payloads)
    all_evidence = sensor_evidence + external_evidence
    risk = risco_maximo([evidence["risk_level"] for evidence in all_evidence])
    effective_at = _parse_datetime(item["scenario"]["effective_at"])
    horizon_minutes = int(item["scenario"]["horizon_minutes"])
    expires_at = effective_at + timedelta(minutes=horizon_minutes)

    item["sensors"] = sensor_payloads
    item["sensor_errors"] = [
        error for error in sensor_errors if error.get("payload", {}).get("municipality_slug") == slug
    ]
    item["evidence"] = all_evidence
    item["risk_level"] = risk
    item["risk_label"] = ROTULOS_RISCO[risk]
    item["risk_color"] = RISK_COLORS[risk]
    item["kpis"] = _build_kpis(item, sensor_payloads, all_evidence)
    item["alert"] = _build_alert(item, risk, all_evidence, effective_at, expires_at)
    item["pipeline_steps"] = _build_pipeline_steps(item, sensor_payloads, all_evidence)
    return item


def _build_sensor_evidence(sensor_payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    evidence = []
    for payload in sensor_payloads:
        risk = str(payload["risk_level"])
        evidence.append(
            {
                "source_id": "sensores",
                "source_name": "Sensores LoRa/Meshtastic",
                "label": _sensor_label(payload),
                "value": f"{_format_number(payload['sensor_value'])} {payload['unit']}",
                "risk_level": risk,
                "risk_label": ROTULOS_RISCO[risk],
                "detail": payload["alert_message"],
                "timestamp": payload["timestamp"],
                "quality": "validado",
                "origin_type": "simulated",
                "origin_label": "Simulado",
                "origin_detail": "Leitura gerada em JSONL local para demonstração software-only.",
            }
        )
    return evidence


def _build_external_evidence(municipality: dict[str, Any]) -> list[dict[str, Any]]:
    cache = municipality["official_cache"]
    evidence = []

    cemaden = cache["cemaden"]
    cemaden_risk = classificar_risco("chuva_acumulada", float(cemaden["rain_1h_mm"]))
    evidence.append(
        _evidence(
            "cemaden",
            "CEMADEN",
            "Chuva observada em 1 hora",
            f"{_format_number(cemaden['rain_1h_mm'])} mm",
            cemaden_risk,
            f"Acumulado de 24 horas: {_format_number(cemaden['rain_24h_mm'])} mm na estação {cemaden['station_name']}.",
            cemaden["observed_at"],
            "Base oficial em cache",
            "Amostra local modelada a partir da fonte oficial; não consultada em tempo real.",
        )
    )

    ana = cache["ana"]
    ana_risk = _threshold_risk(float(ana["river_level_m"]), ana["thresholds_m"])
    evidence.append(
        _evidence(
            "ana",
            "ANA/HidroWeb",
            f"Nível do {ana['river_name']}",
            f"{_format_number(ana['river_level_m'])} m",
            ana_risk,
            f"Tendência {ana['trend']} com referência na estação {ana['station_name']}.",
            ana["observed_at"],
            "Base oficial em cache",
            "Amostra local modelada a partir da fonte oficial; não consultada em tempo real.",
        )
    )

    ibge = cache["ibge"]
    evidence.append(
        _evidence(
            "ibge",
            "IBGE",
            "Recorte municipal",
            ibge["municipality_code"],
            "safe",
            f"Alerta associado à malha municipal de {municipality['name']} ({ibge['municipality_code']}).",
            municipality["scenario"]["effective_at"],
            "Base oficial em cache",
            "Recorte municipal armazenado localmente para a POC.",
        )
    )

    sgb = cache["sgb"]
    sgb_risk = _susceptibility_risk(sgb["dominant_class"])
    evidence.append(
        _evidence(
            "sgb",
            "SGB/CPRM",
            "Suscetibilidade oficial",
            sgb["dominant_class"],
            sgb_risk,
            sgb["technical_note"],
            municipality["scenario"]["effective_at"],
            "Base oficial em cache",
            "Classe de suscetibilidade armazenada localmente para a POC.",
        )
    )

    mapbiomas = cache["mapbiomas"]
    mapbiomas_risk = _urbanization_risk(float(mapbiomas["urban_area_percent"]))
    evidence.append(
        _evidence(
            "mapbiomas",
            "MapBiomas",
            "Uso e cobertura do solo",
            f"{_format_number(mapbiomas['urban_area_percent'])}% área urbanizada",
            mapbiomas_risk,
            f"Vegetação: {_format_number(mapbiomas['vegetation_percent'])}%. Água: {_format_number(mapbiomas['water_percent'])}%.",
            mapbiomas["reference_year"],
            "Base oficial em cache",
            "Uso e cobertura do solo armazenados localmente para a POC.",
        )
    )

    nowcasting = cache["nowcasting"]
    nowcasting_risk = _threshold_risk(float(nowcasting["max_depth_m"]), {"attention": 0.05, "alert": 0.12, "critical": 0.25})
    evidence.append(
        _evidence(
            "nowcasting",
            "U-RNN simplificado",
            "Profundidade prevista",
            f"{_format_number(nowcasting['max_depth_m'])} m",
            nowcasting_risk,
            f"Horizonte de {nowcasting['horizon_minutes']} min com confiança operacional de {_format_number(nowcasting['confidence_percent'])}%.",
            nowcasting["generated_at"],
            "Modelo demonstrativo",
            "Saída local do nowcasting simplificado; não é previsão operacional em tempo real.",
        )
    )

    return evidence


def _build_kpis(municipality: dict[str, Any], sensors: list[dict[str, Any]], evidence: list[dict[str, Any]]) -> dict[str, Any]:
    cache = municipality["official_cache"]
    battery_values = [float(payload["battery_percent"]) for payload in sensors if "battery_percent" in payload]
    rssi_values = [float(payload["rssi_dbm"]) for payload in sensors if "rssi_dbm" in payload]
    snr_values = [float(payload["snr_db"]) for payload in sensors if "snr_db" in payload]

    return {
        "risk_label": municipality["risk_label"],
        "active_alerts": 0 if municipality["risk_level"] == "safe" else 1,
        "rain_1h_mm": cache["cemaden"]["rain_1h_mm"],
        "rain_24h_mm": cache["cemaden"]["rain_24h_mm"],
        "river_level_m": cache["ana"]["river_level_m"],
        "online_sensors": len(sensors),
        "battery_avg_percent": _average(battery_values),
        "rssi_avg_dbm": _average(rssi_values),
        "snr_avg_db": _average(snr_values),
        "sources_total": len({item["source_id"] for item in evidence}),
        "horizon_minutes": municipality["scenario"]["horizon_minutes"],
    }


def _build_alert(
    municipality: dict[str, Any],
    risk_level: str,
    evidence: list[dict[str, Any]],
    effective_at: datetime,
    expires_at: datetime,
) -> dict[str, Any]:
    scenario = municipality["scenario"]
    risk_label = ROTULOS_RISCO[risk_level]
    main_reasons = [
        item for item in evidence if PESO_RISCO[item["risk_level"]] >= max(PESO_RISCO[risk_level] - 1, 1)
    ][:3]
    reason_text = "; ".join(f"{item['source_name']}: {item['label']} ({item['value']})" for item in main_reasons)
    if not reason_text:
        reason_text = "sem anomalia operacional relevante nas fontes monitoradas"

    headline = f"{risk_label}: risco de enchente em {municipality['name']}"
    description = (
        f"O sistema TechGuard Municipal identificou risco {risk_label.lower()} em "
        f"{scenario['area_label']}. Evidências principais: {reason_text}."
    )
    instruction = scenario["instruction_by_risk"].get(risk_level, scenario["instruction_by_risk"]["safe"])
    mobile_message = (
        f"{risk_label} em {municipality['name']} - {scenario['area_label']}. "
        f"Horizonte: {scenario['horizon_minutes']} min. {instruction}"
    )

    return {
        "identifier": f"TG-{municipality['slug'].upper()}-{effective_at.strftime('%Y%m%d%H%M')}",
        "event": "Possível enchente urbana",
        "severity": _cap_severity(risk_level),
        "urgency": "Immediate" if risk_level == "critical" else "Expected",
        "certainty": "Likely" if risk_level in ("alert", "critical") else "Possible",
        "risk_level": risk_level,
        "risk_label": risk_label,
        "area": scenario["area_label"],
        "headline": headline,
        "description": description,
        "instruction": instruction,
        "effective": effective_at.isoformat(),
        "expires": expires_at.isoformat(),
        "horizon_minutes": scenario["horizon_minutes"],
        "mobile_message": mobile_message,
    }


def _build_pipeline_steps(
    municipality: dict[str, Any],
    sensors: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
) -> list[dict[str, str]]:
    source_names = _evidence_source_names(evidence)
    return [
        {
            "title": "Entrada",
            "description": f"{len(sensors)} leitura(s) ambientais recebidas para {municipality['monitoring_point']['name']}.",
        },
        {
            "title": "Validação",
            "description": "Payloads JSON verificados com campos obrigatórios, coordenadas, horário ISO 8601 e valores numéricos.",
        },
        {
            "title": "Enriquecimento",
            "description": f"{len(source_names)} fontes combinadas: {_format_list_pt_br(source_names)}.",
        },
        {
            "title": "Classificação",
            "description": f"Risco final definido como {municipality['risk_label']} por agregação conservadora das evidências.",
        },
        {
            "title": "Alerta",
            "description": "Mensagem CAP-inspired gerada para painel municipal e interface mobile simulada.",
        },
    ]


def _evidence_source_names(evidence: list[dict[str, Any]]) -> list[str]:
    seen = set()
    names = []
    for item in evidence:
        source_id = item["source_id"]
        if source_id in seen:
            continue
        seen.add(source_id)
        names.append(item["source_name"])
    return names


def _format_list_pt_br(values: list[str]) -> str:
    if len(values) <= 1:
        return "".join(values)
    return f"{', '.join(values[:-1])} e {values[-1]}"


def _evidence(
    source_id: str,
    source_name: str,
    label: str,
    value: str,
    risk_level: str,
    detail: str,
    timestamp: str,
    origin_label: str,
    origin_detail: str,
) -> dict[str, str]:
    return {
        "source_id": source_id,
        "source_name": source_name,
        "label": label,
        "value": value,
        "risk_level": risk_level,
        "risk_label": ROTULOS_RISCO[risk_level],
        "detail": detail,
        "timestamp": timestamp,
        "quality": "cache local demonstrativo",
        "origin_type": "cached_official" if "Base oficial" in origin_label else "derived_model",
        "origin_label": origin_label,
        "origin_detail": origin_detail,
    }


def _threshold_risk(value: float, thresholds: dict[str, float]) -> str:
    if value >= float(thresholds["critical"]):
        return "critical"
    if value >= float(thresholds["alert"]):
        return "alert"
    if value >= float(thresholds["attention"]):
        return "attention"
    return "safe"


def _susceptibility_risk(value: str) -> str:
    normalized = value.strip().lower()
    if "muito alta" in normalized or "crítica" in normalized or "critica" in normalized:
        return "critical"
    if "alta" in normalized:
        return "alert"
    if "média" in normalized or "media" in normalized:
        return "attention"
    return "safe"


def _urbanization_risk(value: float) -> str:
    if value >= 75:
        return "critical"
    if value >= 55:
        return "alert"
    if value >= 35:
        return "attention"
    return "safe"


def _cap_severity(risk_level: str) -> str:
    return {
        "safe": "Minor",
        "attention": "Moderate",
        "alert": "Severe",
        "critical": "Extreme",
    }[risk_level]


def _sensor_label(payload: dict[str, Any]) -> str:
    labels = {
        "nivel_agua": "Nível de água",
        "chuva_acumulada": "Chuva acumulada",
        "taxa_subida": "Taxa de subida",
        "umidade_solo": "Umidade do solo",
    }
    return labels.get(str(payload["sensor_type"]), str(payload["sensor_type"]).replace("_", " ").title())


def _format_number(value: Any) -> str:
    if isinstance(value, float):
        text = f"{value:.1f}"
    else:
        try:
            text = f"{float(value):.1f}"
        except (TypeError, ValueError):
            return str(value)
    text = text.replace(".0", "")
    return text.replace(".", ",")


def _average(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 1)


def _parse_datetime(value: str) -> datetime:
    if value.endswith("Z"):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _load_json_file(path: Any) -> dict[str, Any] | None:
    if not path.exists():
        return None
    import json

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    return data if isinstance(data, dict) else None


def _parse_csv(content: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(content))
    return list(reader)
