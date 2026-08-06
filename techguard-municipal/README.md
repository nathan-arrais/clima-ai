# TechGuard Municipal

Aplicação web final da POC TechGuard Climate AI. Este diretório contém o servidor local, API, dashboard, dados de demonstração, mapa Sentinel-2, alerta móvel simulado, testes, `requirements.txt`, `.env.example` e prints usados na entrega.

Para a documentação completa exigida na entrega final, use também o README principal em `../README.md`.

## Execução rápida

Na raiz do workspace:

```powershell
cd C:\Users\natha\Downloads\techguard
python -m pip install -r .\techguard-municipal\requirements.txt
python .\techguard-municipal\run_server.py
```

Acesse:

```text
http://127.0.0.1:8787
```

## Configuração opcional do Gemini

```powershell
Copy-Item .\techguard-municipal\.env.example .\techguard-municipal\.env
```

Edite `.env` e defina `GEMINI_API_KEY` apenas se quiser habilitar o assistente de chat. O dashboard funciona sem a chave.

## O que a POC demonstra

- Municípios: Blumenau, Joinville e Florianópolis.
- Entrada de sensores simulados em JSONL.
- Validação de payloads com `techguard_alertas`.
- Classificação de risco por limiares.
- Enriquecimento com CEMADEN, ANA/HidroWeb, IBGE, SGB/CPRM e MapBiomas em cache local.
- Nowcasting simplificado a partir de saídas do módulo `urban-flood`.
- Mapa Sentinel-2 L2A recente com RGB, NDVI, NDWI, MNDWI e NDBI reais.
- Alerta CAP-inspired com risco, área, horizonte, severidade, urgência, certeza e instrução.
- Simulador de alerta móvel responsivo.
- Evidências com origem sinalizada: simulado, base oficial em cache ou modelo demonstrativo.
- Botão PT/EN para tradução da interface.
- Assistente Gemini opcional para explicar resultados.

## Prints

![Dashboard operacional](output/playwright/dashboard-overview.png)

![Assistente climático](output/playwright/assistant-widget.png)

![Alerta móvel responsivo](output/playwright/mobile-alert.png)

![Mapa Sentinel MNDWI](output/playwright/sentinel-mndwi.png)

## Pipeline

```mermaid
flowchart LR
  A[JSONL sensores simulados] --> B[Validação techguard_alertas]
  B --> C[Classificação por limiares]
  D[Caches oficiais] --> E[Enriquecimento]
  F[Nowcasting simplificado] --> E
  C --> G[Maior risco por evidência]
  E --> G
  H[Sentinel-2 Earth Search] --> I[Índices RGB/NDVI/NDWI/MNDWI/NDBI]
  G --> J[API local]
  I --> J
  J --> K[Dashboard]
  K --> L[Alerta móvel simulado]
  K --> M[Chat Gemini opcional]
```

## API

- `GET /api/health`
- `GET /api/state`
- `GET /api/municipios`
- `GET /api/municipios/{slug}`
- `GET /api/evidencias`
- `GET /api/spectral-scene?municipio=blumenau`
- `GET /api/spectral-image?municipio=blumenau&modo=mndwi&width=960&height=540`
- `POST /api/processar-cenario`
- `POST /api/chat`

## Testes

```powershell
cd C:\Users\natha\Downloads\techguard\techguard-municipal
python -m unittest discover -s .\tests
```

Validado com:

```text
Ran 7 tests
OK
```

## Limitações

- Sensores são simulados.
- Bases oficiais estão em cache local demonstrativo.
- Nowcasting é simplificado.
- Sentinel-2 usa cena recente disponível, não imagem ao vivo.
- Gemini depende de chave e internet.
- Não é sistema operacional real de Defesa Civil.
