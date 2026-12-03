import logging
import shlex
import subprocess
import time
from typing import List

from config.settings import (
    LLAMA_CPP_PATH, MODEL_PATH, MAX_TOKENS,
    CONTEXT_WINDOW, TEMPERATURE, SYSTEM_PROMPT,
    LLAMA_TIMEOUT, MAX_HISTORY_TURNS, LLAMA_EXTRA_ARGS,
)

logger = logging.getLogger(__name__)

IM_START = "<|im_start|>"
IM_END = "<|im_end|>"


class LlamaClient:
    def __init__(self):
        self.llama_path = LLAMA_CPP_PATH
        self.model_path = MODEL_PATH
        self.temperature = TEMPERATURE
        self.max_tokens = MAX_TOKENS
        self.timeout = LLAMA_TIMEOUT
        self.history: List[dict] = []
        self.last_used = time.monotonic()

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

    def clear_history(self):
        self.history = []
        self.last_used = time.monotonic()

    @staticmethod
    def _clean_response(raw: str) -> str:
        """Quita tokens de ChatML y marcadores de roles heredados sin cortar el texto útil."""
        text = raw.strip()

        # Algunas builds devuelven el turno completo, incluido el prefijo del asistente.
        prefix = f"{IM_START}assistant"
        if text.startswith(prefix):
            text = text[len(prefix):].lstrip("\r\n")

        for marker in (IM_END, IM_START, "\nUsuario:", "\nGatito:"):
            if marker in text:
                text = text.split(marker, 1)[0]

        return text.strip()
