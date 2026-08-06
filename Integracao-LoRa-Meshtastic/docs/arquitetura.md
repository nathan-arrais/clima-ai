# Arquitetura da Solução

## Visão Geral

A implementação representa uma cadeia mínima de alerta:

```text
sensor simulado -> payload JSON -> validação -> regra de risco -> mensagem de alerta -> arquivos e dashboard
```

## Componentes

- `simulador`: cria leituras sintéticas de nível de água e chuva acumulada.
- `validacao`: garante presença e tipo dos campos obrigatórios.
- `classificacao`: aplica limiares de risco e gera mensagem curta.
- `pipeline`: lê, processa e exporta os resultados.
- `dashboard`: gera uma página HTML estática com evidências visuais.

## Decisão Software-Only

A atividade aceita estudantes remotos na trilha de simulação. Por isso, esta versão não depende de placa, antena, bateria, GPS ou gateway real. A documentação mantém a compatibilidade conceitual com os hardwares indicados e com Meshtastic.

## Diferença Conceitual

LoRa é rádio de longo alcance e baixo consumo. LoRaWAN é uma arquitetura de rede com gateways e servidores. Meshtastic usa LoRa em uma rede mesh descentralizada para comunicação off-grid. Esta solução usa Meshtastic como referência de aplicação móvel e LoRaWAN como referência metodológica de monitoramento IoT.

