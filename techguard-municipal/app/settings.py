from __future__ import annotations

from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = APP_ROOT.parent
DATA_DIR = APP_ROOT / "data"
STATIC_DIR = APP_ROOT / "static"
MODELS_DIR = APP_ROOT / "models"
SCRIPTS_DIR = APP_ROOT / "scripts"

INTEGRACAO_SRC = WORKSPACE_ROOT / "Integracao-LoRa-Meshtastic" / "src"
INTEGRACAO_OUTPUTS = WORKSPACE_ROOT / "Integracao-LoRa-Meshtastic" / "outputs"
URBAN_FLOOD_OUTPUTS = WORKSPACE_ROOT / "urban-flood" / "outputs"

# Subconjunto processado do UrbanFlood24 usado para treinar e para montar a bacia proxy.
URBAN_FLOOD_DATA = WORKSPACE_ROOT / "urban-flood" / "data_demo" / "processed"

# Rasters próprios de Blumenau (DEM e HAND) produzidos no módulo de suscetibilidade.
SUSCETIBILIDADE_RASTERS = WORKSPACE_ROOT / "Mapa-de-Suscetibilidade-a-Inundacoes" / "rasters"

# Pesos do Mini U-RNN executado pelo servidor. Gerado por scripts/train_urnn.py.
URNN_CHECKPOINT = MODELS_DIR / "urnn_nowcasting.pt"

# Local do UrbanFlood24 usado como bacia de treino e como proxy de catchment.
URNN_LOCATION = "location1"
URNN_GRID_SIZE = 128
URNN_STEP_MINUTES = 10

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8787
