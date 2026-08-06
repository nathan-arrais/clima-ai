from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .classificacao import (
    NIVEIS_RISCO,
    ROTULOS_RISCO,
    classificar_risco,
    gerar_mensagem_alerta,
    risco_maximo,
)
from .validacao import validar_payload


CAMPOS_CSV = (
    "sequence_id",
    "device_id",
    "node_name",
    "timestamp",
    "latitude",
    "longitude",
    "sensor_type",
    "sensor_value",
    "unit",
    "risk_level",
    "alert_message",
    "source",
    "battery_percent",
    "rssi_dbm",
    "snr_db",
    "hop_limit",
    "mesh_role",
)


def carregar_payloads(caminho: Path) -> list[dict[str, Any]]:
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    if caminho.suffix.lower() == ".jsonl":
        payloads = []
        for numero_linha, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), start=1):
            if not linha.strip():
                continue
            try:
                payload = json.loads(linha)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSON inválido na linha {numero_linha}: {exc}") from exc
            payloads.append(payload)
        return payloads

    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if isinstance(dados, list):
        return dados
    if isinstance(dados, dict):
        return [dados]
    raise ValueError("Arquivo JSON deve conter um objeto ou uma lista de objetos.")


def processar_payload(payload: dict[str, Any]) -> dict[str, Any]:
    erros = validar_payload(payload, completo=False)
    if erros:
        raise ValueError("; ".join(erros))

    resultado = dict(payload)
    risco = classificar_risco(str(resultado["sensor_type"]), float(resultado["sensor_value"]))
    resultado["risk_level"] = risco
    resultado["alert_message"] = gerar_mensagem_alerta(resultado, risco)

    erros_completos = validar_payload(resultado, completo=True)
    if erros_completos:
        raise ValueError("; ".join(erros_completos))

    return resultado


def processar_payloads(payloads: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    processados: list[dict[str, Any]] = []
    erros: list[dict[str, Any]] = []

    for indice, payload in enumerate(payloads, start=1):
        try:
            processados.append(processar_payload(payload))
        except ValueError as exc:
            erros.append(
                {
                    "indice": indice,
                    "device_id": payload.get("device_id") if isinstance(payload, dict) else None,
                    "erros": str(exc),
                    "payload": payload,
                }
            )

    return processados, erros


def criar_resumo(payloads: list[dict[str, Any]], erros: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    erros = erros or []
    por_risco = {nivel: 0 for nivel in NIVEIS_RISCO}
    for payload in payloads:
        risco = str(payload.get("risk_level", "safe"))
        if risco in por_risco:
            por_risco[risco] += 1

    dispositivos = sorted({str(payload["device_id"]) for payload in payloads})
    sensores = sorted({str(payload["sensor_type"]) for payload in payloads})
    maximo = risco_maximo([str(payload.get("risk_level", "safe")) for payload in payloads])

    return {
        "total_processado": len(payloads),
        "total_erros": len(erros),
        "risco_maximo": maximo,
        "risco_maximo_rotulo": ROTULOS_RISCO[maximo],
        "por_risco": por_risco,
        "dispositivos": dispositivos,
        "sensores": sensores,
    }


def salvar_jsonl(payloads: list[dict[str, Any]], caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    linhas = [json.dumps(payload, ensure_ascii=False, sort_keys=False) for payload in payloads]
    caminho.write_text("\n".join(linhas) + ("\n" if linhas else ""), encoding="utf-8")
    return caminho


def salvar_json(dados: dict[str, Any] | list[dict[str, Any]], caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return caminho


def salvar_csv(payloads: list[dict[str, Any]], caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS_CSV, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(payloads)
    return caminho


def salvar_log(payloads: list[dict[str, Any]], resumo: dict[str, Any], caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    linhas = [
        "Execução da simulação Americas TechGuard",
        f"Total processado: {resumo['total_processado']}",
        f"Total com erro: {resumo['total_erros']}",
        f"Risco máximo observado: {resumo['risco_maximo_rotulo']} ({resumo['risco_maximo']})",
        "",
        "Alertas gerados:",
    ]
    for payload in payloads:
        linhas.append(f"- [{payload['risk_level']}] {payload['alert_message']}")
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return caminho


def exportar_resultados(
    payloads: list[dict[str, Any]],
    erros: list[dict[str, Any]],
    diretorio_saida: Path,
) -> dict[str, Path]:
    resumo = criar_resumo(payloads, erros)
    arquivos = {
        "jsonl": salvar_jsonl(payloads, diretorio_saida / "alertas_processados.jsonl"),
        "csv": salvar_csv(payloads, diretorio_saida / "alertas_processados.csv"),
        "resumo": salvar_json(resumo, diretorio_saida / "resumo_execucao.json"),
        "log": salvar_log(payloads, resumo, diretorio_saida / "execucao.log"),
    }
    if erros:
        arquivos["erros"] = salvar_json(erros, diretorio_saida / "erros_validacao.json")
    return arquivos

