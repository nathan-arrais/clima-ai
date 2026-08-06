# Integração LoRa-Meshtastic, JSON e Alertas Ambientais

**Estudante:** Nathan Arrais  
**Repositório:** https://github.com/nathan-arrais/Integracao-LoRa-Meshtastic

**Trilha escolhida:** software-only / simulação  
**Contexto:** Americas TechGuard, Período 8  
**Status:** projeto executável em Python, com payloads JSON, validação, classificação de risco, logs e dashboard HTML.

## Objetivo

Este repositório demonstra uma cadeia mínima de alerta ambiental inspirada em LoRa, Meshtastic e referências LoRaWAN. A solução simula nós ambientais, estrutura leituras em JSON, valida campos obrigatórios, classifica risco de inundação e gera mensagens curtas que poderiam ser encaminhadas para celulares em uma etapa futura com Meshtastic.

Como sou estudante remoto, não realizei teste físico com as placas LoRa. A entrega usa dados sintéticos e documenta como a solução poderia ser conectada aos hardwares previstos em 915 MHz.

## Arquitetura Proposta

Fluxo implementado:

1. **Nó ambiental simulado:** representa um dispositivo como T-Beam, Heltec ou T3S3 com sensores de chuva e nível de água.
2. **Payload JSON:** padroniza identificação, localização, leitura, unidade, risco, origem e mensagem de alerta.
3. **Processamento local:** valida campos, aplica regra de risco e reescreve a mensagem de alerta.
4. **Saídas verificáveis:** gera JSONL, CSV, resumo, log textual e dashboard HTML.
5. **Integração futura:** o JSON poderia ser encaminhado por Meshtastic via MQTT/JSON ou convertido em mensagem curta para visualização no aplicativo móvel.

## Como Executar

Pré-requisito:

```powershell
python --version
```

Versão usada no desenvolvimento local:

```text
Python 3.13.1
```

Executar a demonstração completa:

```powershell
python run_demo.py
```

Executar com quantidade específica:

```powershell
python run_demo.py demo --quantidade 24 --seed 42
```

Validar payload de exemplo:

```powershell
python run_demo.py validar --entrada examples/payload_valido.json
```

Processar um arquivo JSONL:

```powershell
python run_demo.py processar --entrada examples/leituras_sinteticas.jsonl --saida outputs --dashboard dashboard/index.html
```

Executar testes:

```powershell
python run_tests.py
```

Não há dependências externas obrigatórias. O arquivo `requirements.txt` registra essa decisão.

## Estrutura do Payload JSON

Campos mínimos usados:

```json
{
  "device_id": "tg-jvl-rio-cachoeira-01",
  "node_name": "Joinville - Rio Cachoeira",
  "timestamp": "2026-07-18T22:00:00Z",
  "latitude": -26.3045,
  "longitude": -48.8487,
  "sensor_type": "nivel_agua",
  "sensor_value": 132.5,
  "unit": "cm",
  "risk_level": "alert",
  "alert_message": "Alerta: nível de água em 132.5 cm no ponto Joinville - Rio Cachoeira. Risco de alagamento.",
  "source": "simulação software-only"
}
```

Campos extras simulados:

- `battery_percent`: bateria estimada do nó.
- `rssi_dbm`: força do sinal simulada.
- `snr_db`: relação sinal-ruído simulada.
- `hop_limit`: limite de saltos na malha.
- `mesh_role`: papel do nó na rede.
- `sequence_id`: identificador incremental da leitura.

Os níveis de risco são:

- `safe`: situação normal.
- `attention`: monitoramento reforçado.
- `alert`: risco de alagamento.
- `critical`: risco alto, com recomendação de evitar a área.

## Regra de Risco

A regra é simples e auditável, adequada para uma prova de conceito:

| Sensor | Seguro | Atenção | Alerta | Crítico |
|---|---:|---:|---:|---:|
| `nivel_agua` | `< 60 cm` | `>= 60 cm` | `>= 100 cm` | `>= 150 cm` |
| `chuva_acumulada` | `< 10 mm/h` | `>= 10 mm/h` | `>= 30 mm/h` | `>= 50 mm/h` |
| `taxa_subida` | `< 2 cm/min` | `>= 2 cm/min` | `>= 5 cm/min` | `>= 10 cm/min` |
| `umidade_solo` | `< 55%` | `>= 55%` | `>= 75%` | `>= 90%` |

Esses limiares são didáticos. Em campo, eles deveriam ser calibrados por bacia, histórico pluviométrico, cota de rios, topografia, drenagem urbana e validação com defesa civil.

## Evidências Geradas

Após `python run_demo.py`, os principais arquivos são:

- `outputs/leituras_simuladas.jsonl`: leituras sintéticas geradas.
- `outputs/alertas_processados.jsonl`: payloads processados.
- `outputs/alertas_processados.csv`: tabela para inspeção.
- `outputs/resumo_execucao.json`: resumo por nível de risco.
- `outputs/execucao.log`: mensagens textuais de alerta.
- `dashboard/index.html`: dashboard estático em português brasileiro.

O dashboard usa uma identidade visual inspirada no portal UniSENAI SC, com azul institucional, fundo claro, cartões de métricas, tabela e lista de alertas. O projeto não usa logotipo oficial.

## Relação com as Referências

O artigo principal, **Development of a smart sensing unit for LoRaWAN-based IoT flood monitoring and warning system in catchment areas**, orientou a escolha de sensores ambientais, classificação de risco, gateway, dashboards, aplicativo móvel e métricas de comunicação como RSSI, SNR, PDR e atraso. A implementação adapta essa ideia para uma trilha simulada, sem afirmar que Meshtastic seja LoRaWAN.

O artigo complementar, **A Meshtastic-based LoRa Mesh System for Smart Campus Applications**, orientou a visão de rede LoRa mesh, nós autônomos, gerenciamento de dados, uso de MQTT, serviços conteinerizados e visualização. Nesta entrega, essas ideias aparecem como payloads JSON, simulação de link, dashboard e documentação de integração futura.

Documentações técnicas consideradas:

- Artigo principal no repositório BCU: https://www.open-access.bcu.ac.uk/14409/
- Artigo principal na ScienceDirect: https://www.sciencedirect.com/science/article/pii/S2667345223000263
- Artigo complementar no arXiv: https://arxiv.org/html/2605.20379v1
- Meshtastic MQTT/JSON: https://meshtastic.org/docs/configuration/module/mqtt/
- Meshtastic Telemetry: https://meshtastic.org/docs/configuration/module/telemetry/
- Portal UniSENAI SC, usado como referência visual: https://unisenaisc.com.br/

## LoRa, LoRaWAN e Meshtastic

**LoRa** é a tecnologia de rádio de longo alcance e baixo consumo usada na camada física. Ela define como os dispositivos conseguem transmitir pequenos pacotes por longas distâncias.

**LoRaWAN** é uma arquitetura de rede ampla baseada em LoRa, normalmente com gateways, servidor de rede e plataformas IoT. O artigo principal usa essa abordagem para monitoramento e alerta de inundações.

**Meshtastic** usa LoRa em uma rede mesh descentralizada, voltada a comunicação off-grid entre dispositivos e celulares. Ele não é LoRaWAN. Neste projeto, Meshtastic é tratado como aplicativo/protocolo pretendido para disseminação futura das mensagens.

## Integração Futura com Meshtastic

Em um teste presencial, a solução poderia ser conectada a dispositivos em 915 MHz, como:

- LILYGO TTGO T-Beam V1.1 com ESP32, SX1276 e GPS.
- Heltec LoRa 32 V3 com ESP32, SX1276 e OLED.
- LILYGO TTGO LoRa T3S3 1.2.

Caminhos possíveis:

- Enviar a mensagem curta `alert_message` como texto pelo aplicativo Meshtastic.
- Usar MQTT com `mqtt.enabled true` e `mqtt.json_enabled true`, respeitando as limitações de segurança e plataforma.
- Criar um gateway local que receba os payloads, grave em banco e alimente dashboards ou APIs.

## Limitações

- Não houve teste físico de alcance, antena, bateria, RSSI, SNR, PDR ou atraso real.
- Os dados são sintéticos e não representam uma bacia real.
- Os limiares de risco são didáticos e precisam de calibração técnica.
- Não há integração com MQTT broker real, sensores reais, companhia de água, satélite ou modelo de IA.
- O dashboard é estático e serve como evidência da execução, não como sistema operacional.

## Aplicação ao Americas TechGuard

A solução mostra como o JSON pode funcionar como camada intermediária entre sensores, rede LoRa/Meshtastic, APIs, banco de dados, dashboards e sistemas de alerta para celulares. Em uma evolução real, o mesmo padrão poderia receber dados pluviométricos, nível de rios, sensores distribuídos, dados de companhias de água, satélite, nowcasting e modelos de inteligência artificial.
