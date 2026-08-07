from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import csv
import io
import sys
from typing import Any

from .data_loader import load_json, load_jsonl, load_text_if_exists
from .nowcasting import NowcastUnavailable, model_status, public_view, run_nowcast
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
    nowcasting_status = model_status()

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
        "nowcasting_status": nowcasting_status,
        "data_status": {
            "is_realtime": False,
            "label": "Dados demonstrativos",
            "description": "Sensores simulados em JSONL local e bases oficiais representadas por cache local; sem ingestão em tempo real.",
            "nowcasting_label": "Mini U-RNN executado no servidor",
            "nowcasting_description": (
                "A camada de nowcasting não é um valor em cache: o Mini U-RNN (ConvGRU) é carregado em "
                "PyTorch e executado em CPU a cada requisição, forçado pela chuva observada de cada "
                "município. O modelo foi treinado no UrbanFlood24 e não é uma modelagem hidráulica "
                "calibrada para os municípios de Santa Catarina."
            ),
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
        "nowcasting_model": _nowcasting_model_index(),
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
    # As leituras precisam estar disponíveis antes do nowcasting: a chuva do sensor entra
    # no forçamento do modelo.
    item["sensors"] = sensor_payloads
    nowcast = _resolve_nowcast(item)
    item["nowcasting"] = nowcast

    external_evidence = _build_external_evidence(item, nowcast)
    sensor_evidence = _build_sensor_evidence(sensor_payloads)
    all_evidence = sensor_evidence + external_evidence
    risk = risco_maximo([evidence["risk_level"] for evidence in all_evidence])
    effective_at = _parse_datetime(item["scenario"]["effective_at"])
    horizon_minutes = int(item["scenario"]["horizon_minutes"])
    expires_at = effective_at + timedelta(minutes=horizon_minutes)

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


def _nowcasting_model_index() -> dict[str, Any]:
    """Material de auditoria do modelo: pesos, treino, métricas e limitações declaradas."""
    status = model_status()
    status["risk_thresholds_m"] = {"attention": 0.05, "alert": 0.12, "critical": 0.25}
    status["threshold_rationale"] = (
        "Faixas de lâmina d'água usuais em inundação urbana: 0,05 m marca o início do alagamento, "
        "0,12 m já oferece risco a pedestres e 0,25 m compromete a circulação de veículos."
    )
    status["limitations"] = [
        "Treinado no UrbanFlood24, uma bacia urbana de escala sub-quilométrica, e aplicado a recortes "
        "municipais de alguns quilômetros em Santa Catarina.",
        "Apenas Blumenau possui DEM e HAND próprios no repositório; Joinville e Florianópolis usam a "
        "bacia location1 como catchment proxy.",
        "A profundidade descreve a resposta de um catchment urbano à chuva observada no município, não "
        "uma modelagem hidráulica calibrada para aquele município.",
        "A confiança exibida é um índice operacional heurístico e auditável, não uma probabilidade calibrada.",
    ]
    return status


def _resolve_nowcast(municipality: dict[str, Any]) -> dict[str, Any]:
    """Executa o Mini U-RNN para o município ou declara o uso do valor de contingência.

    O caminho de contingência existe para que a POC ainda abra em máquinas sem PyTorch. Ele
    nunca é apresentado como saída de modelo: `is_live_model` fica `False` e a interface
    rotula a origem de forma explícita.
    """
    try:
        return public_view(run_nowcast(municipality))
    except NowcastUnavailable as exc:
        fallback = deepcopy(municipality["official_cache"].get("nowcasting_fallback", {}))
        return {
            "is_live_model": False,
            "unavailable_reason": str(exc),
            "horizon_minutes": fallback.get("horizon_minutes", municipality["scenario"]["horizon_minutes"]),
            "max_depth_m": fallback.get("max_depth_m", 0.0),
            "confidence_percent": fallback.get("confidence_percent", 0.0),
            "generated_at": fallback.get("generated_at"),
            "fallback": fallback,
        }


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


def _build_external_evidence(municipality: dict[str, Any], nowcast: dict[str, Any]) -> list[dict[str, Any]]:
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

    evidence.append(_build_nowcasting_evidence(municipality, nowcast))

    return evidence


def _build_nowcasting_evidence(municipality: dict[str, Any], nowcast: dict[str, Any]) -> dict[str, str]:
    """Evidência de nowcasting, com origem distinta para modelo vivo e contingência.

    Os limiares de profundidade não mudaram com a entrada do modelo: 0,05 m, 0,12 m e
    0,25 m continuam sendo as faixas de lâmina d'água que separam atenção, alerta e
    crítico. O que mudou foi a origem do número.
    """
    depth = float(nowcast["max_depth_m"])
    risk = _threshold_risk(depth, {"attention": 0.05, "alert": 0.12, "critical": 0.25})
    timestamp = nowcast.get("generated_at") or municipality["scenario"]["effective_at"]

    if not nowcast.get("is_live_model"):
        return _evidence(
            "nowcasting",
            "Nowcasting (contingência)",
            "Profundidade prevista",
            f"{_format_depth(depth)} m",
            risk,
            f"Modelo indisponível neste ambiente: {nowcast.get('unavailable_reason', 'motivo não informado')}",
            timestamp,
            "Valor de contingência",
            "O Mini U-RNN não pôde ser executado; este valor vem do arquivo local de contingência e não é saída de modelo.",
        )

    model = nowcast["model"]
    static_maps = nowcast["static_maps"]
    forcing = nowcast["forcing"]
    item = _evidence(
        "nowcasting",
        "Nowcasting U-RNN (ConvGRU)",
        "Profundidade prevista",
        f"{_format_depth(depth)} m",
        risk,
        (
            f"{model['rollout_steps']} passos de {forcing['step_minutes']} min forçados por "
            f"{_format_number(forcing['total_rain_mm'])} mm de chuva, em {_format_number(model['inference_ms'])} ms. "
            f"Área alagada: {_format_number(nowcast['flooded_area_percent'])}%. "
            f"Mapas: {static_maps['origin_label'].lower()}."
        ),
        timestamp,
        "Modelo executado no servidor",
        (
            f"Rede recorrente convolucional com {model['parameters']} parâmetros, treinada no UrbanFlood24 "
            f"e executada ao vivo em CPU a cada requisição. Não é uma modelagem hidráulica calibrada para o município."
        ),
    )
    item["origin_type"] = "live_model"
    item["quality"] = "inferência ao vivo"
    return item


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
    nowcast = municipality["nowcasting"]
    if nowcast.get("is_live_model"):
        model = nowcast["model"]
        nowcasting_description = (
            f"{model['name']} carregado em PyTorch e executado em CPU: {model['rollout_steps']} passos "
            f"de {nowcast['forcing']['step_minutes']} min forçados pela chuva observada, "
            f"resultando em {_format_depth(nowcast['max_depth_m'])} m de lâmina prevista "
            f"em {_format_number(model['inference_ms'])} ms."
        )
    else:
        nowcasting_description = (
            "Mini U-RNN indisponível neste ambiente; a profundidade veio do valor local de contingência."
        )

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
            "title": "Nowcasting",
            "description": nowcasting_description,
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


def _format_depth(value: float) -> str:
    """Profundidade com duas casas.

    Os limiares de risco ficam em 0,05 m, 0,12 m e 0,25 m. Uma casa decimal esconderia de
    que lado do limiar o valor está: 0,13 m viraria "0,1 m" e pareceria abaixo de 0,12 m.
    """
    return f"{float(value):.2f}".replace(".", ",")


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
