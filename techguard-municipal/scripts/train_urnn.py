"""Treina o Mini U-RNN executado pelo servidor do TechGuard Municipal.

O modelo e a redução espaço-temporal são os mesmos do experimento em
`urban-flood/urban_flood_urnn_demo.ipynb`: subconjunto UrbanFlood24 em grade 128x128 com
36 passos de 10 minutos, encoder convolucional + ConvGRU + decoder residual.

A diferença importante está no **regime de treino**. O notebook treina com teacher forcing:
a cada passo o modelo recebe o mapa de inundação observado e prevê o próximo. Essa tarefa é
adequada para medir erro passo a passo, mas não é a tarefa que a aplicação executa. No
dashboard não existe mapa observado futuro: o modelo parte de uma condição inicial e precisa
propagar a própria previsão ao longo do horizonte.

Treinar com teacher forcing e usar em rollout autorregressivo deixa o modelo praticamente
insensível à chuva — ele aprende apenas a repetir o mapa anterior. Por isso o treino aqui é
feito em **rollout autorregressivo**: o modelo realimenta a própria saída ao longo de uma
janela temporal e é penalizado pela trajetória inteira. É assim que ele aprende a relação
entre chuva acumulada, terreno e formação de lâmina d'água.

As duas famílias de métricas são calculadas e gravadas no checkpoint:

- `metrics_teacher_forcing`: comparável com `urban-flood/outputs/metricas.csv`;
- `metrics_autoregressive`: descreve o uso real na aplicação (rollout do evento inteiro).

Uso:

    python scripts/train_urnn.py
    python scripts/train_urnn.py --steps 2000 --output models/urnn_nowcasting.pt
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
import torch


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.settings import (  # noqa: E402
    URBAN_FLOOD_DATA,
    URNN_CHECKPOINT,
    URNN_GRID_SIZE,
    URNN_LOCATION,
    URNN_STEP_MINUTES,
)
from app.urnn_model import MiniURNN, count_parameters  # noqa: E402


SEED = 42
DEVICE = torch.device("cpu")

TRAIN_EVENTS = [
    "G1135_intensity_117",
    "G1135_intensity_155",
    "G1135_intensity_156",
    "G1135_intensity_163",
    "G1162_intensity_170",
    "G1166_intensity_120",
    "G3501_intensity_105",
    "G3555_intensity_284",
]
TEST_EVENTS = [
    "G1135_intensity_103",
    "G1135_intensity_161",
    "G1166_intensity_246",
    "G3501_intensity_151",
]

# Limiar de célula molhada, usado na perda ponderada e na métrica correspondente.
WET_THRESHOLD_M = 0.01
WET_LOSS_WEIGHT = 4.0

# Amostragem do treino autorregressivo.
BATCH_EVENTS = 4
ROLLOUT_WINDOW = 18
DRY_START_RATIO = 0.5  # metade das amostras parte do início do evento (bacia seca)


def load_split(events: list[str], split: str) -> tuple[np.ndarray, np.ndarray]:
    floods, rainfalls = [], []
    for event in events:
        path = URBAN_FLOOD_DATA / f"{split}_{URNN_LOCATION}_{event}.npz"
        if not path.exists():
            raise FileNotFoundError(
                f"Arquivo processado ausente: {path}. Gere o subconjunto com o notebook "
                "em urban-flood/urban_flood_urnn_demo.ipynb antes de treinar."
            )
        with np.load(path) as data:
            floods.append(data["flood"][:, 0].astype(np.float32))
            rainfalls.append(data["rainfall"].astype(np.float32))
    return np.stack(floods), np.stack(rainfalls)


def load_geodata() -> dict[str, np.ndarray]:
    path = URBAN_FLOOD_DATA / f"geodata_{URNN_LOCATION}.npz"
    if not path.exists():
        raise FileNotFoundError(f"Mapas estáticos ausentes: {path}")
    with np.load(path) as data:
        return {"dem": data["dem"], "impervious": data["impervious"], "manhole": data["manhole"]}


def normalize_static_maps(geodata: dict[str, np.ndarray]) -> np.ndarray:
    """Normaliza os três mapas estáticos como no notebook de pesquisa."""
    dem = geodata["dem"]
    dem_range = max(float(dem.max() - dem.min()), 1e-6)
    dem_norm = (dem - dem.min()) / dem_range
    impervious_norm = np.clip(geodata["impervious"], 0, 1)
    manhole_norm = np.clip(geodata["manhole"], 0, 1)
    return np.stack([dem_norm, impervious_norm, manhole_norm], axis=0).astype(np.float32)


def compute_scales(flood: np.ndarray, rainfall: np.ndarray) -> dict[str, float]:
    cumulative = np.cumsum(rainfall, axis=1)
    return {
        "flood_scale_m": max(float(np.percentile(flood, 99.9)), 1e-6),
        "rain_scale_mm_per_step": max(float(rainfall.max()), 1e-6),
        "cumulative_rain_scale_mm": max(float(cumulative.max()), 1e-6),
    }


def to_tensors(
    flood: np.ndarray, rainfall: np.ndarray, scales: dict[str, float]
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    cumulative = np.cumsum(rainfall, axis=1)
    return (
        torch.from_numpy(flood / scales["flood_scale_m"]).to(DEVICE),
        torch.from_numpy(rainfall / scales["rain_scale_mm_per_step"]).to(DEVICE),
        torch.from_numpy(cumulative / scales["cumulative_rain_scale_mm"]).to(DEVICE),
    )


def train(
    model: MiniURNN,
    flood: torch.Tensor,
    rain: torch.Tensor,
    cumulative: torch.Tensor,
    static: torch.Tensor,
    scales: dict[str, float],
    steps: int,
    learning_rate: float,
    final_learning_rate: float,
) -> list[float]:
    """Treino em rollout autorregressivo sobre janelas temporais aleatórias."""
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    wet_threshold = WET_THRESHOLD_M / scales["flood_scale_m"]
    events, total_steps = flood.shape[0], flood.shape[1]
    max_start = total_steps - 1 - ROLLOUT_WINDOW

    history: list[float] = []
    generator = np.random.default_rng(SEED)
    model.train()
    start_time = time.time()

    for step in range(1, steps + 1):
        # Decaimento cosseno: passos largos no início, ajuste fino no fim.
        progress = (step - 1) / max(steps - 1, 1)
        lr = final_learning_rate + 0.5 * (learning_rate - final_learning_rate) * (
            1 + math.cos(math.pi * progress)
        )
        for group in optimizer.param_groups:
            group["lr"] = lr

        indices = torch.from_numpy(generator.integers(0, events, BATCH_EVENTS))
        begin = 0 if generator.random() < DRY_START_RATIO else int(generator.integers(0, max_start + 1))
        window = slice(begin + 1, begin + 1 + ROLLOUT_WINDOW)

        initial = flood[indices, begin][:, None]
        target = flood[indices, window]
        batch_static = static.expand(BATCH_EVENTS, -1, -1, -1)

        optimizer.zero_grad(set_to_none=True)
        prediction = model.rollout(initial, rain[indices, window], cumulative[indices, window], batch_static)
        weight = 1.0 + WET_LOSS_WEIGHT * (target > wet_threshold).float()
        loss = ((prediction - target) ** 2 * weight).mean()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()

        history.append(float(loss.detach().cpu()))
        if step == 1 or step % 100 == 0 or step == steps:
            recent = float(np.mean(history[-100:]))
            elapsed = time.time() - start_time
            print(f"  passo {step:4d}/{steps} | perda {history[-1]:.6f} | média 100 {recent:.6f} | lr {lr:.2e} | {elapsed:.0f}s")

    print(f"  tempo de treinamento: {time.time() - start_time:.1f} s")
    return history


def evaluate(prediction_m: np.ndarray, reference_m: np.ndarray) -> dict[str, float]:
    y_pred = prediction_m.reshape(-1)
    y_true = reference_m.reshape(-1)
    residual = y_pred - y_true
    total_variance = float(np.sum((y_true - y_true.mean()) ** 2))
    r2 = 1.0 - float(np.sum(residual**2)) / total_variance if total_variance > 0 else float("nan")

    wet = y_true > WET_THRESHOLD_M
    wet_mae = float(np.mean(np.abs(residual[wet]))) if wet.any() else float("nan")

    return {
        "mae_m": float(np.mean(np.abs(residual))),
        "rmse_m": float(np.sqrt(np.mean(residual**2))),
        "r2": r2,
        "wet_cell_mae_m": wet_mae,
    }


def print_metrics(title: str, metrics: dict[str, float], baseline: dict[str, float]) -> None:
    print(f"  {title}")
    print(f"    MAE  {metrics['mae_m']:.6f} m   (persistência {baseline['mae_m']:.6f} m)")
    print(f"    RMSE {metrics['rmse_m']:.6f} m   (persistência {baseline['rmse_m']:.6f} m)")
    print(f"    R²   {metrics['r2']:.6f}     (persistência {baseline['r2']:.6f})")
    print(f"    MAE em células molhadas {metrics['wet_cell_mae_m']:.6f} m")


def main() -> None:
    parser = argparse.ArgumentParser(description="Treina o Mini U-RNN do TechGuard Municipal.")
    parser.add_argument("--steps", type=int, default=1500, help="passos de gradiente no rollout autorregressivo")
    parser.add_argument("--learning-rate", type=float, default=3e-3)
    parser.add_argument("--final-learning-rate", type=float, default=1e-4)
    parser.add_argument("--hidden-channels", type=int, default=8)
    parser.add_argument("--output", type=Path, default=URNN_CHECKPOINT)
    args = parser.parse_args()

    np.random.seed(SEED)
    torch.manual_seed(SEED)

    print(f"Lendo subconjunto processado em {URBAN_FLOOD_DATA}")
    train_flood, train_rain = load_split(TRAIN_EVENTS, "train")
    test_flood, test_rain = load_split(TEST_EVENTS, "test")
    geodata = load_geodata()
    static_np = normalize_static_maps(geodata)
    scales = compute_scales(train_flood, train_rain)

    print(f"  eventos de treino: {len(TRAIN_EVENTS)} | eventos de teste: {len(TEST_EVENTS)}")
    print(f"  escala de inundação: {scales['flood_scale_m']:.4f} m")
    print(f"  escala de chuva por passo: {scales['rain_scale_mm_per_step']:.4f} mm/{URNN_STEP_MINUTES} min")
    print(f"  escala de chuva acumulada: {scales['cumulative_rain_scale_mm']:.4f} mm")

    flood_t, rain_t, cum_t = to_tensors(train_flood, train_rain, scales)
    static_t = torch.from_numpy(static_np[None]).to(DEVICE)

    model = MiniURNN(hidden_channels=args.hidden_channels).to(DEVICE)
    parameters = count_parameters(model)
    print(f"Treinando Mini U-RNN ({parameters} parâmetros) em {DEVICE}, regime autorregressivo")
    history = train(
        model,
        flood_t,
        rain_t,
        cum_t,
        static_t,
        scales,
        args.steps,
        args.learning_rate,
        args.final_learning_rate,
    )

    # Avaliação nos 4 eventos de teste, nos dois regimes.
    test_flood_t, test_rain_t, test_cum_t = to_tensors(test_flood, test_rain, scales)
    batch_static = static_t.expand(len(TEST_EVENTS), -1, -1, -1)
    reference_m = test_flood[:, 1:]
    persistence_m = test_flood[:, :-1]

    model.eval()
    with torch.no_grad():
        forced = model(test_flood_t[:, :-1], test_rain_t[:, 1:], test_cum_t[:, 1:], batch_static)
        rolled = model.rollout(test_flood_t[:, 0][:, None], test_rain_t[:, 1:], test_cum_t[:, 1:], batch_static)

    forced_m = forced.cpu().numpy() * scales["flood_scale_m"]
    rolled_m = rolled.cpu().numpy() * scales["flood_scale_m"]

    metrics_forced = evaluate(forced_m, reference_m)
    metrics_rolled = evaluate(rolled_m, reference_m)
    baseline_forced = evaluate(persistence_m, reference_m)
    baseline_rolled = evaluate(np.repeat(test_flood[:, :1], reference_m.shape[1], axis=1), reference_m)

    print("Métricas nos 4 eventos de teste:")
    print_metrics("teacher forcing (comparável ao notebook)", metrics_forced, baseline_forced)
    print_metrics("rollout autorregressivo (uso real na aplicação)", metrics_rolled, baseline_rolled)

    checkpoint: dict[str, Any] = {
        "format_version": 1,
        "model_name": "Mini U-RNN",
        "architecture": "encoder convolucional + ConvGRU + decoder residual",
        "hidden_channels": args.hidden_channels,
        "parameters": parameters,
        "state_dict": model.state_dict(),
        "scales": scales,
        "metrics_teacher_forcing": metrics_forced,
        "metrics_autoregressive": metrics_rolled,
        "baseline_teacher_forcing": baseline_forced,
        "baseline_autoregressive": baseline_rolled,
        "training": {
            "regime": "rollout autorregressivo",
            "dataset": "UrbanFlood24 (subconjunto processado em urban-flood/data_demo/processed)",
            "location": URNN_LOCATION,
            "train_events": TRAIN_EVENTS,
            "test_events": TEST_EVENTS,
            "grid_size": URNN_GRID_SIZE,
            "step_minutes": URNN_STEP_MINUTES,
            "gradient_steps": args.steps,
            "batch_events": BATCH_EVENTS,
            "rollout_window": ROLLOUT_WINDOW,
            "optimizer": "Adam com decaimento cosseno",
            "learning_rate": args.learning_rate,
            "final_learning_rate": args.final_learning_rate,
            "gradient_clipping": 1.0,
            "loss": "MSE ponderado com peso 5x em células molhadas",
            "seed": SEED,
            "device": str(DEVICE),
            "initial_loss": history[0],
            "final_loss": float(np.mean(history[-100:])),
            "trained_at": datetime.now(timezone.utc).isoformat(),
        },
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.save(checkpoint, args.output)
    print(f"Checkpoint salvo em {args.output} ({args.output.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
