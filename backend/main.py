import json
import logging
import threading
import time
import uuid

from flask import Flask, jsonify, render_template
from flask_cors import CORS
from flask_sock import Sock
from simple_websocket import ConnectionClosed
from pathlib import Path

from backend.llm_client import BaseClient, create_client
from config.settings import (
    SERVER_HOST, SERVER_PORT, DEBUG_MODE, check_runtime, LLM_BACKEND,
    MAX_MESSAGE_LENGTH, MIN_MESSAGE_INTERVAL, MAX_SESSIONS, SESSION_TTL,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__,
            template_folder=str(Path(__file__).parent.parent / 'frontend'),
            static_folder=str(Path(__file__).parent.parent / 'frontend' / 'static'))
CORS(app)
sock = Sock(app)


class SessionManager:
    """Historial aislado por sesión, con límite de sesiones y caducidad."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sessions: dict[str, BaseClient] = {}
        self._last_request: dict[str, float] = {}

    def get(self, session_id: str) -> BaseClient:
        with self._lock:
            self._evict_expired()
            client = self._sessions.get(session_id)
            if client is None:
                if len(self._sessions) >= MAX_SESSIONS:
                    oldest = min(self._sessions, key=lambda sid: self._sessions[sid].last_used)
                    self._drop(oldest)
                client = create_client()
                self._sessions[session_id] = client
                self._last_request[session_id] = 0.0
            return client

    def allow_message(self, session_id: str) -> bool:
        """Rate limit mínimo por sesión para evitar lluvia de subprocesses."""
        with self._lock:
            now = time.monotonic()
            if now - self._last_request.get(session_id, 0.0) < MIN_MESSAGE_INTERVAL:
                return False
            self._last_request[session_id] = now
            return True

    def _evict_expired(self):
        now = time.monotonic()
        expired = [sid for sid, client in self._sessions.items()
                   if now - client.last_used > SESSION_TTL]
        for sid in expired:
            self._drop(sid)

    def _drop(self, session_id: str):
        self._sessions.pop(session_id, None)
        self._last_request.pop(session_id, None)


sessions = SessionManager()


def valid_session_id(value) -> bool:
    return (isinstance(value, str) and 1 <= len(value) <= 64
            and all(ch.isascii() and (ch.isalnum() or ch in "-_") for ch in value))


def safe_send(ws, payload: dict) -> bool:
    """Nunca filtra excepciones internas ni hace ruido al cerrar el socket."""
    try:
        ws.send(json.dumps(payload))
        return True
    except ConnectionClosed:
        return False
    except Exception as exc:
        logger.warning("No se pudo enviar por WebSocket: %s", exc)
        return False


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/health')
def health():
    ready, problems = check_runtime()
    return jsonify({
        "status": "healthy" if ready else "degraded",
        "service": "gatito",
        "backend": LLM_BACKEND,
        "model_ready": ready,
        "problems": problems,
    })


@sock.route('/ws')
def websocket(ws):
    logger.info("Client connected")
    session_id = None

    try:
        safe_send(ws, {
            "type": "system",
            "content": "¡Miau! ¡Hola! Soy Gatito 🐱 ¿De qué quieres hablar?~",
        })

        while True:
            try:
                data = ws.receive()
            except ConnectionClosed:
                break
            if data is None:
                break

            try:
                message_data = json.loads(data)
                if not isinstance(message_data, dict):
                    raise ValueError("payload no es un objeto")
            except (json.JSONDecodeError, ValueError):
                logger.warning("Mensaje WebSocket inválido")
                safe_send(ws, {"type": "error", "content": "Mensaje inválido"})
                continue

            if session_id is None:
                proposed = message_data.get("session_id")
                if valid_session_id(proposed):
                    session_id = proposed
                else:
                    session_id = uuid.uuid4().hex
                    safe_send(ws, {"type": "session", "session_id": session_id})

            client = sessions.get(session_id)

            if "action" in message_data:
                if message_data["action"] == "clear":
                    client.clear_history()
                    safe_send(ws, {"type": "system", "content": "Historial limpiado ✨"})
                continue

            user_message = message_data.get("message", "")
            if not isinstance(user_message, str):
                safe_send(ws, {"type": "error", "content": "Mensaje inválido"})
                continue

            user_message = user_message.strip()
            if not user_message:
                continue

            if len(user_message) > MAX_MESSAGE_LENGTH:
                safe_send(ws, {
                    "type": "error",
                    "content": f"Miau~ ese mensaje es muy largo (máx. {MAX_MESSAGE_LENGTH} caracteres)",
                })
                continue

            if not sessions.allow_message(session_id):
                safe_send(ws, {
                    "type": "error",
                    "content": "Miau... espera un segundito antes de escribir de nuevo 🐾",
                })
                continue

            logger.info("Received [session %s]: %s...", session_id[:8], user_message[:50])

            if not safe_send(ws, {
                "type": "status",
                "status": "thinking",
                "content": "Gatito está pensando...",
            }):
                break

            try:
                response = client.generate_sync(user_message)
            except Exception:
                logger.exception("Error inesperado generando respuesta")
                response = "Miau... algo salió mal con mi cabecita de gatito 🐱"

            if not safe_send(ws, {"type": "message", "content": response}):
                break

    except Exception:
        logger.exception("WebSocket error")
    finally:
        logger.info("Client disconnected")


if __name__ == '__main__':
    app.run(host=SERVER_HOST, port=SERVER_PORT, debug=DEBUG_MODE, load_dotenv=False)
