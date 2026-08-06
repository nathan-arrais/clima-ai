# Payload JSON

Este documento descreve o contrato de dados usado na simulação.

## Campos Obrigatórios

| Campo | Tipo | Descrição |
|---|---|---|
| `device_id` | texto | Identificador único do nó. |
| `node_name` | texto | Nome legível do ponto monitorado. |
| `timestamp` | texto | Data e hora em ISO 8601. |
| `latitude` | número | Latitude do ponto monitorado. |
| `longitude` | número | Longitude do ponto monitorado. |
| `sensor_type` | texto | Tipo de sensor ou fonte. |
| `sensor_value` | número | Valor medido. |
| `unit` | texto | Unidade da medição. |
| `risk_level` | texto | `safe`, `attention`, `alert` ou `critical`. |
| `alert_message` | texto | Mensagem curta para celular. |
| `source` | texto | Origem do dado. |

## Campos Complementares

| Campo | Descrição |
|---|---|
| `battery_percent` | Bateria estimada do nó. |
| `rssi_dbm` | RSSI simulado em dBm. |
| `snr_db` | SNR simulado em dB. |
| `hop_limit` | Limite de saltos na rede mesh. |
| `mesh_role` | Papel do nó na malha. |
| `sequence_id` | Sequência incremental da leitura. |

## Observação

O payload foi mantido legível para avaliação acadêmica. Em LoRa real, o tamanho da mensagem pode exigir compactação, abreviação de campos ou codificação binária.

