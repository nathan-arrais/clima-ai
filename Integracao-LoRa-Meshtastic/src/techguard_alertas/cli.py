from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .dashboard import gerar_dashboard
from .pipeline import (
    carregar_payloads,
    criar_resumo,
    exportar_resultados,
    processar_payloads,
    salvar_json,
    salvar_jsonl,
)
from .simulador import gerar_leituras
from .validacao import validar_payload


def main(argv: list[str] | None = None) -> int:
    parser = criar_parser()
    args = parser.parse_args(argv)

    try:
        if args.comando == "simular":
            return comando_simular(args)
        if args.comando == "validar":
            return comando_validar(args)
        if args.comando == "processar":
            return comando_processar(args)
        if args.comando == "demo":
            return comando_demo(args)
    except (OSError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 1


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="techguard-alertas",
        description="Simulação de payloads JSON ambientais para alertas inspirados em LoRa/Meshtastic.",
    )
    subparsers = parser.add_subparsers(dest="comando", required=True)

    simular = subparsers.add_parser("simular", help="Gera leituras ambientais sintéticas em JSONL.")
    simular.add_argument("--quantidade", type=int, default=24, help="Quantidade de leituras a gerar.")
    simular.add_argument("--seed", type=int, default=42, help="Semente para reprodução dos dados.")
    simular.add_argument("--saida", type=Path, default=Path("examples/leituras_sinteticas.jsonl"), help="Arquivo JSONL de saída.")

    validar = subparsers.add_parser("validar", help="Valida um arquivo JSON ou JSONL.")
    validar.add_argument("--entrada", type=Path, required=True, help="Arquivo JSON ou JSONL de entrada.")

    processar = subparsers.add_parser("processar", help="Classifica risco e exporta resultados.")
    processar.add_argument("--entrada", type=Path, default=Path("examples/leituras_sinteticas.jsonl"), help="Arquivo JSON ou JSONL de entrada.")
    processar.add_argument("--saida", type=Path, default=Path("outputs"), help="Diretório de saída.")
    processar.add_argument("--dashboard", type=Path, default=Path("dashboard/index.html"), help="Arquivo HTML do dashboard.")

    demo = subparsers.add_parser("demo", help="Executa a demonstração completa.")
    demo.add_argument("--quantidade", type=int, default=24, help="Quantidade de leituras a gerar.")
    demo.add_argument("--seed", type=int, default=42, help="Semente para reprodução dos dados.")
    demo.add_argument("--saida", type=Path, default=Path("outputs"), help="Diretório de saída.")
    demo.add_argument("--dashboard", type=Path, default=Path("dashboard/index.html"), help="Arquivo HTML do dashboard.")

    return parser


def comando_simular(args: argparse.Namespace) -> int:
    leituras = gerar_leituras(quantidade=args.quantidade, seed=args.seed)
    salvar_jsonl(leituras, args.saida)
    print(f"Simulação concluída: {len(leituras)} leituras salvas em {args.saida}")
    return 0


def comando_validar(args: argparse.Namespace) -> int:
    payloads = carregar_payloads(args.entrada)
    total_erros = 0
    for indice, payload in enumerate(payloads, start=1):
        erros = validar_payload(payload, completo=True)
        if erros:
            total_erros += 1
            print(f"Payload {indice}: inválido")
            for erro in erros:
                print(f"  - {erro}")
        else:
            print(f"Payload {indice}: válido")

    if total_erros:
        print(f"Validação finalizada com {total_erros} payload(s) inválido(s).")
        return 1
    print(f"Validação finalizada: {len(payloads)} payload(s) válido(s).")
    return 0


def comando_processar(args: argparse.Namespace) -> int:
    payloads = carregar_payloads(args.entrada)
    processados, erros = processar_payloads(payloads)
    arquivos = exportar_resultados(processados, erros, args.saida)
    resumo = criar_resumo(processados, erros)
    gerar_dashboard(processados, resumo, args.dashboard)
    salvar_json({"arquivos": {k: str(v) for k, v in arquivos.items()}, "dashboard": str(args.dashboard)}, args.saida / "manifesto_saida.json")
    print(f"Processamento concluído: {len(processados)} payload(s) processado(s), {len(erros)} erro(s).")
    print(f"Dashboard gerado em {args.dashboard}")
    return 0 if not erros else 1


def comando_demo(args: argparse.Namespace) -> int:
    leituras = gerar_leituras(quantidade=args.quantidade, seed=args.seed)
    args.saida.mkdir(parents=True, exist_ok=True)
    salvar_jsonl(leituras, args.saida / "leituras_simuladas.jsonl")

    processados, erros = processar_payloads(leituras)
    arquivos = exportar_resultados(processados, erros, args.saida)
    resumo = criar_resumo(processados, erros)
    gerar_dashboard(processados, resumo, args.dashboard)
    salvar_json({"arquivos": {k: str(v) for k, v in arquivos.items()}, "dashboard": str(args.dashboard)}, args.saida / "manifesto_saida.json")

    print("Demonstração concluída.")
    print(f"Leituras simuladas: {args.saida / 'leituras_simuladas.jsonl'}")
    print(f"Payloads processados: {arquivos['jsonl']}")
    print(f"Resumo: {arquivos['resumo']}")
    print(f"Log: {arquivos['log']}")
    print(f"Dashboard: {args.dashboard}")
    return 0 if not erros else 1

