# Documentação Técnica para a Banca

## 1. Visão geral do projeto

O **TechGuard Climate AI** é uma prova de conceito para inteligência climática municipal aplicada a risco de enchentes urbanas. O projeto integra leituras ambientais simuladas, bases oficiais modeladas em cache local, nowcasting gerado por um Mini U-RNN (ConvGRU) executado no próprio servidor, sensoriamento orbital Sentinel-2, classificação de risco, alerta móvel simulado, envio opcional por Telegram e assistente de IA opcional com Gemini.

A proposta não é entregar um sistema operacional real de Defesa Civil, e sim demonstrar um pipeline verificável de ponta a ponta:

```text
entrada de dados -> validação -> classificação -> enriquecimento -> agregação de risco -> alerta -> interface
```

O projeto final para demonstração está em `techguard-municipal/`. Os demais diretórios funcionam como módulos de evidência técnica ou componentes reaproveitados:

| Diretório | Papel no projeto |
|---|---|
| `techguard-municipal/` | Aplicação web final, API local, dashboard, mapa Sentinel-2, alerta móvel, Telegram e chat Gemini. |
| `Integracao-LoRa-Meshtastic/` | Simulação de sensores, payload JSON, validação, limiares e geração de mensagens de alerta. |
| `urban-flood/` | Experimento de nowcasting de inundação urbana inspirado em U-RNN, com métricas e figuras. Fornece a arquitetura e os dados de treino do modelo que a aplicação final executa. |
| `Mapa-de-Suscetibilidade-a-Inundacoes/` | Estudo geoespacial de suscetibilidade com HAND para Blumenau/SC. |

## 2. Problema abordado

Em eventos de chuva intensa, uma prefeitura ou Defesa Civil precisa transformar muitos sinais técnicos em uma decisão compreensível: qual área está em risco, com qual severidade, em qual horizonte de tempo e qual orientação deve ser enviada.

O projeto ataca esse problema com uma arquitetura demonstrativa que combina:

- sensores ambientais simulados, representando uma futura rede LoRa/Meshtastic;
- bases oficiais em cache, usadas para contextualizar o município;
- um Mini U-RNN executado no servidor, que gera a profundidade prevista usada como evidência adicional;
- imagens Sentinel-2 recentes, usadas para inspeção visual e índices espectrais;
- uma regra de risco simples, auditável e conservadora;
- um dashboard municipal com alerta operacional e mensagem para celular.

## 3. Como o sistema funciona

O fluxo implementado é:

1. O servidor local carrega `techguard-municipal/data/leituras_sensores.jsonl`.
2. Cada payload é validado pelo módulo `techguard_alertas.validacao`.
3. O módulo `techguard_alertas.classificacao` aplica limiares por tipo de sensor.
4. O estado municipal é enriquecido com `techguard-municipal/data/municipios.json`.
5. O Mini U-RNN é executado para o município: `app/nowcasting.py` monta os mapas estáticos e a série de chuva e roda o rollout em PyTorch, produzindo a profundidade prevista.
6. As evidências de sensores, CEMADEN, ANA/HidroWeb, IBGE, SGB/CPRM, MapBiomas e nowcasting são reunidas.
7. O risco final de cada município é definido pela maior severidade observada entre as evidências.
8. A API local expõe o estado consolidado.
9. O dashboard apresenta municípios, KPIs, evidências, mapa de profundidade do U-RNN, mapa Sentinel-2, alerta e pipeline.
10. O usuário pode enviar a mensagem do alerta por Telegram, se o bot estiver configurado.
11. O usuário pode perguntar ao assistente Gemini sobre risco, métricas, fontes e índices, se a chave estiver configurada.

## 4. Arquitetura técnica da aplicação final

O módulo `techguard-municipal/` usa uma arquitetura simples e local:

| Camada | Arquivos principais | Responsabilidade |
|---|---|---|
| Servidor HTTP | `app/server.py` | Servir HTML/CSS/JS, APIs JSON, imagens espectrais, chat e Telegram. |
| Núcleo de risco | `app/core.py` | Carregar dados, montar evidências, calcular risco, gerar alerta e pipeline. |
| Dados | `data/municipios.json`, `data/leituras_sensores.jsonl` | Cenários municipais, fontes oficiais em cache e leituras simuladas. |
| Nowcasting neural | `app/nowcasting.py`, `app/urnn_model.py`, `models/urnn_nowcasting.pt` | Carregar os pesos, montar mapas estáticos e série de chuva por município, executar o rollout do Mini U-RNN e renderizar o mapa de profundidade. |
| Treino do modelo | `scripts/train_urnn.py` | Treinar o Mini U-RNN no subconjunto UrbanFlood24 e gravar o checkpoint com escalas e métricas. |
| Sensoriamento orbital | `app/spectral.py` | Buscar cenas Sentinel-2 L2A e calcular RGB, NDVI, NDWI, MNDWI e NDBI. |
| Interface | `static/index.html`, `static/styles.css`, `static/app.js` | Dashboard responsivo, mapa, alerta móvel, evidências, Telegram e chat. |
| Testes | `tests/test_core.py` | Verificações automatizadas de estado, fontes, índices e Telegram. |

O servidor é executado por `techguard-municipal/run_server.py` e abre a aplicação em:

```text
http://127.0.0.1:8787
```

## 5. Fontes de dados e para que servem

O projeto diferencia claramente dados simulados, dados oficiais em cache, modelo executado no servidor e serviços externos.

| Fonte | Tipo no projeto | Para que serve | Observação |
|---|---|---|---|
| Sensores LoRa/Meshtastic | Simulado em JSONL local | Representar leituras de nível de água, chuva, taxa de subida, umidade e telemetria. | Não há sensor físico conectado nesta POC. |
| CEMADEN | Base oficial em cache local | Chuva observada por pluviômetros automáticos. | Usado como evidência de chuva recente. |
| ANA/HidroWeb | Base oficial em cache local | Nível hidrológico, rio/canal monitorado e tendência. | Usa limiares por município no próprio JSON. |
| IBGE | Base oficial em cache local | Código e recorte municipal. | Não aumenta risco; serve para vincular alerta ao território correto. |
| SGB/CPRM | Base oficial em cache local | Classe de suscetibilidade à inundação. | Contribui para o risco conforme classe dominante. |
| MapBiomas | Base oficial em cache local | Uso e cobertura do solo, principalmente percentual de área urbanizada. | Urbanização maior aumenta suscetibilidade operacional. |
| Nowcasting U-RNN | Modelo executado no servidor | Profundidade máxima prevista, área alagada, mapa de lâmina d'água e horizonte. | O Mini U-RNN é carregado de `models/urnn_nowcasting.pt` em PyTorch e roda em CPU a cada requisição. Treinado no UrbanFlood24, não calibrado para os municípios. |
| Sentinel-2 L2A via Earth Search | Serviço externo online | Imagem recente e índices espectrais reais. | Não é imagem ao vivo; seleciona cena recente com menor nuvem local. |
| Gemini API | Serviço externo opcional | Explicar dados, métricas e evidências do painel. | Não decide risco e não deve inventar dados. |
| Telegram Bot API | Serviço externo opcional | Enviar o alerta para celular ou grupo. | O painel mobile simulado funciona mesmo sem Telegram. |

## 6. Payload dos sensores

As leituras simuladas seguem um contrato JSON legível. Campos principais:

| Campo | Função |
|---|---|
| `municipality_slug` | Liga a leitura a um município do dashboard. |
| `device_id` | Identificador do nó sensor. |
| `node_name` | Nome legível do ponto monitorado. |
| `timestamp` | Data/hora em formato ISO 8601. |
| `latitude`, `longitude` | Localização da leitura. |
| `sensor_type` | Tipo da medição, como `nivel_agua` ou `chuva_acumulada`. |
| `sensor_value` | Valor medido. |
| `unit` | Unidade, como `cm`, `mm/h`, `cm/min` ou `%`. |
| `source` | Origem da leitura. |
| `battery_percent`, `rssi_dbm`, `snr_db` | Telemetria simulada de operação/comunicação. |
| `hop_limit`, `mesh_role`, `sequence_id` | Campos inspirados em rede mesh. |

A validação exige objeto JSON, campos obrigatórios, texto não vazio, timestamp ISO 8601, latitude entre -90 e 90, longitude entre -180 e 180 e valor numérico para `sensor_value`.

## 7. Níveis de risco

O projeto usa quatro níveis:

| Código | Rótulo | Peso ordinal |
|---|---:|---:|
| `safe` | Seguro | 0 |
| `attention` | Atenção | 1 |
| `alert` | Alerta | 2 |
| `critical` | Crítico | 3 |

Esses pesos não são pesos estatísticos de fonte. Eles são apenas uma escala ordinal para comparar severidades e escolher o maior risco.

## 8. Limiares dos sensores simulados

Os limiares estão em `Integracao-LoRa-Meshtastic/src/techguard_alertas/classificacao.py`.

| Sensor | Seguro | Atenção | Alerta | Crítico |
|---|---:|---:|---:|---:|
| `nivel_agua` | `< 60 cm` | `>= 60 cm` | `>= 100 cm` | `>= 150 cm` |
| `chuva_acumulada` | `< 10 mm/h` | `>= 10 mm/h` | `>= 30 mm/h` | `>= 50 mm/h` |
| `taxa_subida` | `< 2 cm/min` | `>= 2 cm/min` | `>= 5 cm/min` | `>= 10 cm/min` |
| `umidade_solo` | `< 55%` | `>= 55%` | `>= 75%` | `>= 90%` |

Se um tipo de sensor desconhecido chegar ao classificador, o sistema retorna `attention`. Essa escolha é conservadora: não ignora o dado, mas também não o trata como crítico sem regra definida.

## 9. Limiares hidrológicos da ANA/HidroWeb

Os limiares de nível hidrológico são configurados por município em `techguard-municipal/data/municipios.json`.

| Município | Corpo hídrico | Atenção | Alerta | Crítico | Leitura do cenário |
|---|---|---:|---:|---:|---:|
| Blumenau | Rio Itajaí-Açu | `2,8 m` | `3,4 m` | `4,0 m` | `4,15 m` |
| Joinville | Rio Cachoeira | `2,2 m` | `2,7 m` | `3,2 m` | `2,65 m` |
| Florianópolis | Canal do Itacorubi | `1,6 m` | `2,1 m` | `2,6 m` | `1,85 m` |

A regra aplicada é:

```text
se valor >= crítico  -> critical
se valor >= alerta   -> alert
se valor >= atenção  -> attention
caso contrário       -> safe
```

## 10. Limiares de fontes externas e derivadas

Além dos sensores, o projeto usa regras simples para transformar fontes externas em evidências de risco.

| Evidência | Regra |
|---|---|
| CEMADEN, chuva em 1 hora | Usa os mesmos limiares de `chuva_acumulada`: 10, 30 e 50. |
| SGB/CPRM, suscetibilidade | "Muito alta" ou "crítica" vira `critical`; "alta" vira `alert`; "média" vira `attention`; demais classes viram `safe`. |
| MapBiomas, área urbanizada | `>= 35%` atenção; `>= 55%` alerta; `>= 75%` crítico. |
| Nowcasting, profundidade máxima prevista pelo U-RNN | `>= 0,05 m` atenção; `>= 0,12 m` alerta; `>= 0,25 m` crítico. São faixas usuais de lâmina d'água em inundação urbana: 0,05 m marca o início do alagamento, 0,12 m já oferece risco a pedestres e 0,25 m compromete a circulação de veículos. Os limiares não mudaram com a entrada do modelo; o que mudou foi a origem do número. |
| IBGE | Sempre `safe`, pois funciona como referência territorial, não como gatilho de risco. |

## 11. Como o risco final é definido

O risco final do município é definido por **agregação conservadora**:

```text
risco_final = maior risco observado entre todas as evidências
```

Na prática, o sistema pega todas as evidências do município e escolhe o maior nível pelo peso ordinal:

```text
safe = 0, attention = 1, alert = 2, critical = 3
```

Exemplo: se sensores indicam `alert`, ANA indica `attention`, MapBiomas indica `alert` e nowcasting indica `critical`, o risco final será `critical`.

Essa escolha foi adotada porque, em alerta ambiental, uma média ponderada poderia esconder uma evidência severa. Para uma prova de conceito de risco, é mais defensável destacar a evidência mais grave e explicar sua origem.

## 12. Peso das fontes de informação

O projeto **não usa peso estatístico por fonte**, como "CEMADEN vale 40%" ou "sensor vale 20%". Todas as fontes entram como evidências classificadas em uma escala comum de risco.

O único peso explícito no código é o peso ordinal de severidade:

| Risco | Peso |
|---|---:|
| Seguro | 0 |
| Atenção | 1 |
| Alerta | 2 |
| Crítico | 3 |

Esse peso é usado para:

- comparar níveis de risco;
- definir o maior risco do município;
- definir o risco geral do painel;
- selecionar evidências relevantes para a descrição do alerta.

Se a banca perguntar por que não usar média ponderada, a resposta é: a POC prioriza transparência e segurança operacional. Em versões futuras, pesos por fonte poderiam ser calibrados com histórico real, confiabilidade de sensor, qualidade da estação, atraso da leitura e validação da Defesa Civil.

## 13. Resultado de risco por município no cenário atual

Com os dados atuais de `municipios.json` e `leituras_sensores.jsonl`, o cenário demonstrativo fica assim:

| Município | Risco final | Principais fatores |
|---|---|---|
| Blumenau | Crítico | Sensor de nível em `166,3 cm`, chuva em `65,1 mm/h`, taxa de subida em `11,2 cm/min`, CEMADEN em `62 mm`, ANA em `4,15 m` e nowcasting do U-RNN em `0,889 m`. |
| Joinville | Crítico | Sensor de nível em `127,2 cm`, chuva em `40,4 mm/h`, taxa de subida em `6,3 cm/min`, CEMADEN em `44 mm`, SGB/CPRM com classe alta, MapBiomas com `63%` de área urbanizada e nowcasting do U-RNN em `0,306 m`. |
| Florianópolis | Alerta | Umidade do solo em `76%`, CEMADEN em `27 mm`, ANA em `1,85 m`, SGB/CPRM com classe média, MapBiomas com `52%` de área urbanizada e nowcasting do U-RNN em `0,131 m`. |

O risco geral do painel é o maior risco entre os municípios. Como Blumenau está em `critical`, o risco geral também é `Crítico`.

### 13.1 Saída completa do modelo no cenário atual

| Município | Chuva no forçamento | Profundidade prevista | Pico de célula | Área alagada | Confiança | Inferência | Mapas estáticos |
|---|---:|---:|---:|---:|---:|---:|---|
| Blumenau | 106,2 mm | 0,889 m | 0,967 m | 7,3% | 79,8% | ~50 ms | DEM e HAND próprios |
| Joinville | 83,0 mm | 0,306 m | 0,907 m | 10,3% | 75,7% | ~51 ms | Bacia proxy |
| Florianópolis | 57,3 mm | 0,131 m | 0,372 m | 2,9% | 76,7% | ~55 ms | Bacia proxy |

A profundidade prevista acompanha a ordem da chuva do forçamento, o que confirma que o dado de cada município realmente chega ao modelo. Blumenau tem a maior confiança porque é o único com DEM e HAND próprios.

### 13.2 O que mudou ao trocar o valor fixo pelo modelo

Antes, o bloco de nowcasting trazia `0,32 m`, `0,18 m` e `0,08 m` escritos à mão em `municipios.json`. Com o modelo no circuito, os valores passaram a `0,889 m`, `0,306 m` e `0,131 m`.

A consequência é que **Joinville subiu de `Alerta` para `Crítico`**, porque `0,306 m` ultrapassa o limiar de `0,25 m`. Isso não é um efeito colateral indesejado: é exatamente o que significa colocar um modelo para decidir. Os limiares de profundidade não foram alterados para preservar o cenário anterior; o cenário foi atualizado para refletir a saída real do modelo.

Blumenau permanece `Crítico` de qualquer forma, porque os próprios sensores já a colocam nesse nível: `166,3 cm` de nível de água e `11,2 cm/min` de taxa de subida ultrapassam os limiares críticos independentemente do nowcasting.

As profundidades são mais altas que os valores fixos anteriores. O motivo é que o forçamento representa eventos severos — 106 mm de chuva em 150 minutos, no caso de Blumenau — e a bacia de treino do UrbanFlood24 é um catchment urbano bastante impermeável. Esses números descrevem a resposta desse tipo de bacia à chuva observada no município, e não uma cota de inundação calibrada para o Itajaí-Açu.

## 14. Geração do alerta

O alerta é inspirado no padrão CAP, mas não é um CAP oficial completo. Ele inclui:

- identificador;
- evento;
- risco;
- área;
- descrição;
- instrução operacional;
- data/hora de início;
- data/hora de expiração;
- horizonte em minutos;
- severidade;
- urgência;
- certeza;
- mensagem mobile.

Mapeamento CAP simplificado:

| Risco | Severidade | Urgência | Certeza |
|---|---|---|---|
| `safe` | Minor | Expected | Possible |
| `attention` | Moderate | Expected | Possible |
| `alert` | Severe | Expected | Likely |
| `critical` | Extreme | Immediate | Likely |

As instruções são específicas por município e por nível de risco, configuradas em `municipios.json`.

## 15. Modelo utilizado para nowcasting na aplicação final

A aplicação final **executa um modelo neural**. Quando o servidor sobe, `techguard-municipal/app/nowcasting.py` carrega os pesos de `techguard-municipal/models/urnn_nowcasting.pt` em PyTorch e roda um **Mini U-RNN** (encoder convolucional + célula ConvGRU + decoder residual, 4.801 parâmetros) em CPU para cada município, a cada construção do estado do painel.

A resposta para a banca é: **o Mini U-RNN roda ao vivo na aplicação final**, carregado de um checkpoint versionado e executado a cada requisição.

### 15.1 O que entra no modelo

**Mapas estáticos (3 canais, grade 128 x 128).** Montados por município em `build_static_stack`:

| Município | Relevo | Impermeabilidade | Drenagem |
|---|---|---|---|
| Blumenau | DEM próprio `dem_blumenau_utm22s.tif`, recorte de 4 km centrado no município | Derivada do HAND próprio `hand_blumenau.tif`: fundo de vale conectado à drenagem recebe peso maior, ajustado para a fração urbana do MapBiomas | Estimada da impermeabilidade, na razão observada na bacia de treino |
| Joinville | Relevo da bacia `location1` do UrbanFlood24 (catchment proxy) | Impermeabilidade da `location1`, ajustada para a fração urbana do MapBiomas | Bocas de lobo da `location1` |
| Florianópolis | Idem Joinville | Idem Joinville | Idem Joinville |

O ajuste para a fração urbana usa correção gama, que preserva quais células são mais impermeáveis que as outras e altera apenas a intensidade global. A origem de cada canal é devolvida no campo `static_maps` da API e exibida na interface: o uso de bacia proxy é declarado, nunca escondido.

**Série de chuva.** Construída em `build_rainfall_forcing` a partir de dados que já existem no estado, em passos de 10 minutos:

- 12 passos de **spin-up** cobrindo 120 minutos. A hora anterior à última usa a chuva de fundo derivada do acumulado de 24 h do CEMADEN, `(rain_24h - rain_1h) / 23`; a última hora usa a intensidade observada agora;
- passos de **previsão** cobrindo `horizon_minutes`, mantendo a intensidade atual corrigida por um fator de tendência do rio informado pela ANA (elevação 1,15; elevação lenta 1,05; estável 1,0; recuo 0,9).

A intensidade atual é a **maior** entre o acumulado de 1 h do CEMADEN e a leitura de chuva do sensor LoRa, seguindo a mesma agregação conservadora usada no resto do pipeline. A série completa é devolvida na API, em `forcing.series_mm_per_step`, para auditoria.

**Condição inicial.** Bacia seca. Os passos de spin-up são o que constrói a lâmina d'água, de modo que a profundidade prevista é consequência da chuva e do terreno daquele município, e não de um estado inicial escolhido.

### 15.2 O que sai do modelo

| Campo | Significado |
|---|---|
| `max_depth_m` | Percentil 99,5 da grade prevista no fim do horizonte. O percentil evita que uma única célula de sumidouro domine o alerta operacional. |
| `peak_cell_depth_m` | Máximo absoluto da grade, para referência. |
| `flooded_area_percent` | Fração de células acima de 0,05 m. |
| `horizon_minutes` | Horizonte do município. |
| `confidence_percent` | Índice operacional heurístico, detalhado em 15.3. |
| `model` | Nome, arquitetura, parâmetros, tempo de inferência, checkpoint e métricas de validação. |
| mapa PNG | Lâmina d'água prevista, servida por `GET /api/nowcasting-image`. |

### 15.3 O índice de confiança

O `confidence_percent` **não é acurácia, não é R², não é probabilidade calibrada e não é resultado de validação estatística**. É um índice operacional heurístico, calculado por uma fórmula declarada e com os quatro componentes expostos na API:

```text
confiança = 0,5 x habilidade + 0,2 x domínio + 0,2 x aderência do forçamento + 0,1 x estabilidade
```

| Componente | O que mede |
|---|---|
| Habilidade | R² do modelo no rollout autorregressivo sobre os eventos de teste, lido do checkpoint. |
| Domínio dos mapas | 1,0 quando o município tem DEM e HAND próprios; 0,8 quando usa catchment proxy. |
| Aderência do forçamento | Cai quando a chuva total do forçamento ultrapassa a maior chuva acumulada vista no treino. |
| Estabilidade do rollout | Cai quando a previsão ainda está mudando rápido no fim do horizonte. |

Cada componente aparece em `confidence.components`, então a banca pode auditar de onde veio o número.

### 15.4 Caminho de contingência

Se o PyTorch não estiver instalado ou o checkpoint estiver ausente, a aplicação ainda abre. Nesse caso `run_nowcast` levanta `NowcastUnavailable`, e o painel cai no valor de `official_cache.nowcasting_fallback` de `municipios.json`. Esse caminho **nunca é apresentado como saída de modelo**: o campo `is_live_model` fica `False`, a evidência recebe o rótulo "Valor de contingência" e a interface exibe um aviso explícito.

Essa é também a forma de provar ao vivo que o modelo está no circuito: renomear `models/urnn_nowcasting.pt`, **reiniciar o servidor** e recarregar o painel. Os pesos são carregados uma única vez por processo, então a troca de rótulo só aparece após o reinício. Verificado: sem o checkpoint, `/api/state` passa a devolver `nowcasting_status.available: false` com o motivo, os três municípios voltam aos valores de contingência (0,32 m, 0,18 m e 0,08 m) e `/api/nowcasting-image` responde HTTP 503.

### 15.5 Relação com o módulo de pesquisa

O diretório `urban-flood/` continua sendo o experimento que justifica tecnicamente a escolha. Ele implementa e compara versões simplificadas de nowcasting de inundação urbana inspiradas no U-RNN. A arquitetura que a aplicação executa vem dele, e os dados de treino são o subconjunto UrbanFlood24 versionado em `urban-flood/data_demo/processed/`.

O U-RNN foi escolhido como referência porque o problema de inundação urbana é espaço-temporal:

- depende do mapa anterior de inundação;
- depende da chuva ao longo do tempo;
- depende de características fixas da cidade, como relevo, impermeabilidade e drenagem;
- precisa preservar padrões espaciais, como canais, áreas baixas e manchas de alagamento;
- precisa de memória temporal para prever os próximos passos.

Por isso, uma arquitetura recorrente convolucional é adequada: as convoluções capturam padrões espaciais e o componente recorrente mantém informação temporal.

## 16. Arquitetura dos modelos testados no experimento

No notebook de pesquisa em `urban-flood/`, foram comparadas quatro abordagens. Delas, uma foi para produção.

| Abordagem | Usada ao vivo no dashboard? | Tipo | Função |
|---|---|---|---|
| Persistência | Não | Baseline | Assume que o próximo mapa será igual ao mapa anterior. |
| Regressão residual | Não | Baseline estatístico | Aprende uma correção simples usando inundação anterior, chuva e chuva acumulada. |
| **Mini U-RNN** | **Sim** | Rede neural compacta | Encoder convolucional, ConvGRU e decoder residual. É o modelo carregado e executado pelo servidor. |
| U-RNN Lite U-like | Não | Rede neural maior | Encoder-decoder em formato de U, ConvGRU no gargalo e conexões de atalho. Mantido no notebook como comparação. |

Se alguém perguntar "qual U-RNN está em produção nesta POC?", a resposta é: **o Mini U-RNN**, com 4.801 parâmetros, carregado de `models/urnn_nowcasting.pt`. O Mini U-RNN foi escolhido por ser compacto o bastante para rodar em milissegundos em CPU, mantendo a parte recorrente convolucional que caracteriza o U-RNN.

### 16.1 Regime de treino: por que não é teacher forcing

Esta é a decisão técnica mais importante da integração, e vale explicá-la à banca.

O notebook original treina com **teacher forcing**: a cada passo o modelo recebe o mapa de inundação observado e prevê o próximo. Essa tarefa é adequada para medir erro passo a passo, mas **não é a tarefa que a aplicação executa**. No dashboard não existe mapa observado futuro: o modelo parte de uma condição inicial e precisa propagar a própria previsão ao longo do horizonte.

Um modelo treinado com teacher forcing aprende que a melhor resposta é praticamente repetir o mapa anterior, já que entre dois instantes de 10 minutos a inundação muda pouco. Colocado em rollout autorregressivo a partir de bacia seca, ele fica **insensível à chuva**: multiplicar a intensidade por oito muda a profundidade prevista na terceira casa decimal. Isso foi verificado antes da integração e inviabilizaria a camada de nowcasting, porque os três municípios sairiam com o mesmo número.

Por isso `scripts/train_urnn.py` treina em **rollout autorregressivo**: o modelo realimenta a própria saída ao longo de uma janela temporal e é penalizado pela trajetória inteira. Metade das amostras parte do início do evento, com a bacia seca, exatamente como na inferência. É assim que ele aprende a relação entre chuva acumulada, terreno e formação de lâmina d'água.

Consequência honesta: as duas famílias de métricas medem tarefas diferentes e não são comparáveis entre si. As duas são calculadas, gravadas no checkpoint e reportadas na seção 17.

Entradas dos modelos neurais:

- mapa de inundação anterior;
- chuva do passo temporal;
- chuva acumulada;
- mapas estáticos: DSM/relevo, impermeabilidade e manholes.

Saída:

- mapa previsto de profundidade de inundação para o próximo passo.

Características da implementação:

| Item | Valor |
|---|---:|
| Local usado | `location1` |
| Eventos de treino | 8 |
| Eventos de teste | 4 |
| Passos temporais originais | 360 passos de 1 minuto |
| Passos usados no experimento | 36 passos de 10 minutos |
| Grade usada | `128 x 128` |
| Dispositivo | CPU |
| Regime de treino do modelo em produção | Rollout autorregressivo |
| Passos de gradiente | 1.500 |
| Otimizador | Adam com decaimento cosseno |
| Taxa de aprendizado | `3e-3` decaindo até `1e-4` |
| Função de perda | MSE ponderado, com peso 5x para células molhadas |
| Recorte de gradiente | `1,0` |
| Semente | 42 |
| Parâmetros do Mini U-RNN | 4.801 |
| Parâmetros do U-RNN Lite U-like | 62.673 |
| Tempo de treinamento | 23,4 min |

Os modelos preveem uma correção residual sobre o mapa anterior. Essa decisão é coerente com nowcasting de curto prazo, porque a inundação entre instantes próximos costuma ter alta continuidade temporal.

## 17. Métricas do modelo em produção

As métricas abaixo são do checkpoint que a aplicação executa, gravadas dentro do próprio `models/urnn_nowcasting.pt` e expostas em `GET /api/evidencias`. Todas foram medidas nos 4 eventos de teste, que não participaram do treino.

### 17.1 Rollout autorregressivo: a tarefa que a aplicação executa

Esta é a métrica que importa para o dashboard. O modelo parte da condição inicial do evento e propaga a própria previsão pelos 35 passos seguintes, sem nunca ver o mapa observado.

| Modelo | MAE (m) | RMSE (m) | R² | MAE em células molhadas (m) |
|---|---:|---:|---:|---:|
| Persistência | 0,02188 | 0,10030 | **-0,04996** | — |
| **Mini U-RNN** | **0,01995** | **0,05642** | **0,66774** | 0,09230 |

Interpretação:

- A persistência **falha** nesta tarefa. Seu R² é negativo, ou seja, prever "o mapa não muda" é pior do que prever a média. É esperado: ao longo de 35 passos a inundação muda muito.
- O Mini U-RNN reduz o RMSE em 44% em relação à persistência e alcança R² de 0,668. Ele aprendeu de fato a relação entre chuva acumulada, terreno e formação de lâmina d'água.
- É por isso que o modelo pode ser levado para dentro da aplicação: nesta tarefa ele tem valor real, não apenas demonstrativo.

### 17.2 Teacher forcing: comparação com o notebook

Métrica passo a passo, em que o modelo recebe o mapa observado a cada passo. Serve para comparar com `urban-flood/outputs/metricas.csv`.

| Modelo | MAE (m) | RMSE (m) | R² | MAE em células molhadas (m) |
|---|---:|---:|---:|---:|
| Persistência | 0,00210 | 0,01300 | 0,98237 | 0,01678 |
| Regressão residual (notebook) | 0,00310 | 0,01272 | 0,98312 | 0,01598 |
| Mini U-RNN do notebook, 20 épocas | 0,00298 | 0,01349 | 0,98100 | 0,01765 |
| U-RNN Lite U-like do notebook | 0,00334 | 0,01349 | 0,98101 | 0,01776 |
| **Mini U-RNN em produção** | 0,00312 | **0,01239** | **0,98399** | **0,01576** |

Interpretação:

- O modelo em produção tem o **melhor RMSE e o melhor R²** da tabela, superando inclusive a regressão residual, que era a melhor abordagem do notebook.
- Ou seja: treinar para a tarefa correta (rollout autorregressivo) também melhorou o desempenho na métrica passo a passo. Não houve troca de uma coisa pela outra.
- A persistência continua com o melhor MAE simples, o que é esperado: entre dois passos de 10 minutos, a maior parte da grade realmente não muda, e o MAE é dominado por essas células secas.

**Cuidado ao comparar:** as duas tabelas medem tarefas diferentes e os números **não são comparáveis entre si**. Um RMSE de 0,0564 m no rollout não é "pior" que 0,0124 m no teacher forcing; são erros de previsões com horizontes completamente diferentes.

## 18. Métricas de treinamento

O Mini U-RNN em produção foi treinado em CPU, em regime de rollout autorregressivo.

| Item | Valor |
|---|---:|
| Passos de gradiente | 1.500 |
| Eventos por lote | 4 |
| Janela de rollout | 18 passos |
| Otimizador | Adam com decaimento cosseno |
| Taxa de aprendizado | 3e-3 decaindo até 1e-4 |
| Recorte de gradiente | 1,0 |
| Perda ponderada inicial | 0,02548 |
| Perda ponderada final, média dos últimos 100 passos | 0,00824 |
| Tempo de treinamento | 1.406 s (23,4 min) |
| Tamanho do checkpoint | 25,9 KB |

A perda cai por um fator de 3 ao longo do treino, ao contrário do experimento original com teacher forcing, em que ela praticamente não se movia (0,000682 para 0,000678 em 20 épocas). O motivo é que, em teacher forcing, o modelo residual já começa muito próximo do alvo, e sobra pouco sinal de aprendizado. No rollout autorregressivo há erro real a corrigir desde o primeiro passo.

Vale notar que as "20 épocas" do notebook eram, na prática, **20 passos de gradiente**, porque o treino era full-batch: uma única atualização por época. Para 4.801 parâmetros isso é quase nada, o que explica por que aquele modelo permanecia essencialmente igual à inicialização.

## 19. Sensoriamento orbital Sentinel-2

O módulo `techguard-municipal/app/spectral.py` busca cenas Sentinel-2 L2A no Earth Search/STAC.

Parâmetros principais:

| Parâmetro | Valor |
|---|---:|
| Coleção | `sentinel-2-l2a` |
| Janela de busca | Até 180 dias |
| Cobertura máxima de nuvem global inicial | 70% |
| Limite de cenas avaliadas | 18 |
| Alvo de nuvem local | Até 20% |
| Raio de recorte | 9 km |
| Tamanho padrão da imagem | `960 x 540` |

A estratégia não é pegar necessariamente a cena mais recente. O sistema procura uma cena recente com melhor visibilidade local, usando a banda SCL quando disponível para estimar nuvens no recorte do município.

Índices calculados:

| Modo | Fórmula | Bandas Sentinel-2 | Uso |
|---|---|---|---|
| RGB | Composição visual | B04, B03, B02 | Visualização natural. |
| NDVI | `(NIR - Red) / (NIR + Red)` | B08, B04 | Vigor de vegetação. |
| NDWI | `(Green - NIR) / (Green + NIR)` | B03, B08 | Água superficial. |
| MNDWI | `(Green - SWIR) / (Green + SWIR)` | B03, B11 | Água em área urbanizada. |
| NDBI | `(SWIR - NIR) / (SWIR + NIR)` | B11, B08 | Superfície construída. |

## 20. Mapa de suscetibilidade HAND

O diretório `Mapa-de-Suscetibilidade-a-Inundacoes/` contém um estudo técnico separado para Blumenau/SC com metodologia HAND.

HAND significa *Height Above Nearest Drainage*, ou altura acima da drenagem mais próxima. A ideia é estimar quais áreas estão mais próximas verticalmente da rede de drenagem e, portanto, mais suscetíveis à inundação.

Classes usadas:

| Classe | Limiar HAND |
|---|---:|
| Alta | `HAND <= 5 m` |
| Média | `5 m < HAND <= 15 m` |
| Baixa | `15 m < HAND <= 40 m` |
| Muito baixa | `HAND > 40 m` |

Esse mapa representa suscetibilidade, não risco completo. Risco completo exigiria também exposição, vulnerabilidade e impactos potenciais.

Observação importante: a camada HAND própria não é exposta como fonte ativa no dashboard municipal final. O teste `test_hand_layer_is_not_exposed` garante que a aplicação final não apresenta essa camada como evidência operacional ativa.

## 21. Assistente Gemini

O assistente `Clima AI` é opcional e só funciona se `GEMINI_API_KEY` estiver configurada no ambiente local.

Papel do Gemini:

- explicar risco atual;
- explicar fontes e origem dos dados;
- explicar índices Sentinel-2;
- responder perguntas sobre métricas e evidências do painel.

Limitações impostas ao assistente:

- deve responder em português do Brasil ou inglês conforme a interface;
- deve usar somente o contexto enviado pelo painel;
- não deve inventar dados;
- não deve afirmar que sensores simulados ou bases em cache são tempo real;
- deve avisar que decisões de emergência precisam seguir Defesa Civil e protocolos oficiais.

O Gemini não calcula o risco. O risco é calculado pelo código determinístico antes da resposta do assistente.

## 22. Telegram

O Telegram é uma integração opcional para demonstrar envio externo do alerta.

Variáveis necessárias:

```env
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

Quando configurado, o servidor envia a mesma mensagem derivada do pipeline para o chat ou grupo. Quando não configurado, o painel mobile simulado continua funcionando.

O envio inclui:

- nome do projeto;
- município;
- evento;
- área;
- horizonte;
- severidade, urgência e certeza;
- mensagem mobile;
- aviso de que a origem é pipeline demonstrativo;
- identificador do alerta.

## 23. APIs locais

Endpoints principais:

| Endpoint | Função |
|---|---|
| `GET /api/health` | Verifica se o servidor está ativo. |
| `GET /api/state` | Retorna todo o estado consolidado do dashboard. |
| `GET /api/municipios` | Lista municípios e resumo. |
| `GET /api/municipios/{slug}` | Retorna detalhe de um município. |
| `GET /api/evidencias` | Retorna fontes, métricas, índices e a auditoria do modelo de nowcasting. |
| `GET /api/nowcasting?municipio=blumenau` | Retorna a saída do Mini U-RNN: série de chuva do forçamento, estatísticas de profundidade, componentes da confiança e metadados do modelo. |
| `GET /api/nowcasting-image?municipio=blumenau&width=512&height=512` | Retorna o mapa de lâmina d'água previsto em PNG, com o modelo e a profundidade máxima nos headers. |
| `GET /api/spectral-scene?municipio=blumenau` | Retorna metadados da cena Sentinel-2 escolhida. |
| `GET /api/spectral-image?municipio=blumenau&modo=mndwi` | Retorna PNG calculado do índice escolhido. |
| `POST /api/processar-cenario` | Retorna alerta e pipeline de um município. |
| `POST /api/chat` | Consulta Gemini, se configurado. |
| `POST /api/telegram/send` | Envia alerta por Telegram, se configurado. |

## 24. Por que essa arquitetura foi escolhida

As escolhas técnicas foram guiadas por quatro critérios:

| Critério | Decisão |
|---|---|
| Auditabilidade | Regras de risco explícitas, limiares visíveis e evidências listadas. |
| Reprodutibilidade | Dados locais, outputs versionados e execução simples em Python. |
| Demonstração ponta a ponta | Entrada, processamento, IA, satélite, alerta e interface no mesmo fluxo. |
| Viabilidade acadêmica | Sem depender de hardware físico, banco em nuvem ou sensores reais. |

O classificador por limiares foi escolhido porque é fácil de explicar para uma banca e para operadores públicos. O U-RNN foi escolhido porque representa bem a natureza espaço-temporal do problema, e o Mini U-RNN é compacto o bastante para rodar em milissegundos em CPU, o que permitiu levá-lo do notebook para dentro da aplicação em vez de deixá-lo como experimento paralelo. O uso de cache local foi escolhido para permitir demonstração mesmo sem acesso estável às fontes externas.

Vale registrar a divisão de papéis entre os componentes de IA: o Mini U-RNN **produz uma evidência** (profundidade prevista), os limiares determinísticos **decidem o risco**, e o Gemini apenas **explica** o resultado. Nenhuma rede neural tem autoridade isolada sobre o alerta.

## 25. Limitações conhecidas

Limitações que devem ser assumidas com transparência:

- sensores são simulados;
- CEMADEN, ANA, IBGE, SGB/CPRM e MapBiomas estão em cache local demonstrativo;
- o Mini U-RNN roda de verdade no servidor, mas foi treinado no UrbanFlood24 e não é uma modelagem hidráulica calibrada com histórico de enchentes de Blumenau, Joinville ou Florianópolis;
- só Blumenau tem DEM e HAND próprios; Joinville e Florianópolis usam a bacia `location1` como catchment proxy;
- a escala de treino é uma bacia urbana de sub-quilômetro, enquanto o recorte municipal aplicado tem alguns quilômetros;
- a confiança exibida é um índice operacional heurístico e auditável, não uma probabilidade calibrada;
- Sentinel-2 não é tempo real;
- Gemini depende de chave, internet e disponibilidade da API;
- Telegram depende de bot, chat autorizado e internet;
- não há autenticação, banco de dados, auditoria, SLA ou integração oficial com Defesa Civil;
- limiares ainda não foram calibrados com especialistas e histórico local real;
- os resultados do U-RNN não devem ser comparados diretamente ao artigo original.

## 26. Testes e evidências

Testes automatizados relevantes:

| Local | O que verifica |
|---|---|
| `techguard-municipal/tests/test_core.py` | Três municípios, fontes oficiais, origem dos dados, índices espectrais, ausência da camada HAND ativa e mensagem Telegram. Também cobre o nowcasting: o checkpoint carrega com a arquitetura esperada, os três municípios recebem saída de modelo vivo, as profundidades diferem entre si e acompanham a ordem da chuva do forçamento, a inferência é determinística, o mapa renderiza em PNG, e o caminho de contingência se declara como tal quando o checkpoint é removido. |
| `Integracao-LoRa-Meshtastic/tests/test_classificacao.py` | Limiares de nível de água, chuva e geração de mensagem em português. |
| `Integracao-LoRa-Meshtastic/tests/test_pipeline.py` | Processamento de payload, exportação de JSONL/CSV/log/resumo e dashboard estático. |
| `Integracao-LoRa-Meshtastic/tests/test_validacao.py` | Validação estrutural do payload JSON. |

Evidências geradas:

| Evidência | Local |
|---|---|
| Prints do dashboard | `techguard-municipal/output/playwright/` |
| Pesos em produção | `techguard-municipal/models/urnn_nowcasting.pt` |
| Script de treino | `techguard-municipal/scripts/train_urnn.py` |
| Métricas do modelo em produção | Gravadas dentro do checkpoint e expostas em `GET /api/evidencias` |
| Métricas do experimento | `urban-flood/outputs/metricas.csv` |
| Métricas por evento | `urban-flood/outputs/metricas_por_evento.csv` |
| Gráficos do nowcasting | `urban-flood/outputs/` |
| Alertas processados | `Integracao-LoRa-Meshtastic/outputs/` |
| Mapa HAND | `Mapa-de-Suscetibilidade-a-Inundacoes/mapas/` |
| Relatório HAND | `Mapa-de-Suscetibilidade-a-Inundacoes/relatorio/` |

## 27. Perguntas prováveis da banca e respostas curtas

### Como o risco é definido?

Cada evidência recebe um nível de risco por limiares. Depois, o sistema usa agregação conservadora: o risco final é o maior risco entre as evidências do município.

### Existe peso por fonte de informação?

Não existe peso estatístico por fonte nesta POC. Existe apenas peso ordinal de severidade: seguro 0, atenção 1, alerta 2 e crítico 3. Esse peso serve para comparar riscos e escolher a maior severidade.

### Por que não usar média ponderada?

Porque uma média poderia suavizar uma evidência crítica. Em alerta ambiental, a POC prioriza destacar a condição mais severa e mostrar sua origem.

### O sistema usa dados em tempo real?

Não. Os sensores são simulados em JSONL e as bases oficiais estão em cache local. O Sentinel-2 é buscado online, mas também não é tempo real; é uma cena recente disponível. O nowcasting é o único componente que executa de fato a cada requisição: o Mini U-RNN roda ao vivo em PyTorch — mas ele é forçado pela chuva dos dados em cache, então a previsão é real como inferência e demonstrativa como cenário.

### O Gemini decide o alerta?

Não. O Gemini apenas explica o contexto do painel. A decisão de risco é feita antes, por regras determinísticas no código.

### O Telegram é obrigatório?

Não. O Telegram é opcional. Sem Telegram, o dashboard e o alerta móvel simulado continuam funcionando.

### Por que usar U-RNN?

Porque enchente urbana é um problema espaço-temporal. A arquitetura recorrente convolucional combina mapas, chuva e memória temporal, o que faz sentido para nowcasting.

### Qual modelo roda na aplicação final?

O Mini U-RNN, com 4.801 parâmetros, carregado de `techguard-municipal/models/urnn_nowcasting.pt` em PyTorch e executado em CPU a cada requisição, um rollout por município.

### Como provar que o modelo está mesmo rodando?

Três formas. Renomear o checkpoint e reiniciar o servidor: a interface troca para o rótulo de contingência e a rota de imagem responde 503. Chamar `GET /api/nowcasting?municipio=blumenau`: a resposta traz a série de chuva do forçamento, o tempo de inferência e as métricas do checkpoint. Comparar os três municípios: cada um sai com uma profundidade diferente, porque cada um entra no modelo com sua própria chuva e seu próprio terreno.

### Por que o treino não usa teacher forcing como no notebook?

Porque a aplicação não faz teacher forcing. No painel não existe mapa observado futuro; o modelo precisa propagar a própria previsão. Um modelo treinado com teacher forcing aprende a repetir o mapa anterior e, em rollout autorregressivo, fica insensível à chuva. Isso foi medido antes da integração. O treino em rollout autorregressivo alinha a tarefa de treino com a tarefa de inferência. Ver seção 16.1.

### O modelo neural foi melhor que os baselines?

Sim, e a diferença é grande na tarefa que a aplicação executa. No rollout autorregressivo, a persistência tem R² **negativo** (`-0,050`), ou seja, falha; o Mini U-RNN alcança `0,668` e reduz o RMSE de `0,1003 m` para `0,0564 m`. Na métrica de teacher forcing, o modelo em produção também tem o melhor RMSE (`0,01239 m`) e o melhor R² (`0,98399`) entre todas as abordagens testadas, superando a regressão residual que era a melhor do notebook.

### Quais são as métricas principais?

MAE, RMSE, R² e MAE em células molhadas, sempre nos 4 eventos de teste que não participaram do treino. No rollout autorregressivo, que é o uso real: MAE `0,01995 m`, RMSE `0,05642 m`, R² `0,66774`. Em teacher forcing, comparável ao notebook: MAE `0,00312 m`, RMSE `0,01239 m`, R² `0,98399`. As duas famílias medem tarefas diferentes e não devem ser comparadas entre si.

### Por que a profundidade prevista é maior que os valores antigos do JSON?

Porque os valores antigos eram escritos à mão. O forçamento atual representa eventos severos — 106 mm de chuva em 150 minutos no caso de Blumenau — e a bacia de treino é um catchment urbano bastante impermeável. Uma consequência direta é que Joinville passou de `Alerta` para `Crítico`, já que `0,306 m` ultrapassa o limiar de `0,25 m`. Os limiares não foram ajustados para preservar o cenário anterior; o cenário foi atualizado para refletir a saída real do modelo.

### O mapa Sentinel mostra inundação ao vivo?

Não. Ele mostra uma cena Sentinel-2 L2A recente e calcula índices espectrais reais. É uma camada de contexto e inspeção, não um detector operacional em tempo real.

### O que o MNDWI mostra?

O MNDWI usa verde e SWIR para realçar água em áreas urbanizadas. Ele pode ajudar a visualizar água superficial, mas precisa ser interpretado com data da cena, nuvens e contexto local.

### O mapa HAND é risco?

Não. HAND indica suscetibilidade física, não risco completo. Risco completo exigiria exposição, vulnerabilidade e impacto.

### Como evoluir para produção?

Substituir cache por ingestão real controlada, usar banco PostgreSQL/PostGIS, autenticação, auditoria, logs, monitoramento, calibração de limiares com Defesa Civil, integração oficial de alerta e validação operacional.

## 28. Frase técnica de defesa do projeto

O TechGuard Climate AI é uma prova de conceito explicável e reprodutível que integra sinais ambientais, fontes oficiais em cache, uma rede recorrente convolucional executada no próprio servidor, satélite e canais de alerta em um fluxo único. A decisão de risco é conservadora e auditável, baseada na maior severidade entre evidências, enquanto os componentes de IA e sensoriamento orbital atuam como apoio à interpretação, não como autoridade operacional isolada.
