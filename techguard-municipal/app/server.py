from __future__ import annotations

import argparse
import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import requests

from .core import build_evidence_index, build_state, get_municipality
from .nowcasting import NowcastUnavailable, depth_legend, render_nowcast_png
from .settings import DEFAULT_HOST, DEFAULT_PORT, STATIC_DIR
from .spectral import render_spectral_png, get_operational_scene


CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}


class TechGuardHandler(BaseHTTPRequestHandler):
    server_version = "TechGuardMunicipal/1.0"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        query = parse_qs(parsed.query)

        try:
            if path == "/":
                self._serve_static(STATIC_DIR / "index.html")
            elif path.startswith("/static/"):
                self._serve_static(STATIC_DIR / path.removeprefix("/static/"))
            elif path == "/api/health":
                self._send_json({"status": "ok", "service": "techguard-municipal"})
            elif path == "/api/state":
                self._send_json(build_state())
            elif path == "/api/municipios":
                state = build_state()
                self._send_json({"municipalities": state["municipalities"], "summary": state["summary"]})
            elif path.startswith("/api/municipios/"):
                slug = path.removeprefix("/api/municipios/").strip("/")
                municipality = get_municipality(slug)
                if municipality is None:
                    self._send_json({"error": "Município não encontrado."}, HTTPStatus.NOT_FOUND)
                else:
                    self._send_json(municipality)
            elif path == "/api/evidencias":
                self._send_json(build_evidence_index())
            elif path == "/api/nowcasting":
                self._handle_nowcasting(query)
            elif path == "/api/nowcasting-image":
                self._handle_nowcasting_image(query)
            elif path == "/api/spectral-scene":
                self._handle_spectral_scene(query)
            elif path == "/api/spectral-image":
                self._handle_spectral_image(query)
            else:
                self._send_json({"error": "Rota não encontrada."}, HTTPStatus.NOT_FOUND)
        except Exception as exc:  # pragma: no cover - resposta defensiva do servidor
            self._send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if path == "/api/chat":
            self._handle_chat()
            return
        if path == "/api/telegram/send":
            self._handle_telegram_send()
            return

        if path != "/api/processar-cenario":
            self._send_json({"error": "Rota não encontrada."}, HTTPStatus.NOT_FOUND)
            return

        body = self._read_json_body()
        slug = str(body.get("municipio", "")).strip().lower()
        municipality = get_municipality(slug)
        if municipality is None:
            self._send_json({"error": "Município não encontrado."}, HTTPStatus.NOT_FOUND)
            return
        self._send_json({"municipality": municipality, "alert": municipality["alert"], "pipeline_steps": municipality["pipeline_steps"]})

    def _handle_telegram_send(self) -> None:
        body = self._read_json_body()
        language = str(body.get("language", "pt")).strip().lower()
        if language not in {"pt", "en"}:
            language = "pt"

        slug = str(body.get("municipality") or body.get("municipio") or "").strip().lower()
        municipality = get_municipality(slug)
        if municipality is None:
            self._send_json({"error": "Município não encontrado."}, HTTPStatus.NOT_FOUND)
            return

        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        if not token or not chat_id:
            self._send_json(
                {
                    "error": (
                        "Telegram não configurado. Defina TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID "
                        "no arquivo .env do servidor."
                    )
                },
                HTTPStatus.SERVICE_UNAVAILABLE,
            )
            return

        message = self._telegram_alert_message(municipality, language)
        endpoint = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message[:4096],
            "disable_web_page_preview": True,
        }

        try:
            response = requests.post(endpoint, json=payload, timeout=20)
            response_payload = response.json()
        except requests.RequestException as exc:  # pragma: no cover - integração externa
            print(f"[techguard-municipal] Falha no envio Telegram: {type(exc).__name__}")
            self._send_json(
                {"error": "Não foi possível conectar ao Telegram. Verifique internet, permissões de rede e configuração do bot."},
                HTTPStatus.BAD_GATEWAY,
            )
            return
        except ValueError:  # pragma: no cover - resposta externa inesperada
            self._send_json({"error": "Telegram retornou uma resposta inválida."}, HTTPStatus.BAD_GATEWAY)
            return

        if not response.ok or not response_payload.get("ok"):
            detail = response_payload.get("description") or f"HTTP {response.status_code}"
            self._send_json({"error": f"Telegram retornou erro: {detail}"}, HTTPStatus.BAD_GATEWAY)
            return

        result = response_payload.get("result") if isinstance(response_payload.get("result"), dict) else {}
        result_chat = result.get("chat") if isinstance(result.get("chat"), dict) else {}
        self._send_json(
            {
                "status": "sent",
                "municipality": municipality["slug"],
                "message_id": result.get("message_id"),
                "chat_id": str(result_chat.get("id", chat_id)),
            }
        )

    def _handle_chat(self) -> None:
        body = self._read_json_body()
        language = str(body.get("language", "pt")).strip().lower()
        if language not in {"pt", "en"}:
            language = "pt"
        message = str(body.get("message", "")).strip()
        if not message:
            self._send_json({"error": "Envie uma pergunta para o assistente."}, HTTPStatus.BAD_REQUEST)
            return

        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            self._send_json(
                {"error": "Gemini não configurado. Defina a variável de ambiente GEMINI_API_KEY no servidor."},
                HTTPStatus.SERVICE_UNAVAILABLE,
            )
            return

        slug = str(body.get("municipality", "blumenau")).strip().lower()
        state = build_state()
        municipality = next((item for item in state["municipalities"] if item["slug"] == slug), state["municipalities"][0])
        context = self._build_chat_context(state, municipality)
        contents = self._gemini_contents(body.get("history", []), message, context)
        model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "system_instruction": {
                "parts": [{"text": self._chat_system_instruction(language)}],
            },
            "contents": contents,
            "generationConfig": {
                "maxOutputTokens": 1000,
            },
        }

        try:
            response = requests.post(
                endpoint,
                headers={
                    "x-goog-api-key": api_key,
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=35,
            )
            response.raise_for_status()
            reply = self._extract_gemini_text(response.json())
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "sem status"
            self._send_json({"error": f"Gemini retornou erro ({status}). Verifique chave, modelo e limite gratuito."}, HTTPStatus.BAD_GATEWAY)
            return
        except Exception as exc:  # pragma: no cover - integrações externas
            self._send_json({"error": f"Não foi possível consultar o Gemini: {exc}"}, HTTPStatus.BAD_GATEWAY)
            return

        self._send_json({"reply": reply, "model": model, "municipality": municipality["slug"], "language": language})

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        print(f"[techguard-municipal] {self.address_string()} - {format % args}")

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        data = self.rfile.read(length).decode("utf-8")
        parsed = json.loads(data)
        if not isinstance(parsed, dict):
            raise ValueError("Corpo da requisição deve ser um objeto JSON.")
        return parsed

    def _serve_static(self, path: Path) -> None:
        resolved = path.resolve()
        if not resolved.exists() or not resolved.is_file():
            self._send_json({"error": "Arquivo não encontrado."}, HTTPStatus.NOT_FOUND)
            return

        content_type = CONTENT_TYPES.get(resolved.suffix.lower(), "application/octet-stream")
        data = resolved.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _handle_nowcasting(self, query: dict[str, list[str]]) -> None:
        municipality = self._municipality_from_query(query)
        if municipality is None:
            self._send_json({"error": "Município não encontrado."}, HTTPStatus.NOT_FOUND)
            return
        self._send_json(
            {
                "municipality": municipality["slug"],
                "nowcasting": municipality["nowcasting"],
                "legend": depth_legend(),
            }
        )

    def _handle_nowcasting_image(self, query: dict[str, list[str]]) -> None:
        municipality = self._municipality_from_query(query)
        if municipality is None:
            self._send_json({"error": "Município não encontrado."}, HTTPStatus.NOT_FOUND)
            return

        width = int(self._query_value(query, "width", "512"))
        height = int(self._query_value(query, "height", "512"))
        try:
            data, result = render_nowcast_png(municipality, width=width, height=height)
        except NowcastUnavailable as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.SERVICE_UNAVAILABLE)
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Nowcasting-Model", result["model"]["name"])
        self.send_header("X-Nowcasting-MaxDepth", str(result["max_depth_m"]))
        self.send_header("X-Nowcasting-Horizon", str(result["horizon_minutes"]))
        self.end_headers()
        self.wfile.write(data)

    def _handle_spectral_scene(self, query: dict[str, list[str]]) -> None:
        municipality = self._municipality_from_query(query)
        if municipality is None:
            self._send_json({"error": "Município não encontrado."}, HTTPStatus.NOT_FOUND)
            return
        center = municipality["center"]
        scene = get_operational_scene(float(center["longitude"]), float(center["latitude"]))
        self._send_json({"municipality": municipality["slug"], "scene": scene.to_dict()})

    def _handle_spectral_image(self, query: dict[str, list[str]]) -> None:
        municipality = self._municipality_from_query(query)
        if municipality is None:
            self._send_json({"error": "Município não encontrado."}, HTTPStatus.NOT_FOUND)
            return

        mode = self._query_value(query, "modo", "rgb")
        width = int(self._query_value(query, "width", "960"))
        height = int(self._query_value(query, "height", "540"))
        center = municipality["center"]
        data, scene = render_spectral_png(
            float(center["longitude"]),
            float(center["latitude"]),
            mode,
            width=width,
            height=height,
        )
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Pragma", "no-cache")
        self.send_header("X-Spectral-Scene", scene.item_id)
        self.send_header("X-Spectral-Datetime", scene.datetime)
        if scene.local_cloud_cover is not None:
            self.send_header("X-Spectral-Local-Cloud", str(scene.local_cloud_cover))
        self.end_headers()
        self.wfile.write(data)

    def _build_chat_context(self, state: dict[str, Any], municipality: dict[str, Any]) -> dict[str, Any]:
        context = {
            "generated_at": state["generated_at"],
            "data_status": state["data_status"],
            "summary": state["summary"],
            "selected_municipality": {
                "name": municipality["name"],
                "slug": municipality["slug"],
                "risk_level": municipality["risk_level"],
                "risk_label": municipality["risk_label"],
                "scenario": municipality["scenario"],
                "kpis": municipality["kpis"],
                "alert": municipality["alert"],
                "official_cache": municipality["official_cache"],
                "evidence": municipality["evidence"],
                "nowcasting": municipality["nowcasting"],
            },
            "nowcasting_model": state["evidence"]["nowcasting_model"],
            "municipalities_overview": [
                {
                    "name": item["name"],
                    "risk_label": item["risk_label"],
                    "area": item["scenario"]["area_label"],
                    "kpis": item["kpis"],
                }
                for item in state["municipalities"]
            ],
            "sources": state["sources"],
            "spectral_source": state["evidence"]["spectral_source"],
            "spectral_indices": state["evidence"]["spectral_indices"],
        }

        try:
            center = municipality["center"]
            scene = get_operational_scene(float(center["longitude"]), float(center["latitude"]))
            context["sentinel_scene"] = scene.to_dict()
        except Exception:
            context["sentinel_scene"] = {"status": "indisponível no momento"}

        return context

    @staticmethod
    def _chat_system_instruction(language: str = "pt") -> str:
        if language == "en":
            return (
                "You are the TechGuard Climate AI assistant, a proof of concept for artificial intelligence applied to climate "
                "and flood alerts for municipalities in Santa Catarina, Brazil. Always answer in English. "
                "Provide complete responses with finished sentences, in up to 5 sentences or up to 5 short bullets. "
                "Do not use Markdown with asterisks; if you need a list, use lines that start with a hyphen. "
                "Use only the DASHBOARD CONTEXT sent in the latest message to explain results, metrics, evidence, "
                "data sources, simulated/cache/model origins and Sentinel-2 indices. Be clear, concise and technical without exaggeration. "
                "Do not invent data, do not say simulated sensors or cached sources are real time, and highlight uncertainty when it exists. "
                "The nowcasting layer is different: a Mini U-RNN (ConvGRU) is actually loaded in PyTorch and run on the server for each "
                "municipality, so predicted depth is genuine model output - but it was trained on the UrbanFlood24 dataset and is not a "
                "hydraulic model calibrated for these municipalities. "
                "When the question involves emergency decisions, explain that the dashboard is demonstrative and that operational decisions "
                "must follow Civil Defense and official protocols."
            )
        return (
            "Você é o assistente do TechGuard Climate AI, uma prova de conceito de inteligência artificial aplicada ao clima "
            "e alerta de enchentes para municípios de Santa Catarina. Responda sempre em português do Brasil. "
            "Entregue respostas completas, com frases finalizadas, em até 5 frases ou até 5 bullets curtos. "
            "Não use Markdown com asteriscos; se precisar listar, use linhas iniciadas por hífen. "
            "Use somente o CONTEXTO DO PAINEL enviado na última mensagem para explicar resultados, métricas, evidências, "
            "fontes de dados, origem simulada/cache/modelo e índices Sentinel-2. Seja claro, objetivo e técnico sem exagero. "
            "Não invente dados, não diga que sensores ou bases simuladas são tempo real, e destaque incertezas quando existirem. "
            "A camada de nowcasting é diferente: um Mini U-RNN (ConvGRU) é de fato carregado em PyTorch e executado no servidor para cada "
            "município, então a profundidade prevista é saída real de modelo - mas ele foi treinado no UrbanFlood24 e não é um modelo "
            "hidráulico calibrado para esses municípios. "
            "Quando a pergunta envolver decisão de emergência, explique que o painel é demonstrativo e que a decisão operacional "
            "deve seguir Defesa Civil e protocolos oficiais."
        )

    def _gemini_contents(self, history: Any, message: str, context: dict[str, Any]) -> list[dict[str, Any]]:
        contents = []
        if isinstance(history, list):
            for item in history[-8:]:
                if not isinstance(item, dict):
                    continue
                text = str(item.get("text", "")).strip()
                if not text:
                    continue
                role = "model" if item.get("role") == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": text[:1200]}]})

        user_prompt = (
            f"PERGUNTA DO USUÁRIO:\n{message[:1600]}\n\n"
            f"CONTEXTO DO PAINEL:\n{json.dumps(context, ensure_ascii=False, indent=2)}"
        )
        contents.append({"role": "user", "parts": [{"text": user_prompt}]})
        return contents

    @staticmethod
    def _extract_gemini_text(payload: dict[str, Any]) -> str:
        candidates = payload.get("candidates") or []
        if not candidates:
            return "O Gemini não retornou uma resposta para esta pergunta."
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "\n".join(str(part.get("text", "")).strip() for part in parts if part.get("text"))
        return text or "O Gemini retornou uma resposta vazia."

    @staticmethod
    def _telegram_alert_message(municipality: dict[str, Any], language: str = "pt") -> str:
        alert = municipality["alert"]
        if language == "en":
            risk = {
                "safe": "Safe",
                "attention": "Attention",
                "alert": "Alert",
                "critical": "Critical",
            }.get(alert["risk_level"], alert["risk_label"])
            return "\n".join(
                [
                    "TechGuard Climate AI",
                    f"Alert: {risk} in {municipality['name']}",
                    f"Event: {alert['event']}",
                    f"Area: {alert['area']}",
                    f"Horizon: {alert['horizon_minutes']} min",
                    f"Severity: {alert['severity']} | Urgency: {alert['urgency']} | Certainty: {alert['certainty']}",
                    "",
                    alert["mobile_message"],
                    "",
                    "Origin: demonstration pipeline. Confirm operational decisions with Civil Defense and official protocols.",
                    f"ID: {alert['identifier']}",
                ]
            )

        return "\n".join(
            [
                "TechGuard Climate AI",
                f"Alerta: {alert['risk_label']} em {municipality['name']}",
                f"Evento: {alert['event']}",
                f"Área: {alert['area']}",
                f"Horizonte: {alert['horizon_minutes']} min",
                (
                    f"Severidade: {TechGuardHandler._cap_label_pt(alert['severity'])} | "
                    f"Urgência: {TechGuardHandler._cap_label_pt(alert['urgency'])} | "
                    f"Certeza: {TechGuardHandler._cap_label_pt(alert['certainty'])}"
                ),
                "",
                alert["mobile_message"],
                "",
                "Origem: pipeline demonstrativo. Confirme decisões operacionais com a Defesa Civil e protocolos oficiais.",
                f"ID: {alert['identifier']}",
            ]
        )

    @staticmethod
    def _cap_label_pt(value: str) -> str:
        return {
            "Immediate": "Imediata",
            "Expected": "Esperada",
            "Likely": "Provável",
            "Possible": "Possível",
            "Extreme": "Extrema",
            "Severe": "Severa",
            "Moderate": "Moderada",
            "Minor": "Baixa",
        }.get(value, value)

    def _municipality_from_query(self, query: dict[str, list[str]]) -> dict[str, Any] | None:
        slug = self._query_value(query, "municipio", "blumenau").strip().lower()
        return get_municipality(slug)

    @staticmethod
    def _query_value(query: dict[str, list[str]], key: str, default: str) -> str:
        values = query.get(key)
        if not values:
            return default
        return values[0]

    def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def run(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
    server = ThreadingHTTPServer((host, port), TechGuardHandler)
    print(f"TechGuard Municipal em http://{host}:{port}")
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor local da aplicação TechGuard Municipal.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()
    run(args.host, args.port)
