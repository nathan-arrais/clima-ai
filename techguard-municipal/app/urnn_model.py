"""Arquitetura U-RNN simplificada compartilhada entre treino e inferência.

Este módulo é a fonte única da arquitetura usada pelo TechGuard Municipal. O script
`scripts/train_urnn.py` e o módulo de inferência `app/nowcasting.py` importam as mesmas
classes daqui, de modo que os pesos salvos em `models/urnn_nowcasting.pt` são carregados
exatamente pela rede que os produziu.

A rede reproduz o Mini U-RNN do experimento em `urban-flood/urban_flood_urnn_demo.ipynb`:
encoder convolucional, célula recorrente convolucional (ConvGRU) e decoder residual. O
modelo prevê uma correção sobre o mapa de inundação anterior, o que é adequado para
nowcasting de curto prazo, em que a inundação entre instantes próximos tem alta
continuidade temporal.

Referência metodológica: U-RNN: High-resolution Spatiotemporal Nowcasting of Urban
Flooding, Journal of Hydrology, 2025 (https://github.com/holmescao/U-RNN).
"""

from __future__ import annotations

import torch
import torch.nn as nn


# Canais de entrada por passo temporal: inundação anterior, chuva do passo,
# chuva acumulada e três mapas estáticos (DSM, impermeabilidade, manholes).
INPUT_CHANNELS = 6

# Amplitude máxima da correção residual por passo, em unidades normalizadas.
RESIDUAL_SCALE = 0.05


class ConvGRUCell(nn.Module):
    """Célula GRU convolucional: mantém estado espacial entre passos temporais."""

    def __init__(self, input_channels: int, hidden_channels: int):
        super().__init__()
        self.hidden_channels = hidden_channels
        self.gates = nn.Conv2d(
            input_channels + hidden_channels,
            2 * hidden_channels,
            kernel_size=3,
            padding=1,
        )
        self.candidate = nn.Conv2d(
            input_channels + hidden_channels,
            hidden_channels,
            kernel_size=3,
            padding=1,
        )

    def forward(self, x: torch.Tensor, h: torch.Tensor | None = None) -> torch.Tensor:
        if h is None:
            h = x.new_zeros(x.shape[0], self.hidden_channels, x.shape[2], x.shape[3])
        combined = torch.cat([x, h], dim=1)
        z, r = torch.sigmoid(self.gates(combined)).chunk(2, dim=1)
        candidate = torch.tanh(self.candidate(torch.cat([x, r * h], dim=1)))
        return (1 - z) * candidate + z * h


class MiniURNN(nn.Module):
    """Mini U-RNN: encoder convolucional, ConvGRU e decoder residual."""

    def __init__(self, hidden_channels: int = 8):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Conv2d(INPUT_CHANNELS, hidden_channels, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(hidden_channels, hidden_channels, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
        )
        self.recurrent = ConvGRUCell(hidden_channels, hidden_channels)
        self.decoder = nn.Sequential(
            nn.Conv2d(hidden_channels, hidden_channels // 2, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(hidden_channels // 2, 1, kernel_size=1),
        )
        final_conv = self.decoder[-1]
        nn.init.zeros_(final_conv.weight)
        nn.init.zeros_(final_conv.bias)

    def step(
        self,
        previous_flood: torch.Tensor,
        rainfall: torch.Tensor,
        cumulative_rainfall: torch.Tensor,
        static_maps: torch.Tensor,
        hidden: torch.Tensor | None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Avança um passo temporal.

        `previous_flood` tem shape (batch, 1, height, width); `rainfall` e
        `cumulative_rainfall` têm shape (batch,) e são difundidos espacialmente.
        Retorna o mapa previsto para o próximo passo e o estado recorrente.
        """
        batch, _, height, width = previous_flood.shape
        rain_map = rainfall.view(batch, 1, 1, 1).expand(batch, 1, height, width)
        cum_map = cumulative_rainfall.view(batch, 1, 1, 1).expand(batch, 1, height, width)
        x = torch.cat([previous_flood, rain_map, cum_map, static_maps], dim=1)
        encoded = self.encoder(x)
        hidden = self.recurrent(encoded, hidden)
        residual = RESIDUAL_SCALE * torch.tanh(self.decoder(hidden))
        next_flood = torch.clamp(previous_flood + residual, 0.0, 1.0)
        return next_flood, hidden

    def forward(
        self,
        previous_flood: torch.Tensor,
        rainfall: torch.Tensor,
        cumulative_rainfall: torch.Tensor,
        static_maps: torch.Tensor,
    ) -> torch.Tensor:
        """Rollout com teacher forcing, usado no treino e na avaliação.

        `previous_flood` tem shape (batch, steps, height, width) e traz a referência
        observada em cada passo. Retorna a previsão com o mesmo shape.
        """
        batch, steps, height, width = previous_flood.shape
        hidden = None
        outputs = []
        for step in range(steps):
            next_flood, hidden = self.step(
                previous_flood[:, step : step + 1],
                rainfall[:, step],
                cumulative_rainfall[:, step],
                static_maps,
                hidden,
            )
            outputs.append(next_flood)
        return torch.cat(outputs, dim=1)

    def rollout(
        self,
        initial_flood: torch.Tensor,
        rainfall: torch.Tensor,
        cumulative_rainfall: torch.Tensor,
        static_maps: torch.Tensor,
    ) -> torch.Tensor:
        """Rollout autorregressivo, usado na previsão operacional.

        Diferente de `forward`, aqui a saída de cada passo realimenta a entrada do passo
        seguinte: não existe mapa observado futuro para servir de referência. `initial_flood`
        tem shape (batch, 1, height, width) e representa a condição inicial da bacia.
        """
        hidden = None
        current = initial_flood
        outputs = []
        for step in range(rainfall.shape[1]):
            current, hidden = self.step(
                current,
                rainfall[:, step],
                cumulative_rainfall[:, step],
                static_maps,
                hidden,
            )
            outputs.append(current)
        return torch.cat(outputs, dim=1)


def count_parameters(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters())
