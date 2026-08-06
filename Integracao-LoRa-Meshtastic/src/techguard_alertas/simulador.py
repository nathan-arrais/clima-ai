from __future__ import annotations

from datetime import datetime, timedelta, timezone
import random
from typing import Any

from .classificacao import classificar_risco, gerar_mensagem_alerta


NOS_SIMULADOS = (
    {
        "device_id": "tg-jvl-rio-cachoeira-01",
        "node_name": "Joinville - Rio Cachoeira",
        "latitude": -26.3045,
        "longitude": -48.8487,
        "mesh_role": "sensor",
    },
    {
        "device_id": "tg-fns-itacorubi-01",
        "node_name": "Florianópolis - Itacorubi",
        "latitude": -27.5904,
        "longitude": -48.5148,
        "mesh_role": "sensor",
    },
    {
        "device_id": "tg-blu-ribeirao-01",
        "node_name": "Blumenau - Ribeirão Fortaleza",
        "latitude": -26.9194,
        "longitude": -49.0661,
        "mesh_role": "sensor",
    },
)

PADRAO_LEITURAS = (
    ("nivel_agua", "cm", 42.0),
    ("chuva_acumulada", "mm/h", 6.0),
    ("nivel_agua", "cm", 78.0),
    ("chuva_acumulada", "mm/h", 22.0),
    ("nivel_agua", "cm", 126.0),
    ("chuva_acumulada", "mm/h", 41.0),
    ("nivel_agua", "cm", 166.0),
    ("chuva_acumulada", "mm/h", 64.0),
)


def gerar_leituras(
    quantidade: int = 24,
    seed: int | None = 42,
    inicio: datetime | None = None,
) -> list[dict[str, Any]]:
    if quantidade <= 0:
        raise ValueError("A quantidade de leituras deve ser maior que zero.")

    rng = random.Random(seed)
    instante = inicio or datetime.now(timezone.utc).replace(microsecond=0)
    leituras: list[dict[str, Any]] = []

    for indice in range(quantidade):
        no = NOS_SIMULADOS[indice % len(NOS_SIMULADOS)]
        sensor_type, unidade, base = PADRAO_LEITURAS[indice % len(PADRAO_LEITURAS)]
        valor = round(max(0.0, base + rng.uniform(-4.5, 4.5)), 1)
        timestamp = (instante + timedelta(minutes=5 * indice)).isoformat().replace("+00:00", "Z")

        payload: dict[str, Any] = {
            "device_id": no["device_id"],
            "node_name": no["node_name"],
            "timestamp": timestamp,
            "latitude": no["latitude"],
            "longitude": no["longitude"],
            "sensor_type": sensor_type,
            "sensor_value": valor,
            "unit": unidade,
            "source": "simulação software-only",
            "battery_percent": rng.randint(57, 98),
            "rssi_dbm": rng.randint(-119, -72),
            "snr_db": round(rng.uniform(-8.0, 9.5), 1),
            "hop_limit": rng.choice([2, 3, 4]),
            "mesh_role": no["mesh_role"],
            "sequence_id": indice + 1,
        }

        risco = classificar_risco(sensor_type, valor)
        payload["risk_level"] = risco
        payload["alert_message"] = gerar_mensagem_alerta(payload, risco)
        leituras.append(payload)

    return leituras

