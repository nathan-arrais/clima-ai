# TechGuard Climate AI

Prova de Conceito final do Americas TechGuard para demonstrar um pipeline integrado de dados ambientais, geoespaciais, nowcasting, classificação de risco, alerta móvel simulado, envio opcional por Telegram, sensoriamento orbital Sentinel-2 e assistente de IA aplicado ao clima.

A solução foi preparada para a entrega final **"Apresentação do Pipeline e Demonstração ao Vivo da Prova de Conceito"** do SENAI/SC. O objetivo é demonstrar, ao vivo, um fluxo verificável desde a entrada dos dados até a visualização de um alerta útil para um usuário final em contexto de risco de enchente.

## Sumário

- [Objetivo](#objetivo)
- [Problema e público](#problema-e-público)
- [Versão final para avaliação](#versão-final-para-avaliação)
- [Arquitetura do workspace](#arquitetura-do-workspace)
- [Pipeline ponta a ponta](#pipeline-ponta-a-ponta)
- [Prints da aplicação](#prints-da-aplicação)
- [Dados de entrada](#dados-de-entrada)
- [Processamento e regras de risco](#processamento-e-regras-de-risco)
- [Modelos, IA e serviços](#modelos-ia-e-serviços)
- [Saída e experiência do usuário](#saída-e-experiência-do-usuário)
- [Instalação](#instalação)
- [Configuração de ambiente](#configuração-de-ambiente)
- [Como executar a demonstração](#como-executar-a-demonstração)
- [Testes](#testes)
- [API local](#api-local)
- [Roteiro sugerido para apresentação](#roteiro-sugerido-para-apresentação)
- [Plano de contingência](#plano-de-contingência)
- [Limitações conhecidas](#limitações-conhecidas)
- [Próximos passos](#próximos-passos)
- [Checklist do PDF de entrega](#checklist-do-pdf-de-entrega)

## Objetivo

Demonstrar uma plataforma municipal de inteligência climática capaz de:

- receber leituras ambientais simuladas de sensores LoRa/Meshtastic;
- validar payloads e classificar risco;
- enriquecer o cenário com bases oficiais modeladas em cache local;
- executar um Mini U-RNN (ConvGRU) no próprio servidor para prever lâmina d'água de inundação urbana;
- buscar cenas Sentinel-2 recentes e calcular índices espectrais reais;
- gerar alerta inspirado em CAP com risco, localização, horizonte temporal e instrução;
- exibir o alerta em dashboard responsivo com simulação de celular;
- enviar o alerta por bot do Telegram quando `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID` estiverem configurados;
- permitir perguntas ao assistente Gemini sobre métricas, bases e índices exibidos.

## Problema e público

O problema enfrentado é a dificuldade de consolidar sinais ambientais dispersos em uma informação clara para preparação e resposta a enchentes urbanas.

Público beneficiado:

- Defesa Civil municipal;
- equipes técnicas de prefeitura;
- centros de monitoramento;
- gestores de operação urbana;
- população impactada indiretamente por alertas mais compreensíveis.

Situação de uso:

Uma equipe municipal acompanha um evento de chuva intensa, seleciona o município monitorado, interpreta evidências ambientais e recebe um alerta com nível de risco, área afetada, horizonte de previsão e orientação operacional.

## Versão final para avaliação

- Projeto principal da demonstração: `techguard-municipal/`.
- Documento técnico para defesa perante a banca: `DOCUMENTACAO_TECNICA_PARA_BANCA.md`.
- Entrada de execução: `techguard-municipal/run_server.py`.
- Interface: `http://127.0.0.1:8787`.
- Dados locais principais: `techguard-municipal/data/`.
- Prints da versão final: `techguard-municipal/output/playwright/`.
- Arquivo de dependências: `techguard-municipal/requirements.txt`.
- Exemplo de variáveis de ambiente: `techguard-municipal/.env.example`.
- Testes automatizados: `techguard-municipal/tests/`.

Ao publicar em GitHub ou ambiente equivalente, marque a versão final com uma tag ou release, por exemplo `entrega-final-techguard`, e informe o commit/tag no envio aos avaliadores.

## Arquitetura do workspace

```text
techguard/
  Integracao-LoRa-Meshtastic/
    src/techguard_alertas/
    examples/
    outputs/
    README.md
  Mapa-de-Suscetibilidade-a-Inundacoes/
    mapas/
    rasters/
    relatorio/
    README.md
  urban-flood/
    data_demo/
    outputs/
    urban_flood_urnn_demo.ipynb
    README.md
  techguard-municipal/
    app/
    data/
    static/
    tests/
    output/playwright/
    run_server.py
    requirements.txt
    .env.example
```

Papel dos módulos:

- `Integracao-LoRa-Meshtastic`: validação de payloads, classificação por limiares e geração de mensagens curtas.
- `Mapa-de-Suscetibilidade-a-Inundacoes`: evidências geoespaciais e mapas técnicos usados como referência de suscetibilidade.
- `urban-flood`: experimento de nowcasting inspirado em U-RNN, com métricas e saídas locais. É a origem dos dados de treino e da arquitetura que a aplicação final executa.
- `techguard-municipal`: aplicação web final que integra os dados, expõe API local, renderiza dashboard, mapa operacional, alerta móvel, envio por Telegram e chat de IA.

## Pipeline ponta a ponta

```mermaid
flowchart LR
  A[Leituras JSONL simuladas<br/>LoRa/Meshtastic] --> B[Validação de payloads<br/>techguard_alertas.pipeline]
  B --> C[Classificação por limiares<br/>nível, chuva, taxa de subida]
  D[Caches oficiais modelados<br/>CEMADEN, ANA, IBGE, SGB, MapBiomas] --> E[Enriquecimento municipal]
  F[Mini U-RNN ConvGRU<br/>PyTorch executado no servidor] --> E
  C --> G[Agregação conservadora<br/>maior risco por evidência]
  E --> G
  H[Earth Search STAC<br/>Sentinel-2 L2A] --> I[Rasterio + NumPy<br/>RGB, NDVI, NDWI, MNDWI, NDBI]
  G --> J[API local /api/state]
  I --> K[API local /api/spectral-image]
  J --> L[Dashboard operacional]
  K --> L
  L --> M[Alerta móvel simulado]
  L --> N[Bot Telegram opcional]
  L --> O[Assistente Gemini opcional]
```

Fluxo narrativo da demonstração:

1. O sistema carrega leituras ambientais simuladas em `techguard-municipal/data/leituras_sensores.jsonl`.
2. As leituras são validadas pelo pacote `techguard_alertas`.
3. Cada leitura recebe uma classificação de risco por limiares.
4. O estado municipal é enriquecido com caches locais de fontes oficiais e com a saída do Mini U-RNN executado no servidor.
5. O risco final é calculado de forma conservadora, usando a evidência mais severa.
6. A API local gera o alerta com risco, área, horizonte, severidade, urgência, certeza e instrução.
7. A interface web mostra municípios, mapa, métricas, pipeline, evidências e origem dos dados.
8. O painel mobile simulado exibe uma mensagem compreensível para usuário não especialista.
9. O botão de Telegram pode enviar a mesma mensagem para um celular ou grupo configurado.
10. O mapa operacional busca uma cena Sentinel-2 recente, prioriza menor nuvem local e calcula índices espectrais reais.
11. O assistente de IA responde perguntas sobre métricas, bases e índices usando apenas o contexto do painel.

## Prints da aplicação

### Dashboard operacional

![Dashboard operacional](techguard-municipal/output/playwright/dashboard-overview.png)

### Assistente climático

![Assistente climático](techguard-municipal/output/playwright/assistant-widget.png)

### Interface responsiva e alerta móvel simulado

![Alerta móvel responsivo](techguard-municipal/output/playwright/mobile-alert.png)

### Botão de envio por Telegram

![Envio Telegram](techguard-municipal/output/playwright/telegram-alert-button.png)

### Camada Sentinel-2 MNDWI

![Mapa Sentinel MNDWI](techguard-municipal/output/playwright/sentinel-mndwi.png)

## Dados de entrada

### Sensores simulados

Arquivo: `techguard-municipal/data/leituras_sensores.jsonl`

Campos principais:

- `municipality_slug`
- `device_id`
- `node_name`
- `timestamp`
- `latitude`
- `longitude`
- `sensor_type`
- `sensor_value`
- `unit`
- `battery_percent`
- `rssi_dbm`
- `snr_db`
- `hop_limit`
- `mesh_role`
- `sequence_id`

Exemplo de entrada:

```json
{"municipality_slug":"blumenau","device_id":"tg-blu-ribeirao-01","node_name":"Blumenau - Ribeirão Fortaleza","sensor_type":"nivel_agua","sensor_value":166.3,"unit":"cm"}
```

### Bases oficiais modeladas em cache local

Arquivo: `techguard-municipal/data/municipios.json`

Fontes representadas:

- CEMADEN: chuva observada por pluviômetros automáticos.
- ANA/HidroWeb: nível hidrológico e tendência.
- IBGE: código e recorte municipal.
- SGB/CPRM: suscetibilidade oficial.
- MapBiomas: uso e cobertura do solo.
- Nowcasting U-RNN: profundidade máxima prevista, área alagada e mapa de lâmina d'água gerados pelo Mini U-RNN executado no servidor.

### Sentinel-2

Fonte online:

- `https://earth-search.aws.element84.com/v1/search`
- coleção `sentinel-2-l2a`

Uso na POC:

- busca cenas recentes em uma janela de até 180 dias;
- prioriza cena com menor cobertura de nuvem local no recorte municipal;
- usa banda SCL quando disponível para estimar nuvem local;
- calcula RGB, NDVI, NDWI, MNDWI e NDBI com bandas reais Sentinel-2 L2A.

## Processamento e regras de risco

O processamento combina regras e agregação conservadora:

- validação estrutural dos payloads JSON;
- classificação de risco por tipo de sensor;
- enriquecimento com caches oficiais;
- avaliação de thresholds hidrológicos e urbanísticos;
- agregação por maior risco observado entre as evidências.

Categorias de risco:

- `safe`: seguro;
- `attention`: atenção;
- `alert`: alerta;
- `critical`: crítico.

Principais funções:

- `techguard-municipal/app/core.py`: monta o estado consolidado da aplicação.
- `techguard-municipal/app/core.py::_build_sensor_evidence`: transforma leituras em evidências.
- `techguard-municipal/app/core.py::_build_external_evidence`: adiciona evidências de bases oficiais em cache.
- `techguard-municipal/app/core.py::_build_alert`: gera alerta com localização e horizonte.
- `techguard-municipal/app/core.py::_build_pipeline_steps`: descreve etapas do pipeline.
- `techguard-municipal/app/spectral.py`: busca cenas Sentinel-2 e calcula índices espectrais.

## Modelos, IA e serviços

### Nowcasting

A aplicação final **executa** um modelo neural. Ao subir, o servidor carrega `techguard-municipal/models/urnn_nowcasting.pt` em PyTorch e roda um Mini U-RNN — encoder convolucional, célula ConvGRU e decoder residual, 4.801 parâmetros — em CPU para cada município.

Como funciona a inferência:

1. Os **mapas estáticos** de 128 x 128 são montados por município. Blumenau usa o DEM e o HAND reais de `Mapa-de-Suscetibilidade-a-Inundacoes/rasters/`; Joinville e Florianópolis usam a bacia `location1` do UrbanFlood24 como catchment proxy. Em ambos os casos a impermeabilidade é ajustada para a fração urbana do MapBiomas.
2. A **série de chuva** é construída a partir dos acumulados de 1 h e 24 h do CEMADEN, da leitura de chuva do sensor LoRa e da tendência do rio na ANA, em passos de 10 minutos.
3. O modelo parte de **bacia seca** e faz um rollout autorregressivo: o spin-up reconstrói o estado atual e os passos seguintes cobrem o horizonte do município. A lâmina d'água é consequência da chuva e do terreno, não de um valor pré-escrito.

Saídas expostas no painel e em `/api/nowcasting`:

- profundidade máxima prevista, área alagada e mapa de lâmina d'água em PNG;
- horizonte em minutos e série de chuva usada no forçamento;
- metadados do modelo: parâmetros, tempo de inferência, métricas de validação e origem dos mapas estáticos;
- índice operacional de confiança, heurístico e auditável, que **não** representa acurácia, R² ou probabilidade calibrada.

O treino fica em `techguard-municipal/scripts/train_urnn.py` e usa o subconjunto UrbanFlood24 versionado em `urban-flood/data_demo/processed/`.

### Assistente Gemini

O chat `Clima AI` é opcional. Ele usa a chave `GEMINI_API_KEY` apenas no servidor local e recebe o contexto do painel para responder sobre:

- risco atual;
- métricas;
- bases e origem dos dados;
- índices Sentinel-2;
- limitações da POC.

O assistente foi instruído a não inventar dados e a deixar claro que a solução é demonstrativa quando houver decisão operacional ou emergência.

### Serviços externos

- Earth Search/STAC: usado para Sentinel-2.
- Gemini API: usado apenas se `GEMINI_API_KEY` estiver configurada.
- Telegram Bot API: usada apenas se `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID` estiverem configurados.

Sem `GEMINI_API_KEY`, o dashboard continua funcionando. Sem Telegram configurado, o alerta móvel simulado continua funcionando. Sem internet, os dados locais e a estrutura do alerta continuam demonstráveis, mas a imagem Sentinel, o chat e o envio por Telegram podem falhar ou precisar de evidências previamente capturadas.

## Saída e experiência do usuário

Saídas principais:

- risco geral do conjunto de municípios;
- risco por município;
- área impactada;
- horizonte temporal;
- severidade, urgência e certeza inspiradas em CAP;
- instrução operacional;
- simulação de alerta em celular;
- envio opcional do alerta por Telegram;
- tabela de evidências com origem dos dados;
- mapa Sentinel-2 com índices espectrais;
- chat para explicação das métricas.

Exemplo de mensagem gerada:

```text
Crítico em Blumenau - Ribeirão Fortaleza e entorno do Itajaí-Açu.
Horizonte: 30 min.
Acionar resposta municipal, evitar deslocamentos na área e preparar evacuação preventiva.
```

## Instalação

Requisitos:

- Python 3.10 ou superior;
- acesso ao workspace completo com as pastas `Integracao-LoRa-Meshtastic`, `urban-flood` e `techguard-municipal`;
- internet somente para Sentinel-2, Gemini e Telegram;
- Node.js/npm apenas se for gerar novos prints com Playwright.

Instalação recomendada no Windows PowerShell:

```powershell
cd C:\Users\natha\Downloads\techguard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r .\techguard-municipal\requirements.txt
```

Dependências principais da POC final:

- `numpy`: cálculo numérico dos índices;
- `Pillow`: geração de PNG;
- `rasterio`: leitura de COGs Sentinel-2 e recortes raster;
- `requests`: chamadas HTTP para Earth Search, Gemini e Telegram.

## Configuração de ambiente

Copie o exemplo:

```powershell
Copy-Item .\techguard-municipal\.env.example .\techguard-municipal\.env
```

Edite `.env` para habilitar integrações opcionais. O arquivo `.env.example` deve permanecer sem chaves reais:

```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

Para usar Telegram:

1. Crie um bot pelo `@BotFather`.
2. Copie o token para `TELEGRAM_BOT_TOKEN`.
3. Envie uma mensagem para o bot ou adicione-o ao grupo de destino.
4. Defina `TELEGRAM_CHAT_ID` no `.env`.
5. Reinicie o servidor local e use o botão `Enviar Telegram` no painel `Alerta móvel` ou no card `Alerta ativo`.

Regras de segurança:

- nunca publique `.env`;
- nunca coloque chave real no README, slide, código ou `.env.example`;
- use `.env.example` apenas com nomes de variáveis e valores vazios ou demonstrativos;
- restrinja ou rotacione chaves usadas durante testes.

O arquivo `.gitignore` deste workspace ignora `.env`, `.server.pid`, caches Python e arquivos temporários do Playwright.

## Como executar a demonstração

Na raiz do workspace:

```powershell
cd C:\Users\natha\Downloads\techguard
python .\techguard-municipal\run_server.py
```

Abrir no navegador:

```text
http://127.0.0.1:8787
```

Fluxo recomendado para demonstrar:

1. Abrir o dashboard e mostrar os três municípios monitorados.
2. Selecionar Blumenau, Joinville e Florianópolis.
3. Mostrar o risco, a área e o horizonte temporal.
4. Mostrar o mapa operacional e alternar entre RGB, NDVI, NDWI, MNDWI e NDBI.
5. Mostrar a tabela de evidências e explicar origem simulada/cache/modelo.
6. Mostrar o painel de alerta móvel.
7. Clicar em `Enviar Telegram` para demonstrar o alerta chegando ao celular ou grupo, se o bot estiver configurado.
8. Abrir o assistente `Clima AI` e perguntar sobre risco, bases ou índices.
9. Usar o botão `EN/PT` para demonstrar tradução da página.

## Testes

Executar testes da POC municipal:

```powershell
cd C:\Users\natha\Downloads\techguard\techguard-municipal
python -m unittest discover -s .\tests
```

Resultado validado:

```text
Ran 22 tests
OK
```

Os testes verificam:

- existência dos três municípios;
- alertas e fontes oficiais por cidade;
- remoção da camada antiga HAND da aplicação final;
- pipeline com fontes disponíveis;
- marcação da origem dos dados;
- descrição dos modos espectrais;
- fórmulas de NDVI, MNDWI e NDBI;
- geração da mensagem Telegram a partir do alerta do pipeline;
- carregamento do checkpoint do Mini U-RNN com a arquitetura e a contagem de parâmetros esperadas;
- saída de modelo vivo para os três municípios, com profundidades distintas entre si;
- ordenação: quem tem mais chuva no forçamento recebe mais lâmina d'água prevista;
- determinismo da inferência e ausência da grade numérica na serialização JSON;
- montagem dos mapas estáticos, com DEM próprio em Blumenau e bacia proxy nos demais;
- renderização do mapa de profundidade em PNG;
- caminho de contingência declarado como tal quando o checkpoint é removido.

## API local

Endpoints:

- `GET /api/health`: status da aplicação.
- `GET /api/state`: estado consolidado do dashboard.
- `GET /api/municipios`: lista de municípios e resumo.
- `GET /api/municipios/{slug}`: detalhe de um município.
- `GET /api/evidencias`: índice de evidências e fontes, incluindo a auditoria do modelo de nowcasting.
- `GET /api/nowcasting?municipio=blumenau`: saída do Mini U-RNN com série de chuva, estatísticas de profundidade e metadados do modelo.
- `GET /api/nowcasting-image?municipio=blumenau&width=512&height=512`: mapa de lâmina d'água previsto, em PNG.
- `GET /api/spectral-scene?municipio=blumenau`: metadados da cena Sentinel escolhida.
- `GET /api/spectral-image?municipio=blumenau&modo=mndwi&width=960&height=540`: imagem PNG calculada.
- `POST /api/processar-cenario`: retorna alerta e pipeline para um município.
- `POST /api/chat`: consulta Gemini quando configurado.
- `POST /api/telegram/send`: envia o alerta do município selecionado via Telegram quando configurado.

Exemplo:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8787/api/health
```

## Roteiro sugerido para apresentação

Tempo total recomendado: 10 minutos.

| Tempo | Etapa | Conteúdo |
|---:|---|---|
| 1 min | Problema e usuário | Enchentes urbanas, Defesa Civil e necessidade de decisão clara. |
| 1 min | Proposta de valor | Painel municipal que integra sensores, bases, nowcasting, satélite e alerta. |
| 2 min | Arquitetura e pipeline | Explicar diagrama, dados, processamento, APIs e interface. |
| 2 min | Decisões técnicas | Simulação transparente, cache oficial, maior risco por evidência, Sentinel real recente. |
| 3 min | Demonstração ao vivo | Executar dashboard, selecionar município, alternar índices, mostrar alerta móvel, envio Telegram e chat. |
| 1 min | Resultados e evolução | Mostrar limitações, plano de produção e próximos passos. |

## Plano de contingência

Riscos previsíveis e alternativas:

| Risco | Impacto | Contingência |
|---|---|---|
| Sem internet | Sentinel e Gemini podem falhar | Usar dados locais, API `/api/state`, prints em `output/playwright/` e explicar dependência externa. |
| Earth Search indisponível | Mapa espectral pode não carregar | Mostrar screenshot `sentinel-mndwi.png` e explicar que dados operacionais seguem locais. |
| Gemini indisponível ou sem chave | Chat não responde | Demonstrar dashboard completo sem chat e explicar que assistente é camada opcional. |
| Telegram indisponível ou sem token | Envio real ao celular falha | Usar painel mobile simulado e explicar que o envio externo é opcional. |
| Ambiente Python incompleto | Servidor pode falhar | Instalar `requirements.txt` em venv limpa antes da apresentação. |
| Resolução de tela ruim | Interface pode ficar pequena | Usar zoom do navegador ou viewport desktop; há layout responsivo. |

Dados locais que permitem demonstração sem API externa:

- `techguard-municipal/data/leituras_sensores.jsonl`
- `techguard-municipal/data/municipios.json`
- `Integracao-LoRa-Meshtastic/outputs/`
- `urban-flood/outputs/`
- screenshots em `techguard-municipal/output/playwright/`

## Limitações conhecidas

- Sensores LoRa/Meshtastic são simulados em JSONL local.
- CEMADEN, ANA, IBGE, SGB/CPRM e MapBiomas estão representados por cache local demonstrativo.
- O Mini U-RNN é executado de verdade no servidor, mas foi treinado no UrbanFlood24 e não é uma modelagem hidráulica calibrada para os municípios de Santa Catarina; apenas Blumenau usa DEM e HAND próprios, enquanto Joinville e Florianópolis usam a bacia `location1` como catchment proxy.
- A confiança de nowcasting exibida no painel é um índice operacional heurístico e auditável, não uma probabilidade calibrada.
- Sentinel-2 não é satélite ao vivo; a POC usa a cena recente disponível com menor nuvem local.
- Gemini depende de chave e limite de API.
- Telegram depende de bot, `chat_id`, internet e conversa/grupo de destino previamente autorizado.
- Não há autenticação, auditoria, banco de dados, controle de usuários ou SLA operacional.
- A solução não deve ser usada para decisão real de emergência sem validação, governança e integração oficial com Defesa Civil.

## Próximos passos

Para evoluir para ambiente operacional:

- substituir caches por ingestão controlada das fontes oficiais;
- persistir dados em PostgreSQL/PostGIS;
- agendar coletas e jobs de monitoramento;
- adicionar autenticação e perfis de usuário;
- registrar auditoria de alertas;
- adicionar observabilidade e logs estruturados;
- integrar canais oficiais de alerta;
- substituir o bot demonstrativo por canal oficial auditável de comunicação;
- validar limiares com especialistas locais;
- retreinar o U-RNN com séries de inundação observadas nos próprios municípios, substituindo o UrbanFlood24;
- levantar DEM, impermeabilidade e cadastro de drenagem próprios para Joinville e Florianópolis, eliminando o catchment proxy;
- criar fallback local de cenas Sentinel para demonstrações offline;
- empacotar em Docker ou ambiente reprodutível equivalente.

## Checklist do PDF de entrega

| Requisito | Status | Evidência |
|---|---|---|
| Código-fonte atualizado | Atendido | `techguard-municipal/app`, `static`, `data`, `tests` |
| README com objetivo, arquitetura, requisitos e execução | Atendido | Este README |
| Linguagem, bibliotecas e dependências | Atendido | `requirements.txt` e seção Instalação |
| Arquivo de dependências | Atendido | `techguard-municipal/requirements.txt` |
| Variáveis de ambiente sem chaves reais | Atendido | `techguard-municipal/.env.example` |
| Dados de teste e payloads | Atendido | `data/leituras_sensores.jsonl`, `examples/` e `outputs/` |
| Saídas esperadas | Atendido | alerta, API, prints e testes |
| Branch/tag/commit final | A confirmar no envio final | informar o commit/tag da versão que será apresentada |
| Diagrama do pipeline | Atendido | seção Pipeline ponta a ponta |
| Limitações e próximos passos | Atendido | seções correspondentes |
| Entrada ambiental ou simulada | Atendido | sensores JSONL e caches |
| Processamento, inferência ou classificação | Atendido | validação, thresholds, agregação de risco |
| Saída com risco, localização e horizonte | Atendido | alerta municipal e mobile |
| Mensagem compreensível | Atendido | alerta móvel simulado e mensagem Telegram |
| Interface móvel física ou simulada | Atendido | painel mobile responsivo e envio Telegram opcional para celular/grupo |
| Evidência de pipeline integrado | Atendido | dashboard, API, pipeline exibido e testes |
| Plano de contingência | Atendido | seção Plano de contingência |
| Proteção de credenciais | Atendido | `.env.example` sem chave e `.gitignore` |

## Comandos rápidos

```powershell
cd C:\Users\natha\Downloads\techguard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\techguard-municipal\requirements.txt
python .\techguard-municipal\run_server.py
```

Abrir:

```text
http://127.0.0.1:8787
```

Testar:

```powershell
cd C:\Users\natha\Downloads\techguard\techguard-municipal
python -m unittest discover -s .\tests
```
