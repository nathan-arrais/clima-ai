from __future__ import annotations

from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = APP_ROOT.parent
DATA_DIR = APP_ROOT / "data"
STATIC_DIR = APP_ROOT / "static"

INTEGRACAO_SRC = WORKSPACE_ROOT / "Integracao-LoRa-Meshtastic" / "src"
INTEGRACAO_OUTPUTS = WORKSPACE_ROOT / "Integracao-LoRa-Meshtastic" / "outputs"
URBAN_FLOOD_OUTPUTS = WORKSPACE_ROOT / "urban-flood" / "outputs"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8787
