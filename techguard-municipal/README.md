# TechGuard Municipal

Aplicação web final da POC TechGuard Climate AI. Este diretório contém o servidor local, API, dashboard, dados de demonstração, mapa Sentinel-2, alerta móvel simulado, envio opcional por Telegram, testes, `requirements.txt`, `.env.example` e prints usados na entrega.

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

## Configuração opcional

```powershell
Copy-Item .\techguard-municipal\.env.example .\techguard-municipal\.env
```

Edite `.env` para habilitar integrações opcionais. O dashboard funciona sem Gemini e sem Telegram, mantendo o alerta móvel simulado como fallback.

## Modelo de nowcasting

O checkpoint `models/urnn_nowcasting.pt` já vem versionado, então a aplicação roda o modelo sem nenhum passo extra. Para retreiná-lo a partir do subconjunto UrbanFlood24 em `../urban-flood/data_demo/processed/`:

```powershell
cd C:\Users\natha\Downloads\techguard\techguard-municipal
python .\scripts\train_urnn.py
```

O treino roda em CPU e leva cerca de 25 minutos. Se o PyTorch não estiver instalado ou o checkpoint estiver ausente, o dashboard continua abrindo, mas a camada de nowcasting cai no valor de contingência de `data/municipios.json` e a interface rotula essa origem explicitamente.

Não coloque chaves reais em `.env.example`; ele é apenas o modelo público de configuração.

Para enviar o alerta a um celular ou grupo pelo Telegram:

1. Crie um bot pelo `@BotFather`.
2. Copie o token para `TELEGRAM_BOT_TOKEN`.
3. Envie uma mensagem para o bot ou adicione o bot a um grupo.
4. Defina o destino em `TELEGRAM_CHAT_ID`.
5. Reinicie o servidor e clique em `Enviar Telegram` no painel `Alerta móvel` ou no card `Alerta ativo`.

Sem essas variáveis, o botão de Telegram mostra erro de configuração e o alerta móvel simulado continua funcionando.

## O que a POC demonstra

- Municípios: Blumenau, Joinville e Florianópolis.
- Entrada de sensores simulados em JSONL.
- Validação de payloads com `techguard_alertas`.
- Classificação de risco por limiares.
- Enriquecimento com CEMADEN, ANA/HidroWeb, IBGE, SGB/CPRM e MapBiomas em cache local.
- **Nowcasting executado ao vivo**: o servidor carrega `models/urnn_nowcasting.pt` em PyTorch e roda um Mini U-RNN (ConvGRU, 4.801 parâmetros) em CPU a cada requisição, produzindo profundidade prevista e mapa de lâmina d'água por município.
- Mapa Sentinel-2 L2A recente com RGB, NDVI, NDWI, MNDWI e NDBI reais.
- Alerta CAP-inspired com risco, área, horizonte, severidade, urgência, certeza e instrução.
- Simulador de alerta móvel responsivo.
- Envio opcional da mesma mensagem do pipeline por bot do Telegram.
- Evidências com origem sinalizada: simulado, base oficial em cache ou modelo executado no servidor.
- Botão PT/EN para tradução da interface.
- Assistente Gemini opcional para explicar resultados.

## Prints

![Dashboard operacional](output/playwright/dashboard-overview.png)

![Assistente climático](output/playwright/assistant-widget.png)

![Alerta móvel responsivo](output/playwright/mobile-alert.png)

![Botão de envio Telegram](output/playwright/telegram-alert-button.png)

![Mapa Sentinel MNDWI](output/playwright/sentinel-mndwi.png)

## Pipeline

```mermaid
flowchart LR
  A[JSONL sensores simulados] --> B[Validação techguard_alertas]
  B --> C[Classificação por limiares]
  D[Caches oficiais] --> E[Enriquecimento]
  F[Mini U-RNN ConvGRU<br/>PyTorch em CPU] --> E
  C --> G[Maior risco por evidência]
  E --> G
  H[Sentinel-2 Earth Search] --> I[Índices RGB/NDVI/NDWI/MNDWI/NDBI]
  G --> J[API local]
  I --> J
  J --> K[Dashboard]
  K --> L[Alerta móvel simulado]
  K --> M[Envio Telegram opcional]
  K --> N[Chat Gemini opcional]
```

## API

- `GET /api/health`
- `GET /api/state`
- `GET /api/municipios`
- `GET /api/municipios/{slug}`
- `GET /api/evidencias`
- `GET /api/nowcasting?municipio=blumenau`
- `GET /api/nowcasting-image?municipio=blumenau&width=512&height=512`
- `GET /api/spectral-scene?municipio=blumenau`
- `GET /api/spectral-image?municipio=blumenau&modo=mndwi&width=960&height=540`
- `POST /api/processar-cenario`
- `POST /api/chat`
- `POST /api/telegram/send`

## Testes

```powershell
cd C:\Users\natha\Downloads\techguard\techguard-municipal
python -m unittest discover -s .\tests
```

Validado com:

```text
Ran 22 tests
OK
```

Os 14 testes novos cobrem a camada de nowcasting: o checkpoint carrega com a arquitetura esperada, os três municípios recebem saída de modelo vivo, as profundidades diferem entre si e acompanham a ordem da chuva do forçamento, a inferência é determinística, o mapa renderiza em PNG e o caminho de contingência se declara como tal quando o checkpoint é removido.

## Limitações

- Sensores são simulados.
- Bases oficiais estão em cache local demonstrativo.
- O Mini U-RNN roda de verdade, mas foi treinado no UrbanFlood24 e não é uma modelagem hidráulica calibrada para os municípios de Santa Catarina. Só Blumenau usa DEM e HAND próprios; Joinville e Florianópolis usam a bacia `location1` como catchment proxy.
- A confiança exibida é um índice operacional heurístico e auditável, não uma probabilidade calibrada.
- Sentinel-2 usa cena recente disponível, não imagem ao vivo.
- Gemini depende de chave e internet.
- Telegram depende de bot, `chat_id` e internet.
- Não é sistema operacional real de Defesa Civil.
