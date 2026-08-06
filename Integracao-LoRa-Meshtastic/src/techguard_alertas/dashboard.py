from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from .classificacao import NIVEIS_RISCO, ROTULOS_RISCO


CORES_RISCO = {
    "safe": "#147d45",
    "attention": "#b7791f",
    "alert": "#c05621",
    "critical": "#b91c1c",
}


def gerar_dashboard(payloads: list[dict[str, Any]], resumo: dict[str, Any], caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(_montar_html(payloads, resumo), encoding="utf-8")
    return caminho


def _montar_html(payloads: list[dict[str, Any]], resumo: dict[str, Any]) -> str:
    linhas_tabela = "\n".join(_linha_tabela(payload) for payload in payloads)
    cards_risco = "\n".join(_card_risco(nivel, resumo["por_risco"].get(nivel, 0), resumo["total_processado"]) for nivel in NIVEIS_RISCO)
    alertas = "\n".join(_item_alerta(payload) for payload in payloads if payload.get("risk_level") in ("attention", "alert", "critical"))
    if not alertas:
        alertas = '<li class="alerta-vazio">Nenhum alerta acima de seguro foi gerado nesta execução.</li>'

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Americas TechGuard | Alertas Ambientais</title>
  <style>
    :root {{
      --azul-senai: #0055a4;
      --azul-profundo: #003865;
      --azul-claro: #e6f1fb;
      --texto: #1f2937;
      --muted: #667085;
      --linha: #d7e0ea;
      --fundo: #f6f8fb;
      --branco: #ffffff;
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      color: var(--texto);
      background: var(--fundo);
      line-height: 1.5;
      letter-spacing: 0;
    }}

    header {{
      background: var(--branco);
      border-bottom: 1px solid var(--linha);
    }}

    .topo {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto;
      min-height: 88px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 24px;
    }}

    .marca {{
      display: flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
    }}

    .marca-sinal {{
      width: 48px;
      height: 48px;
      border-radius: 8px;
      background: var(--azul-senai);
      color: var(--branco);
      display: grid;
      place-items: center;
      font-weight: 700;
    }}

    .marca h1 {{
      margin: 0;
      font-size: 1.2rem;
      line-height: 1.2;
    }}

    .marca p {{
      margin: 3px 0 0;
      color: var(--muted);
      font-size: 0.92rem;
    }}

    .status-geral {{
      border: 1px solid var(--linha);
      border-radius: 8px;
      padding: 10px 14px;
      background: var(--azul-claro);
      color: var(--azul-profundo);
      font-weight: 700;
      white-space: nowrap;
    }}

    main {{
      width: min(1180px, calc(100% - 32px));
      margin: 28px auto 40px;
    }}

    .painel-principal {{
      background: var(--azul-profundo);
      color: var(--branco);
      border-radius: 8px;
      padding: 24px;
      display: grid;
      grid-template-columns: minmax(0, 1.6fr) minmax(220px, 0.8fr);
      gap: 24px;
      align-items: center;
    }}

    .painel-principal h2 {{
      margin: 0 0 8px;
      font-size: 1.65rem;
    }}

    .painel-principal p {{
      margin: 0;
      color: #d8e8f7;
      max-width: 760px;
    }}

    .metrica-chave {{
      background: rgba(255, 255, 255, 0.1);
      border: 1px solid rgba(255, 255, 255, 0.24);
      border-radius: 8px;
      padding: 16px;
    }}

    .metrica-chave strong {{
      display: block;
      font-size: 2.2rem;
      line-height: 1;
    }}

    .metrica-chave span {{
      color: #d8e8f7;
      font-size: 0.9rem;
    }}

    .grade-riscos {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin: 20px 0;
    }}

    .risco {{
      background: var(--branco);
      border: 1px solid var(--linha);
      border-radius: 8px;
      padding: 16px;
    }}

    .risco-topo {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 12px;
    }}

    .risco-nome {{
      font-weight: 700;
    }}

    .risco-total {{
      font-size: 1.8rem;
      font-weight: 700;
      line-height: 1;
    }}

    .barra {{
      height: 10px;
      border-radius: 8px;
      background: #edf2f7;
      overflow: hidden;
    }}

    .barra span {{
      display: block;
      height: 100%;
      border-radius: 8px;
    }}

    section {{
      margin-top: 24px;
    }}

    section h2 {{
      margin: 0 0 12px;
      font-size: 1.2rem;
    }}

    .alertas {{
      background: var(--branco);
      border: 1px solid var(--linha);
      border-radius: 8px;
      padding: 16px 20px;
      margin: 0;
    }}

    .alertas li {{
      margin: 8px 0;
      padding-left: 2px;
    }}

    .alerta-vazio {{
      color: var(--muted);
    }}

    .tabela-wrap {{
      overflow-x: auto;
      background: var(--branco);
      border: 1px solid var(--linha);
      border-radius: 8px;
    }}

    table {{
      width: 100%;
      border-collapse: collapse;
      min-width: 920px;
    }}

    th, td {{
      padding: 12px 14px;
      border-bottom: 1px solid var(--linha);
      text-align: left;
      vertical-align: top;
      font-size: 0.92rem;
    }}

    th {{
      background: #edf4fb;
      color: var(--azul-profundo);
      font-weight: 700;
    }}

    tr:last-child td {{
      border-bottom: 0;
    }}

    .badge {{
      display: inline-block;
      border-radius: 999px;
      padding: 3px 9px;
      color: white;
      font-weight: 700;
      font-size: 0.78rem;
      min-width: 82px;
      text-align: center;
    }}

    footer {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto 24px;
      color: var(--muted);
      font-size: 0.86rem;
    }}

    @media (max-width: 820px) {{
      .topo, .painel-principal {{
        grid-template-columns: 1fr;
      }}

      .topo {{
        align-items: flex-start;
        flex-direction: column;
        padding: 18px 0;
      }}

      .status-geral {{
        white-space: normal;
      }}

      .grade-riscos {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
    }}

    @media (max-width: 520px) {{
      .grade-riscos {{
        grid-template-columns: 1fr;
      }}

      .painel-principal {{
        padding: 18px;
      }}

      .painel-principal h2 {{
        font-size: 1.35rem;
      }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="topo">
      <div class="marca">
        <div class="marca-sinal" aria-hidden="true">AT</div>
        <div>
          <h1>UniSENAI SC / Americas TechGuard</h1>
          <p>Simulação LoRa-Meshtastic, JSON e alertas ambientais</p>
        </div>
      </div>
      <div class="status-geral">Risco máximo: {escape(str(resumo["risco_maximo_rotulo"]))}</div>
    </div>
  </header>

  <main>
    <div class="painel-principal">
      <div>
        <h2>Monitoramento ambiental simulado</h2>
        <p>Este painel apresenta payloads JSON processados por uma trilha software-only. As mensagens representam o conteúdo que poderia ser encaminhado para celulares em uma rede LoRa mesh com Meshtastic.</p>
      </div>
      <div class="metrica-chave">
        <strong>{resumo["total_processado"]}</strong>
        <span>leituras processadas nesta execução</span>
      </div>
    </div>

    <div class="grade-riscos">
      {cards_risco}
    </div>

    <section>
      <h2>Alertas para encaminhamento móvel</h2>
      <ol class="alertas">
        {alertas}
      </ol>
    </section>

    <section>
      <h2>Payloads processados</h2>
      <div class="tabela-wrap">
        <table>
          <thead>
            <tr>
              <th>Horário</th>
              <th>Nó</th>
              <th>Sensor</th>
              <th>Valor</th>
              <th>Risco</th>
              <th>Mensagem</th>
              <th>Link simulado</th>
            </tr>
          </thead>
          <tbody>
            {linhas_tabela}
          </tbody>
        </table>
      </div>
    </section>
  </main>

  <footer>
    Identidade visual inspirada no portal UniSENAI SC. Este artefato é acadêmico e não utiliza logotipo oficial.
  </footer>
</body>
</html>
"""


def _card_risco(nivel: str, total: int, total_geral: int) -> str:
    percentual = 0 if total_geral == 0 else round((total / total_geral) * 100)
    cor = CORES_RISCO[nivel]
    return f"""
      <article class="risco">
        <div class="risco-topo">
          <span class="risco-nome">{escape(ROTULOS_RISCO[nivel])}</span>
          <span class="risco-total">{total}</span>
        </div>
        <div class="barra" aria-label="{percentual}% das leituras">
          <span style="width: {percentual}%; background: {cor};"></span>
        </div>
      </article>
    """


def _linha_tabela(payload: dict[str, Any]) -> str:
    nivel = str(payload.get("risk_level", "safe"))
    cor = CORES_RISCO.get(nivel, "#475467")
    valor = f"{payload.get('sensor_value')} {payload.get('unit')}"
    link = f"RSSI {payload.get('rssi_dbm', 'n/d')} dBm / SNR {payload.get('snr_db', 'n/d')} dB"
    return f"""
      <tr>
        <td>{escape(str(payload.get("timestamp", "")))}</td>
        <td>{escape(str(payload.get("node_name", "")))}</td>
        <td>{escape(str(payload.get("sensor_type", "")))}</td>
        <td>{escape(valor)}</td>
        <td><span class="badge" style="background: {cor};">{escape(ROTULOS_RISCO.get(nivel, nivel))}</span></td>
        <td>{escape(str(payload.get("alert_message", "")))}</td>
        <td>{escape(link)}</td>
      </tr>
    """


def _item_alerta(payload: dict[str, Any]) -> str:
    nivel = str(payload.get("risk_level", "safe"))
    rotulo = ROTULOS_RISCO.get(nivel, nivel)
    mensagem = str(payload.get("alert_message", ""))
    return f"<li><strong>{escape(rotulo)}:</strong> {escape(mensagem)}</li>"

