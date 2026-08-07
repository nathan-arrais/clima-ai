"""Nowcasting de inundação executado ao vivo pelo servidor.

Este módulo carrega os pesos treinados em `models/urnn_nowcasting.pt` e roda o Mini U-RNN
(ConvGRU) em CPU para cada município, a cada estado do painel. Não há valor de profundidade
escrito à mão: a lâmina d'água exibida no dashboard é a saída de um rollout autorregressivo
do modelo.

O que alimenta o modelo em cada município:

1. **Mapas estáticos** (3 canais, grade 128x128) — relevo, impermeabilidade e drenagem.
   Blumenau usa o DEM e o HAND reais produzidos em `Mapa-de-Suscetibilidade-a-Inundacoes/`.
   Joinville e Florianópolis não têm rasters próprios no repositório e usam a bacia
   `location1` do UrbanFlood24 como *catchment* proxy. A origem de cada canal é sempre
   declarada em `provenance` e aparece na interface e na tabela de evidências.
2. **Série de chuva** — construída a partir de dados que já existem no estado: acumulados de
   1 h e 24 h do CEMADEN, leitura de chuva do sensor LoRa e tendência do rio na ANA.
3. **Condição inicial** — bacia seca. Os passos de spin-up antes do instante atual são o que
   constrói a lâmina d'água, de modo que a previsão é consequência da chuva e do terreno.

Limitações declaradas: o modelo foi treinado no UrbanFlood24 (bacia urbana de sub-quilômetro)
e é aplicado a recortes municipais de alguns quilômetros em Santa Catarina. A profundidade
resultante descreve a resposta hidrológica de um catchment urbano sob a chuva observada no
município, não uma modelagem hidráulica calibrada para aquele município.
"""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
import math
import time
from typing import Any

import numpy as np

from .settings import (
    SUSCETIBILIDADE_RASTERS,
    URBAN_FLOOD_DATA,
    URNN_CHECKPOINT,
    URNN_GRID_SIZE,
    URNN_LOCATION,
    URNN_STEP_MINUTES,
)


try:  # pragma: no cover - depende do ambiente de instalação
    import torch

    from .urnn_model import MiniURNN

    TORCH_ERROR: str | None = None
except Exception as exc:  # pragma: no cover - ambiente sem PyTorch
    torch = None  # type: ignore[assignment]
    MiniURNN = None  # type: ignore[assignment]
    TORCH_ERROR = f"{type(exc).__name__}: {exc}"


# Janela de spin-up antes do instante atual. Ela existe para que a bacia parta seca e a
# lâmina d'água seja construída pela própria chuva observada.
SPINUP_MINUTES = 120

# Profundidade a partir da qual uma célula é considerada alagada.
WET_DEPTH_M = 0.05

# Percentil usado como "profundidade máxima prevista": evita que uma única célula de
# sumidouro domine o alerta operacional.
MAX_DEPTH_PERCENTILE = 99.5

# Meia-largura do recorte municipal lido dos rasters próprios, em quilômetros.
RASTER_HALF_WIDTH_KM = 2.0

# Faixa de impermeabilidade observada no conjunto de treino; recortes fora dela
# colocariam o modelo fora do domínio em que foi ajustado.
IMPERVIOUS_RANGE = (0.05, 0.95)

DEPTH_PALETTE = [
    (0.00, (238, 242, 246)),
    (0.05, (186, 222, 240)),
    (0.12, (98, 179, 222)),
    (0.25, (37, 110, 189)),
    (0.50, (26, 62, 148)),
    (1.00, (14, 26, 84)),
]


class NowcastUnavailable(RuntimeError):
    """Sinaliza que o modelo não pôde ser executado neste ambiente."""


_MODEL_CACHE: dict[str, Any] = {}
_STATIC_CACHE: dict[str, tuple[np.ndarray, dict[str, Any]]] = {}
_RESULT_CACHE: dict[tuple, dict[str, Any]] = {}
_GEODATA_CACHE: dict[str, np.ndarray] = {}


# --------------------------------------------------------------------------------------
# Carregamento do modelo
# --------------------------------------------------------------------------------------


def model_status() -> dict[str, Any]:
    """Descreve a disponibilidade do modelo, sem levantar exceção."""
    if torch is None:
        return {"available": False, "reason": f"PyTorch não disponível ({TORCH_ERROR}).", "checkpoint": str(URNN_CHECKPOINT)}
    if not URNN_CHECKPOINT.exists():
        return {
            "available": False,
            "reason": "Checkpoint ausente. Gere-o com `python scripts/train_urnn.py`.",
            "checkpoint": str(URNN_CHECKPOINT),
        }
    try:
        _, meta = load_model()
    except Exception as exc:  # pragma: no cover - checkpoint corrompido
        return {"available": False, "reason": f"Falha ao carregar o checkpoint: {exc}", "checkpoint": str(URNN_CHECKPOINT)}
    return {
        "available": True,
        "checkpoint": str(URNN_CHECKPOINT),
        "model_name": meta["model_name"],
        "architecture": meta["architecture"],
        "parameters": meta["parameters"],
        "device": "cpu",
        "scales": meta["scales"],
        "metrics_autoregressive": meta.get("metrics_autoregressive"),
        "metrics_teacher_forcing": meta.get("metrics_teacher_forcing"),
        "training": meta.get("training"),
    }


def load_model() -> tuple[Any, dict[str, Any]]:
    """Carrega os pesos uma única vez por processo."""
    if "model" in _MODEL_CACHE:
        return _MODEL_CACHE["model"], _MODEL_CACHE["meta"]

    if torch is None:
        raise NowcastUnavailable(f"PyTorch não disponível ({TORCH_ERROR}).")
    if not URNN_CHECKPOINT.exists():
        raise NowcastUnavailable(
            f"Checkpoint ausente em {URNN_CHECKPOINT}. Gere-o com `python scripts/train_urnn.py`."
        )

    checkpoint = torch.load(URNN_CHECKPOINT, map_location="cpu", weights_only=False)
    model = MiniURNN(hidden_channels=int(checkpoint.get("hidden_channels", 8)))
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()

    meta = {key: value for key, value in checkpoint.items() if key != "state_dict"}
    _MODEL_CACHE["model"] = model
    _MODEL_CACHE["meta"] = meta
    return model, meta


# --------------------------------------------------------------------------------------
# Mapas estáticos
# --------------------------------------------------------------------------------------


def _load_geodata() -> dict[str, np.ndarray]:
    """Mapas estáticos da bacia `location1`, usados como catchment proxy."""
    if _GEODATA_CACHE:
        return _GEODATA_CACHE
    path = URBAN_FLOOD_DATA / f"geodata_{URNN_LOCATION}.npz"
    if not path.exists():
        raise NowcastUnavailable(f"Mapas estáticos do UrbanFlood24 ausentes em {path}.")
    with np.load(path) as data:
        _GEODATA_CACHE.update(
            {"dem": data["dem"], "impervious": data["impervious"], "manhole": data["manhole"]}
        )
    return _GEODATA_CACHE


def _normalize(array: np.ndarray) -> np.ndarray:
    finite = array[np.isfinite(array)]
    if finite.size == 0:
        return np.zeros_like(array, dtype=np.float32)
    low, high = float(finite.min()), float(finite.max())
    normalized = (np.nan_to_num(array, nan=low) - low) / max(high - low, 1e-6)
    return np.clip(normalized, 0.0, 1.0).astype(np.float32)


def _match_mean(array: np.ndarray, target_mean: float) -> np.ndarray:
    """Ajusta a média de um mapa em [0,1] via correção gama, preservando a ordenação.

    Usar gama em vez de escala linear mantém o mapa dentro de [0,1] e preserva quais
    células são mais impermeáveis que as outras — só a intensidade global muda.
    """
    target_mean = float(np.clip(target_mean, 0.01, 0.99))
    base = np.clip(array, 1e-4, 1.0)
    low, high = 0.05, 20.0
    for _ in range(40):
        gamma = 0.5 * (low + high)
        if float(np.power(base, gamma).mean()) > target_mean:
            low = gamma  # expoente maior reduz a média
        else:
            high = gamma
    return np.power(base, 0.5 * (low + high)).astype(np.float32)


def _read_raster_window(path: Any, longitude: float, latitude: float, half_width_km: float) -> np.ndarray:
    """Lê um recorte quadrado centrado no município e reamostra para a grade do modelo.

    Segue o mesmo padrão de `app.spectral._read_classification_band`: converte o bbox
    geográfico para o CRS do raster e reamostra na leitura.
    """
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    latitude_delta = half_width_km / 111.32
    longitude_delta = half_width_km / (111.32 * max(math.cos(math.radians(latitude)), 0.2))
    bbox = (
        longitude - longitude_delta,
        latitude - latitude_delta,
        longitude + longitude_delta,
        latitude + latitude_delta,
    )

    with rasterio.open(path) as dataset:
        bounds = transform_bounds("EPSG:4326", dataset.crs, *bbox, densify_pts=21)
        window = from_bounds(*bounds, transform=dataset.transform)
        data = dataset.read(
            1,
            window=window,
            out_shape=(URNN_GRID_SIZE, URNN_GRID_SIZE),
            resampling=Resampling.bilinear,
            boundless=True,
            fill_value=float(dataset.nodata) if dataset.nodata is not None else 0.0,
        )
        nodata = dataset.nodata

    array = np.asarray(data, dtype=np.float32)
    if nodata is not None:
        array = np.where(np.isclose(array, float(nodata)), np.nan, array)
    return array


def build_static_stack(municipality: dict[str, Any]) -> tuple[np.ndarray, dict[str, Any]]:
    """Monta os três canais estáticos do município e declara a origem de cada um."""
    slug = str(municipality["slug"])
    if slug in _STATIC_CACHE:
        return _STATIC_CACHE[slug]

    geodata = _load_geodata()
    urban_fraction = float(municipality["official_cache"]["mapbiomas"]["urban_area_percent"]) / 100.0
    center = municipality["center"]

    dem_path = SUSCETIBILIDADE_RASTERS / f"dem_{slug}_utm22s.tif"
    hand_path = SUSCETIBILIDADE_RASTERS / f"hand_{slug}.tif"
    uses_local_rasters = dem_path.exists() and hand_path.exists()

    if uses_local_rasters:
        dem_raw = _read_raster_window(
            dem_path, float(center["longitude"]), float(center["latitude"]), RASTER_HALF_WIDTH_KM
        )
        hand_raw = _read_raster_window(
            hand_path, float(center["longitude"]), float(center["latitude"]), RASTER_HALF_WIDTH_KM
        )
        dem = _normalize(dem_raw)
        # HAND baixo indica fundo de vale conectado à drenagem, onde a ocupação urbana
        # de Blumenau se concentra: vira o peso de impermeabilidade antes do ajuste.
        valley_weight = 1.0 - _normalize(hand_raw)
        impervious_base = valley_weight
        dem_source = f"DEM próprio {dem_path.name} (EPSG:31982, recorte de {2 * RASTER_HALF_WIDTH_KM:.0f} km)"
        impervious_source = (
            f"HAND próprio {hand_path.name} como peso de fundo de vale, ajustado para "
            f"{urban_fraction * 100:.0f}% de área urbanizada (MapBiomas)"
        )
        elevation_range_m = (
            float(np.nanmax(dem_raw) - np.nanmin(dem_raw)) if np.isfinite(dem_raw).any() else None
        )
    else:
        dem = _normalize(geodata["dem"])
        impervious_base = np.clip(geodata["impervious"], 0, 1)
        dem_source = f"Relevo da bacia {URNN_LOCATION} do UrbanFlood24 (catchment proxy)"
        impervious_source = (
            f"Impermeabilidade da bacia {URNN_LOCATION}, ajustada para "
            f"{urban_fraction * 100:.0f}% de área urbanizada (MapBiomas)"
        )
        elevation_range_m = None

    low, high = IMPERVIOUS_RANGE
    impervious = _match_mean(_normalize(impervious_base), urban_fraction)
    impervious = np.clip(impervious, low, high).astype(np.float32)

    if uses_local_rasters:
        # Sem cadastro de drenagem próprio: densidade estimada a partir da
        # impermeabilidade, na razão observada na bacia de treino.
        reference_ratio = float(geodata["manhole"].mean()) / max(float(geodata["impervious"].mean()), 1e-6)
        manhole = np.clip(impervious * reference_ratio, 0.0, float(geodata["manhole"].max())).astype(np.float32)
        manhole_source = "Densidade de drenagem estimada da impermeabilidade, na razão da bacia de treino"
    else:
        # A bacia proxy já traz as bocas de lobo como feições esparsas; preservá-las
        # mantém a estrutura espacial que o modelo viu no treino.
        manhole = np.clip(geodata["manhole"], 0, 1).astype(np.float32)
        manhole_source = f"Bocas de lobo da bacia {URNN_LOCATION} do UrbanFlood24 (catchment proxy)"

    stack = np.stack([dem, impervious, manhole], axis=0).astype(np.float32)
    provenance = {
        "grid": f"{URNN_GRID_SIZE}x{URNN_GRID_SIZE}",
        "uses_local_rasters": uses_local_rasters,
        "origin_label": "DEM e HAND próprios do município" if uses_local_rasters else "Bacia proxy UrbanFlood24",
        "dem": dem_source,
        "impervious": impervious_source,
        "manhole": manhole_source,
        "urban_area_percent": round(urban_fraction * 100, 1),
        "impervious_mean": round(float(impervious.mean()), 3),
        "elevation_range_m": round(elevation_range_m, 1) if elevation_range_m else None,
    }

    _STATIC_CACHE[slug] = (stack, provenance)
    return stack, provenance


# --------------------------------------------------------------------------------------
# Forçamento de chuva
# --------------------------------------------------------------------------------------


def _sensor_rain_mm_per_hour(municipality: dict[str, Any]) -> float | None:
    for payload in municipality.get("sensors", []):
        if str(payload.get("sensor_type")) == "chuva_acumulada":
            return float(payload["sensor_value"])
    return None


def _trend_factor(trend: str) -> tuple[float, str]:
    """Converte a tendência do rio na ANA em um fator aplicado aos passos de previsão."""
    normalized = trend.strip().lower()
    if "eleva" in normalized and ("lenta" in normalized or "leve" in normalized):
        return 1.05, "elevação lenta"
    if "eleva" in normalized:
        return 1.15, "elevação"
    if "recu" in normalized or "queda" in normalized or "baix" in normalized:
        return 0.9, "recuo"
    return 1.0, "estável"


def build_rainfall_forcing(municipality: dict[str, Any]) -> tuple[np.ndarray, dict[str, Any]]:
    """Constrói a série de chuva em mm por passo de 10 minutos.

    A série tem duas partes:

    - **spin-up** de 120 min, que parte da bacia seca e reconstrói o estado atual. A hora
      anterior à última usa a chuva de fundo derivada do acumulado de 24 h; a última hora
      usa a intensidade observada agora;
    - **previsão**, cobrindo `horizon_minutes`, mantendo a intensidade atual corrigida pela
      tendência do rio informada pela ANA.

    A intensidade atual é a maior entre o acumulado de 1 h do CEMADEN e a leitura de chuva
    do sensor LoRa, seguindo a mesma agregação conservadora usada no resto do pipeline.
    """
    cache = municipality["official_cache"]
    rain_1h = float(cache["cemaden"]["rain_1h_mm"])
    rain_24h = float(cache["cemaden"]["rain_24h_mm"])
    sensor_rain = _sensor_rain_mm_per_hour(municipality)
    horizon_minutes = int(municipality["scenario"]["horizon_minutes"])

    current_mm_per_hour = max(rain_1h, sensor_rain or 0.0)
    antecedent_mm_per_hour = max(rain_24h - rain_1h, 0.0) / 23.0
    factor, trend_label = _trend_factor(str(cache["ana"]["trend"]))

    steps_per_hour = 60 // URNN_STEP_MINUTES
    spinup_steps = SPINUP_MINUTES // URNN_STEP_MINUTES
    forecast_steps = max(1, math.ceil(horizon_minutes / URNN_STEP_MINUTES))

    antecedent_steps = spinup_steps - steps_per_hour
    series = np.concatenate(
        [
            np.full(antecedent_steps, antecedent_mm_per_hour / steps_per_hour, dtype=np.float32),
            np.full(steps_per_hour, current_mm_per_hour / steps_per_hour, dtype=np.float32),
            np.full(forecast_steps, current_mm_per_hour * factor / steps_per_hour, dtype=np.float32),
        ]
    ).astype(np.float32)

    metadata = {
        "step_minutes": URNN_STEP_MINUTES,
        "spinup_steps": spinup_steps,
        "forecast_steps": forecast_steps,
        "horizon_minutes": horizon_minutes,
        "current_intensity_mm_per_hour": round(current_mm_per_hour, 1),
        "antecedent_intensity_mm_per_hour": round(antecedent_mm_per_hour, 2),
        "cemaden_rain_1h_mm": rain_1h,
        "cemaden_rain_24h_mm": rain_24h,
        "sensor_rain_mm_per_hour": sensor_rain,
        "trend": trend_label,
        "trend_factor": factor,
        "total_rain_mm": round(float(series.sum()), 1),
        "series_mm_per_step": [round(float(value), 2) for value in series],
        "description": (
            f"{spinup_steps} passos de spin-up a partir de bacia seca e {forecast_steps} passos de "
            f"previsão cobrindo {horizon_minutes} min, em intervalos de {URNN_STEP_MINUTES} min."
        ),
    }
    return series, metadata


# --------------------------------------------------------------------------------------
# Inferência
# --------------------------------------------------------------------------------------


def _confidence(
    meta: dict[str, Any],
    provenance: dict[str, Any],
    forcing_meta: dict[str, Any],
    depth_sequence: np.ndarray,
) -> dict[str, Any]:
    """Índice operacional heurístico, com os componentes declarados.

    Não é probabilidade calibrada, acurácia nem resultado de validação estatística: é uma
    combinação auditável de quatro fatores que descrevem o quanto se pode confiar nesta
    execução específica.
    """
    autoregressive = meta.get("metrics_autoregressive") or {}
    skill = float(np.clip(autoregressive.get("r2", 0.0), 0.0, 1.0))

    domain = 1.0 if provenance.get("uses_local_rasters") else 0.8

    training_max_rain = float(meta.get("scales", {}).get("cumulative_rain_scale_mm", 0.0))
    total_rain = max(float(forcing_meta["total_rain_mm"]), 1e-6)
    forcing = float(np.clip(training_max_rain / total_rain, 0.0, 1.0)) if training_max_rain else 0.0

    # Rollout ainda mudando rápido no fim do horizonte indica previsão menos assentada.
    if depth_sequence.shape[0] >= 2:
        last = float(np.percentile(depth_sequence[-1], MAX_DEPTH_PERCENTILE))
        previous = float(np.percentile(depth_sequence[-2], MAX_DEPTH_PERCENTILE))
        change = abs(last - previous) / max(last, 1e-6)
        stability = float(np.clip(1.0 - change * 5.0, 0.0, 1.0))
    else:
        stability = 0.0

    percent = 100.0 * (0.5 * skill + 0.2 * domain + 0.2 * forcing + 0.1 * stability)
    return {
        "percent": round(float(np.clip(percent, 0.0, 100.0)), 1),
        "components": {
            "model_skill_r2": round(skill, 4),
            "static_map_domain": round(domain, 2),
            "forcing_within_training_range": round(forcing, 3),
            "rollout_stability": round(stability, 3),
        },
        "formula": "0,5 x habilidade (R² autorregressivo) + 0,2 x domínio dos mapas + 0,2 x chuva dentro da faixa de treino + 0,1 x estabilidade do rollout",
        "is_calibrated_probability": False,
        "note": "Índice operacional heurístico e auditável; não é acurácia nem probabilidade calibrada.",
    }


def run_nowcast(municipality: dict[str, Any]) -> dict[str, Any]:
    """Executa o Mini U-RNN para o município e devolve a previsão com metadados.

    Levanta `NowcastUnavailable` quando o modelo não pode ser executado, para que a camada
    de estado decida explicitamente pelo valor de contingência.
    """
    model, meta = load_model()
    static_np, provenance = build_static_stack(municipality)
    series, forcing_meta = build_rainfall_forcing(municipality)

    cache_key = (
        str(municipality["slug"]),
        tuple(np.round(series, 4).tolist()),
        provenance["origin_label"],
        provenance["impervious_mean"],
    )
    if cache_key in _RESULT_CACHE:
        return _RESULT_CACHE[cache_key]

    scales = meta["scales"]
    cumulative = np.cumsum(series)

    rain_t = torch.from_numpy(series[None] / scales["rain_scale_mm_per_step"])
    cum_t = torch.from_numpy(cumulative[None].astype(np.float32) / scales["cumulative_rain_scale_mm"])
    static_t = torch.from_numpy(static_np[None])
    initial = torch.zeros(1, 1, URNN_GRID_SIZE, URNN_GRID_SIZE)

    started = time.perf_counter()
    with torch.no_grad():
        rolled = model.rollout(initial, rain_t, cum_t, static_t)
    inference_ms = (time.perf_counter() - started) * 1000.0

    depths = rolled.numpy()[0] * scales["flood_scale_m"]
    final = depths[-1]

    max_depth = float(np.percentile(final, MAX_DEPTH_PERCENTILE))
    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "horizon_minutes": forcing_meta["horizon_minutes"],
        "max_depth_m": round(max_depth, 3),
        "peak_cell_depth_m": round(float(final.max()), 3),
        "mean_depth_m": round(float(final.mean()), 3),
        "flooded_area_percent": round(float((final > WET_DEPTH_M).mean() * 100.0), 1),
        "depth_statistic": f"percentil {MAX_DEPTH_PERCENTILE} da grade prevista no fim do horizonte",
        "confidence": _confidence(meta, provenance, forcing_meta, depths),
        "forcing": forcing_meta,
        "static_maps": provenance,
        "model": {
            "name": meta["model_name"],
            "architecture": meta["architecture"],
            "parameters": meta["parameters"],
            "device": "cpu",
            "inference_ms": round(inference_ms, 1),
            "rollout_steps": int(series.shape[0]),
            "checkpoint": URNN_CHECKPOINT.name,
            "trained_at": (meta.get("training") or {}).get("trained_at"),
            "metrics_autoregressive": meta.get("metrics_autoregressive"),
            "metrics_teacher_forcing": meta.get("metrics_teacher_forcing"),
        },
        "is_live_model": True,
        "depth_grid": final,
    }
    result["confidence_percent"] = result["confidence"]["percent"]

    _RESULT_CACHE[cache_key] = result
    return result


def public_view(result: dict[str, Any]) -> dict[str, Any]:
    """Versão serializável em JSON, sem a grade numérica."""
    return {key: value for key, value in result.items() if key != "depth_grid"}


# --------------------------------------------------------------------------------------
# Renderização
# --------------------------------------------------------------------------------------


def render_nowcast_png(municipality: dict[str, Any], width: int = 512, height: int = 512) -> tuple[bytes, dict[str, Any]]:
    """Renderiza o mapa de profundidade previsto em PNG."""
    from PIL import Image

    from .spectral import _interpolate_palette

    result = run_nowcast(municipality)
    grid = result["depth_grid"]

    # Opaco em toda a grade: sobre o painel escuro, células secas semitransparentes
    # ficariam acinzentadas e o mapa perderia leitura.
    rgb = _interpolate_palette(grid, DEPTH_PALETTE)
    image = Image.fromarray(rgb.astype(np.uint8), "RGB")
    image = image.resize((max(64, int(width)), max(64, int(height))), Image.LANCZOS)

    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue(), result


def depth_legend() -> list[dict[str, Any]]:
    """Faixas de profundidade usadas na legenda do mapa e nos limiares de risco."""
    return [
        {"depth_m": 0.05, "label": "0,05 m", "color": "#badef0", "meaning": "lâmina inicial"},
        {"depth_m": 0.12, "label": "0,12 m", "color": "#62b3de", "meaning": "risco a pedestres"},
        {"depth_m": 0.25, "label": "0,25 m", "color": "#256ebd", "meaning": "risco a veículos"},
        {"depth_m": 0.50, "label": "0,50 m", "color": "#1a3e94", "meaning": "alagamento severo"},
    ]
