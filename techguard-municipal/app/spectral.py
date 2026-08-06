from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from io import BytesIO
import math
from typing import Any

import numpy as np
from PIL import Image
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
import requests


EARTH_SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"
SENTINEL_COLLECTION = "sentinel-2-l2a"
DEFAULT_MAX_CLOUD = 70
DEFAULT_DAYS_BACK = 180
DEFAULT_SCENE_LIMIT = 18
LOCAL_CLOUD_TARGET = 20.0
DEFAULT_WIDTH = 960
DEFAULT_HEIGHT = 540
DEFAULT_RADIUS_KM = 9.0

BAND_ASSETS = {
    "red": "red",
    "green": "green",
    "blue": "blue",
    "nir": "nir",
    "swir16": "swir16",
}

SCL_ASSET_NAMES = ("scl", "SCL")
CLOUD_SCL_CLASSES = {3, 8, 9, 10, 11}


@dataclass(frozen=True)
class SpectralScene:
    item_id: str
    collection: str
    datetime: str
    cloud_cover: float | None
    assets: dict[str, str]
    source_url: str
    local_cloud_cover: float | None = None
    selection_strategy: str = "latest"
    is_most_recent_available: bool = True

    def to_dict(self) -> dict[str, Any]:
        if self.selection_strategy == "clearest_recent":
            selection_label = "Cena menos nublada recente"
            note = "Cena selecionada por menor cobertura de nuvens no recorte local do município, usando SCL quando disponível."
        else:
            selection_label = "Cena mais recente disponível"
            note = "Cena multiespectral mais recente dentro do limite de nuvens configurado."

        return {
            "item_id": self.item_id,
            "collection": self.collection,
            "datetime": self.datetime,
            "cloud_cover": self.cloud_cover,
            "local_cloud_cover": self.local_cloud_cover,
            "source": "Element84 Earth Search / Sentinel-2 L2A COGs",
            "source_url": self.source_url,
            "is_realtime": False,
            "is_most_recent_available": self.is_most_recent_available,
            "selection_strategy": self.selection_strategy,
            "selection_label": selection_label,
            "note": note,
            "available_indices": ["rgb", "ndvi", "ndwi", "mndwi", "ndbi"],
        }


def get_latest_scene(longitude: float, latitude: float, max_cloud: int = DEFAULT_MAX_CLOUD) -> SpectralScene:
    return _get_latest_scene(round(longitude, 5), round(latitude, 5), max_cloud)


def get_operational_scene(longitude: float, latitude: float, max_cloud: int = DEFAULT_MAX_CLOUD) -> SpectralScene:
    return _get_operational_scene(round(longitude, 5), round(latitude, 5), max_cloud)


@lru_cache(maxsize=32)
def _get_latest_scene(longitude: float, latitude: float, max_cloud: int) -> SpectralScene:
    features = _search_scene_features(longitude, latitude, max_cloud=max_cloud, days_back=DEFAULT_DAYS_BACK, limit=1)
    if not features and max_cloud < 100:
        return _get_latest_scene(longitude, latitude, 100)
    if not features:
        raise RuntimeError("Nenhuma cena Sentinel-2 encontrada para o ponto selecionado.")
    return _scene_from_feature(features[0], local_cloud_cover=None, latest_item_id=features[0]["id"], selection_strategy="latest")


@lru_cache(maxsize=32)
def _get_operational_scene(longitude: float, latitude: float, max_cloud: int) -> SpectralScene:
    features = _search_scene_features(
        longitude,
        latitude,
        max_cloud=max_cloud,
        days_back=DEFAULT_DAYS_BACK,
        limit=DEFAULT_SCENE_LIMIT,
    )
    if not features and max_cloud < 100:
        return _get_operational_scene(longitude, latitude, 100)
    if not features:
        raise RuntimeError("Nenhuma cena Sentinel-2 encontrada para o ponto selecionado.")

    latest_item_id = features[0]["id"]
    bbox = _bbox_from_center(longitude, latitude, DEFAULT_RADIUS_KM, 16 / 9)
    scored = []
    for feature in features:
        if _missing_required_assets(feature):
            continue
        local_cloud = _estimate_local_cloud_cover(feature, bbox)
        global_cloud = feature["properties"].get("eo:cloud_cover")
        cloud_score = local_cloud if local_cloud is not None else float(global_cloud if global_cloud is not None else 100)
        age_days = _age_days(feature["properties"]["datetime"])
        candidate = (cloud_score, age_days, local_cloud, feature)
        scored.append(candidate)
        if local_cloud is not None and local_cloud <= LOCAL_CLOUD_TARGET:
            strategy = "latest" if feature["id"] == latest_item_id else "clearest_recent"
            return _scene_from_feature(
                feature,
                local_cloud_cover=local_cloud,
                latest_item_id=latest_item_id,
                selection_strategy=strategy,
            )

    if not scored:
        raise RuntimeError("Nenhuma cena Sentinel-2 com assets multiespectrais necessários foi encontrada.")

    _cloud_score, _age_days_value, local_cloud, feature = min(scored, key=lambda item: (item[0], item[1]))

    strategy = "latest" if feature["id"] == latest_item_id else "clearest_recent"
    return _scene_from_feature(
        feature,
        local_cloud_cover=local_cloud,
        latest_item_id=latest_item_id,
        selection_strategy=strategy,
    )


def _search_scene_features(
    longitude: float,
    latitude: float,
    max_cloud: int,
    days_back: int,
    limit: int,
) -> list[dict[str, Any]]:
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days_back)
    payload = {
        "collections": [SENTINEL_COLLECTION],
        "intersects": {"type": "Point", "coordinates": [longitude, latitude]},
        "datetime": f"{start.isoformat().replace('+00:00', 'Z')}/{end.isoformat().replace('+00:00', 'Z')}",
        "query": {"eo:cloud_cover": {"lt": max_cloud}},
        "sortby": [{"field": "properties.datetime", "direction": "desc"}],
        "limit": limit,
    }
    response = requests.post(EARTH_SEARCH_URL, json=payload, timeout=30)
    response.raise_for_status()
    return response.json().get("features", [])


def _scene_from_feature(
    feature: dict[str, Any],
    local_cloud_cover: float | None,
    latest_item_id: str,
    selection_strategy: str,
) -> SpectralScene:
    assets = feature.get("assets", {})
    missing = [asset for asset in BAND_ASSETS.values() if asset not in assets]
    if missing:
        raise RuntimeError(f"Cena Sentinel-2 sem assets necessários: {', '.join(missing)}.")

    return SpectralScene(
        item_id=feature["id"],
        collection=feature["collection"],
        datetime=feature["properties"]["datetime"],
        cloud_cover=feature["properties"].get("eo:cloud_cover"),
        assets={name: assets[asset]["href"] for name, asset in BAND_ASSETS.items()},
        source_url=feature.get("links", [{}])[0].get("href", EARTH_SEARCH_URL),
        local_cloud_cover=local_cloud_cover,
        selection_strategy=selection_strategy,
        is_most_recent_available=feature["id"] == latest_item_id,
    )


def _missing_required_assets(feature: dict[str, Any]) -> list[str]:
    assets = feature.get("assets", {})
    return [asset for asset in BAND_ASSETS.values() if asset not in assets]


def _estimate_local_cloud_cover(feature: dict[str, Any], bbox: tuple[float, float, float, float]) -> float | None:
    assets = feature.get("assets", {})
    scl_url = None
    for asset_name in SCL_ASSET_NAMES:
        asset = assets.get(asset_name)
        if asset:
            scl_url = asset["href"]
            break
    if not scl_url:
        return None

    try:
        scl = _read_classification_band(scl_url, bbox, 48, 48)
    except Exception:
        return None

    valid = scl[scl > 0]
    if valid.size == 0:
        return None
    cloudy = np.isin(valid, list(CLOUD_SCL_CLASSES))
    return round(float(cloudy.mean() * 100), 1)


def _read_classification_band(asset_url: str, bbox: tuple[float, float, float, float], width: int, height: int) -> np.ndarray:
    with rasterio.Env(AWS_NO_SIGN_REQUEST="YES", GDAL_HTTP_TIMEOUT="12", GDAL_HTTP_CONNECTTIMEOUT="6"):
        with rasterio.open(asset_url) as src:
            src_bounds = transform_bounds("EPSG:4326", src.crs, *bbox, densify_pts=21)
            window = from_bounds(*src_bounds, transform=src.transform)
            data = src.read(
                1,
                window=window,
                out_shape=(height, width),
                resampling=Resampling.nearest,
                boundless=True,
                fill_value=0,
                masked=True,
            )
    return data.astype("uint8").filled(0)


def _age_days(value: str) -> float:
    scene_datetime = _parse_stac_datetime(value)
    age = datetime.now(timezone.utc) - scene_datetime
    return max(0.0, age.total_seconds() / 86400)


def _parse_stac_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def render_spectral_png(
    longitude: float,
    latitude: float,
    mode: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    radius_km: float = DEFAULT_RADIUS_KM,
) -> tuple[bytes, SpectralScene]:
    normalized_mode = mode if mode in {"rgb", "ndvi", "ndwi", "mndwi", "ndbi"} else "rgb"
    width = max(320, min(int(width), 1280))
    height = max(220, min(int(height), 900))
    scene = get_operational_scene(longitude, latitude)
    asset_key = tuple(sorted(scene.assets.items()))
    return _render_cached(
        scene.item_id,
        asset_key,
        round(longitude, 5),
        round(latitude, 5),
        normalized_mode,
        width,
        height,
        round(radius_km, 2),
    ), scene


@lru_cache(maxsize=64)
def _render_cached(
    item_id: str,
    asset_key: tuple[tuple[str, str], ...],
    longitude: float,
    latitude: float,
    mode: str,
    width: int,
    height: int,
    radius_km: float,
) -> bytes:
    del item_id
    assets = dict(asset_key)
    bbox = _bbox_from_center(longitude, latitude, radius_km, width / height)

    if mode == "rgb":
        red = _read_band(assets["red"], bbox, width, height)
        green = _read_band(assets["green"], bbox, width, height)
        blue = _read_band(assets["blue"], bbox, width, height)
        rgb = np.dstack([_stretch(red), _stretch(green), _stretch(blue)])
        image = Image.fromarray(rgb.astype(np.uint8), "RGB")
    else:
        arrays = _arrays_for_index(assets, bbox, width, height, mode)
        index = _calculate_index(mode, arrays)
        image = _colorize_index(index, mode)

    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def _arrays_for_index(
    assets: dict[str, str],
    bbox: tuple[float, float, float, float],
    width: int,
    height: int,
    mode: str,
) -> dict[str, np.ndarray]:
    required = {
        "ndvi": ("nir", "red"),
        "ndwi": ("green", "nir"),
        "mndwi": ("green", "swir16"),
        "ndbi": ("swir16", "nir"),
    }[mode]
    return {band: _read_band(assets[band], bbox, width, height) for band in required}


def _read_band(asset_url: str, bbox: tuple[float, float, float, float], width: int, height: int) -> np.ndarray:
    with rasterio.Env(AWS_NO_SIGN_REQUEST="YES"):
        with rasterio.open(asset_url) as src:
            src_bounds = transform_bounds("EPSG:4326", src.crs, *bbox, densify_pts=21)
            window = from_bounds(*src_bounds, transform=src.transform)
            data = src.read(
                1,
                window=window,
                out_shape=(height, width),
                resampling=Resampling.bilinear,
                boundless=True,
                fill_value=0,
                masked=True,
            )
    return data.astype("float32").filled(np.nan)


def _calculate_index(mode: str, arrays: dict[str, np.ndarray]) -> np.ndarray:
    if mode == "ndvi":
        numerator = arrays["nir"] - arrays["red"]
        denominator = arrays["nir"] + arrays["red"]
    elif mode == "ndwi":
        numerator = arrays["green"] - arrays["nir"]
        denominator = arrays["green"] + arrays["nir"]
    elif mode == "mndwi":
        numerator = arrays["green"] - arrays["swir16"]
        denominator = arrays["green"] + arrays["swir16"]
    elif mode == "ndbi":
        numerator = arrays["swir16"] - arrays["nir"]
        denominator = arrays["swir16"] + arrays["nir"]
    else:
        raise ValueError(f"Modo espectral inválido: {mode}")

    with np.errstate(divide="ignore", invalid="ignore"):
        index = numerator / denominator
    index[~np.isfinite(index)] = np.nan
    return np.clip(index, -1, 1)


def _stretch(array: np.ndarray) -> np.ndarray:
    valid = array[np.isfinite(array) & (array > 0)]
    if valid.size == 0:
        return np.zeros_like(array, dtype=np.uint8)
    low, high = np.percentile(valid, (2, 98))
    if math.isclose(float(low), float(high)):
        high = low + 1
    stretched = (array - low) / (high - low) * 255
    return np.clip(stretched, 0, 255).astype(np.uint8)


def _colorize_index(index: np.ndarray, mode: str) -> Image.Image:
    palettes = {
        "ndvi": [(-1.0, (82, 42, 18)), (0.0, (170, 132, 57)), (0.25, (234, 224, 128)), (0.55, (75, 150, 66)), (1.0, (16, 82, 44))],
        "ndwi": [(-1.0, (109, 90, 70)), (-0.15, (214, 205, 172)), (0.0, (191, 219, 254)), (0.35, (37, 99, 235)), (1.0, (12, 45, 132))],
        "mndwi": [(-1.0, (88, 80, 72)), (-0.1, (229, 222, 203)), (0.0, (165, 243, 252)), (0.35, (8, 145, 178)), (1.0, (22, 78, 99))],
        "ndbi": [(-1.0, (39, 92, 73)), (-0.1, (207, 216, 190)), (0.1, (239, 159, 83)), (0.35, (194, 65, 12)), (1.0, (88, 28, 135))],
    }
    rgb = _interpolate_palette(index, palettes[mode])
    alpha = np.where(np.isfinite(index), 255, 0).astype(np.uint8)
    rgba = np.dstack([rgb, alpha])
    return Image.fromarray(rgba, "RGBA")


def _interpolate_palette(index: np.ndarray, palette: list[tuple[float, tuple[int, int, int]]]) -> np.ndarray:
    result = np.zeros((*index.shape, 3), dtype=np.float32)
    filled = np.nan_to_num(index, nan=-1.0)
    for channel in range(3):
        stops = [stop for stop, _color in palette]
        values = [color[channel] for _stop, color in palette]
        result[..., channel] = np.interp(filled, stops, values)
    return np.clip(result, 0, 255).astype(np.uint8)


def _bbox_from_center(longitude: float, latitude: float, radius_km: float, aspect_ratio: float) -> tuple[float, float, float, float]:
    half_height_km = radius_km
    half_width_km = radius_km * aspect_ratio
    lat_delta = half_height_km / 111.32
    lon_delta = half_width_km / (111.32 * max(math.cos(math.radians(latitude)), 0.2))
    return (
        longitude - lon_delta,
        latitude - lat_delta,
        longitude + lon_delta,
        latitude + lat_delta,
    )
