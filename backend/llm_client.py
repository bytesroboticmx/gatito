import json
import logging
import shlex
import subprocess
import time
import urllib.error
import urllib.request
from typing import List

from config.settings import (
    LLM_BACKEND, OLLAMA_MODEL, OLLAMA_HOST, OLLAMA_TIMEOUT, OLLAMA_KEEP_ALIVE,
    LLAMA_CPP_PATH, MODEL_PATH, MAX_TOKENS,
    CONTEXT_WINDOW, TEMPERATURE, SYSTEM_PROMPT,
    LLAMA_TIMEOUT, MAX_HISTORY_TURNS, LLAMA_EXTRA_ARGS,
)

logger = logging.getLogger(__name__)

IM_START = "<|im_start|>"
IM_END = "<|im_end|>"


class BaseClient:
    """Interfaz común para los backends de Gatito (misma sesión, mismos métodos)."""

    def __init__(self):
        self.history: List[dict] = []
        self.last_used = time.monotonic()

    def generate_sync(self, user_message: str) -> str:
        raise NotImplementedError

    def clear_history(self):
        self.history = []
        self.last_used = time.monotonic()

    @staticmethod
    def _clean_response(raw: str) -> str:
        """Quita tokens de ChatML y marcadores de roles heredados sin cortar el texto útil."""
        text = (raw or "").strip()

        # Algunas builds devuelven el turno completo, incluido el prefijo del asistente.
        prefix = f"{IM_START}assistant"
        if text.startswith(prefix):
            text = text[len(prefix):].lstrip("\r\n")

        for marker in (IM_END, IM_START, "\nUsuario:", "\nGatito:"):
            if marker in text:
                text = text.split(marker, 1)[0]

        return text.strip()


class LlamaClient(BaseClient):
    """Backend original: llama.cpp ejecutado como proceso local."""

    def __init__(self):
        super().__init__()
        self.llama_path = LLAMA_CPP_PATH
        self.model_path = MODEL_PATH
        self.temperature = TEMPERATURE
        self.max_tokens = MAX_TOKENS
        self.timeout = LLAMA_TIMEOUT

    def _build_prompt(self, user_message: str) -> str:
        """Formato ChatML, que es el que espera TinyLlama-1.1B-Chat."""
        parts = [f"{IM_START}system\n{SYSTEM_PROMPT}{IM_END}"]

        for turn in self.history[-MAX_HISTORY_TURNS:]:
            parts.append(f"{IM_START}user\n{turn['user']}{IM_END}")
            parts.append(f"{IM_START}assistant\n{turn['assistant']}{IM_END}")

        parts.append(f"{IM_START}user\n{user_message}{IM_END}")
        parts.append(f"{IM_START}assistant\n")

        return "\n".join(parts)

    def generate_sync(self, user_message: str) -> str:
        self.last_used = time.monotonic()
        prompt = self._build_prompt(user_message)

        cmd = [
            self.llama_path,
            "-m", self.model_path,
            "-p", prompt,
            "--temp", str(self.temperature),
            "-n", str(self.max_tokens),
            "--ctx-size", str(CONTEXT_WINDOW),
            "--no-display-prompt",
        ]
        if LLAMA_EXTRA_ARGS:
            cmd.extend(shlex.split(LLAMA_EXTRA_ARGS))

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

            if result.returncode != 0:
                logger.error("llama.cpp error: %s", result.stderr[:500])
                return "Miau... algo salió mal con mi cabecita de gatito 🐱"

            response = self._clean_response(result.stdout)
            self.history.append({"user": user_message, "assistant": response})
            self.last_used = time.monotonic()

            return response if response else "Miau~ *te mira con curiosidad*"

        except subprocess.TimeoutExpired:
            logger.error("Timeout waiting for llama.cpp")
            return "Miau... me quedé pensando demasiado 😴"
        except FileNotFoundError:
            logger.error("llama.cpp not found at %s", self.llama_path)
            return "Miau! No encuentro mi cerebro de gatito... ¿está instalado llama.cpp? 🐱"
        except Exception as exc:
            logger.exception("Error generating response")
            return f"Miau... algo falló: {str(exc)[:50]} 💔"


class OllamaClient(BaseClient):
    """Backend Ollama: consume /api/chat del daemon local con el modelo tinyllama."""

    def __init__(self):
        super().__init__()
        self.model = OLLAMA_MODEL
        self.host = OLLAMA_HOST
        self.timeout = OLLAMA_TIMEOUT
        self.keep_alive = OLLAMA_KEEP_ALIVE
        self.temperature = TEMPERATURE
        self.max_tokens = MAX_TOKENS
        self.context_window = CONTEXT_WINDOW

    def _build_messages(self, user_message: str) -> List[dict]:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        for turn in self.history[-MAX_HISTORY_TURNS:]:
            messages.append({"role": "user", "content": turn["user"]})
            messages.append({"role": "assistant", "content": turn["assistant"]})

        messages.append({"role": "user", "content": user_message})
        return messages

    def generate_sync(self, user_message: str) -> str:
        self.last_used = time.monotonic()

        payload = {
            "model": self.model,
            "messages": self._build_messages(user_message),
            "stream": False,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
                "num_ctx": self.context_window,
            },
        }
        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))

            answer = self._clean_response(body.get("message", {}).get("content", ""))
            self.history.append({"user": user_message, "assistant": answer})
            self.last_used = time.monotonic()

            return answer if answer else "Miau~ *te mira con curiosidad*"

        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code == 404 or "not found" in detail.lower():
                logger.error("Modelo Ollama no encontrado: %s", detail[:200])
                return (f"Miau! No tengo el modelo '{self.model}'... "
                        f"ejecuta 'ollama pull {self.model}' 🐱")
            logger.error("Ollama HTTP %s: %s", exc.code, detail[:200])
            return "Miau... algo salió mal con mi cabecita de gatito 🐱"
        except urllib.error.URLError as exc:
            logger.error("Ollama no responde: %s", exc.reason)
            return "Miau! Ollama no responde... ¿iniciaste 'ollama serve'? 🐱"
        except TimeoutError:
            logger.error("Timeout esperando a Ollama")
            return "Miau... me quedé pensando demasiado 😴"
        except (ValueError, KeyError, AttributeError) as exc:
            logger.exception("Respuesta inválida de Ollama: %s", exc)
            return "Miau... Ollama me respondió algo raro 🐱"
        except Exception as exc:
            logger.exception("Error generando respuesta con Ollama")
            return f"Miau... algo falló: {str(exc)[:50]} 💔"


def create_client() -> BaseClient:
    """Fábrica única usada por el servidor para crear el cliente de cada sesión."""
    if LLM_BACKEND == "ollama":
        return OllamaClient()
    if LLM_BACKEND != "llama.cpp":
        logger.warning("LLM_BACKEND '%s' desconocido; usando llama.cpp", LLM_BACKEND)
    return LlamaClient()
