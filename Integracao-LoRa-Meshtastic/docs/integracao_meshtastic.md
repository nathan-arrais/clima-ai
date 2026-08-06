# Integração Futura com Meshtastic

## Cenário Simulado nesta Entrega

Nesta versão, o projeto gera mensagens curtas em `alert_message`. Elas representam o texto que poderia ser visto por usuários em celulares conectados a uma rede Meshtastic.

## Caminho com MQTT/JSON

Em um teste real, um nó Meshtastic com acesso à internet poderia encaminhar mensagens a um servidor MQTT. A documentação do Meshtastic indica a existência das opções `mqtt.enabled` e `mqtt.json_enabled`, úteis para integração com sistemas que consomem JSON.

Exemplo conceitual:

```powershell
meshtastic --set mqtt.enabled true --set mqtt.json_enabled true
```

Antes de usar isso em campo, seria necessário configurar canal, uplink/downlink, segurança, broker, retenção de mensagens e política de privacidade.

## Caminho com Mensagem Curta

Outra alternativa é converter o payload completo em uma mensagem curta:

```text
Alerta: nível de água em 126 cm no ponto Joinville - Rio Cachoeira. Risco de alagamento.
```

Essa abordagem reduz tamanho de transmissão e facilita leitura no aplicativo móvel, mas perde parte dos metadados estruturados.

## Validação em Campo

Uma prova de conceito real deveria medir:

- alcance entre nós;
- RSSI e SNR;
- atraso de entrega;
- perda de pacotes;
- autonomia de bateria;
- comportamento com antenas de 5 dBi e 8 dBi;
- posicionamento em ponto elevado;
- qualidade da mensagem para usuários finais.

