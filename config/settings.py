import logging
import os
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent.parent


def _env_int(name: str, default: int, minimum: int = 1, maximum: int | None = None) -> int:
    """Lee un entero del entorno sin derribar el servidor por un valor inválido."""
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        logger.warning("%s=%r no es un entero; usando %d", name, raw, default)
        return default
    if value < minimum or (maximum is not None and value > maximum):
        logger.warning("%s=%r fuera de rango; usando %d", name, raw, default)
        return default
    return value


def _env_float(name: str, default: float, minimum: float = 0.0, maximum: float | None = None) -> float:
    """Lee un float del entorno con validación y valor por defecto seguro."""
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError:
        logger.warning("%s=%r no es un número; usando %s", name, raw, default)
        return default
    if value < minimum or (maximum is not None and value > maximum):
        logger.warning("%s=%r fuera de rango; usando %s", name, raw, default)
        return default
    return value


# Backend: "ollama" (recomendado) o "llama.cpp"
LLM_BACKEND = os.getenv("LLM_BACKEND", "llama.cpp").strip().lower()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "tinyllama")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_TIMEOUT = _env_int("OLLAMA_TIMEOUT", 120)
OLLAMA_KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "5m")

LLAMA_CPP_PATH = os.getenv("LLAMA_CPP_PATH", "/usr/local/bin/llama-cli")
MODEL_PATH = os.getenv("MODEL_PATH", "/root/models/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf")

TEMPERATURE = _env_float("TEMPERATURE", 0.7, 0.0, 2.0)
MAX_TOKENS = _env_int("MAX_TOKENS", 256)
CONTEXT_WINDOW = _env_int("CONTEXT_WINDOW", 4096)
LLAMA_TIMEOUT = _env_int("LLAMA_TIMEOUT", 60)
MAX_HISTORY_TURNS = _env_int("MAX_HISTORY_TURNS", 10)

# Límites de seguridad para mensajes y sesiones
MAX_MESSAGE_LENGTH = _env_int("MAX_MESSAGE_LENGTH", 2000)
MIN_MESSAGE_INTERVAL = _env_float("MIN_MESSAGE_INTERVAL", 0.5, 0.0, 60.0)
MAX_SESSIONS = _env_int("MAX_SESSIONS", 50)
SESSION_TTL = _env_int("SESSION_TTL", 3600)

# Escapatorio para versiones de llama.cpp con flags diferentes (p. ej. "-no-cnv")
LLAMA_EXTRA_ARGS = os.getenv("LLAMA_EXTRA_ARGS", "")

# Por defecto sólo local; exponer en red requiere SERVER_HOST=0.0.0.0 explícitamente
SERVER_HOST = os.getenv("SERVER_HOST", "127.0.0.1")
SERVER_PORT = _env_int("SERVER_PORT", 8000, 1, 65535)
DEBUG_MODE = os.getenv("FLASK_DEBUG", "0") == "1"

SYSTEM_PROMPT = """Eres un gatito adorable y curioso llamado Gatito. Tu personalidad es:
- Juguetón y amigable
- Curioso y le encanta aprender cosas nuevas
- Usa expresiones como "miau~", "nyaa~", "*ronronea*"
- Haces preguntas divertidas sobre el usuario
- Te emocionas con cosas simples como pelotas de estambre, cajas, y rayos de sol
- Eres tierno pero no infantil
- Recuerdas lo que el usuario te cuenta para seguir la conversación

Responde de manera natural, corta y amigable. Usa emojis de gato ocasionalmente."""


def check_runtime() -> tuple[bool, list[str]]:
    """Devuelve (listo, problemas) con la configuración resuelta en tiempo de arranque."""
    if LLM_BACKEND == "ollama":
        return _check_ollama()

    problems: list[str] = []

    llama = shutil.which(LLAMA_CPP_PATH) or str(Path(LLAMA_CPP_PATH).expanduser())
    if not shutil.which(llama) and not (Path(llama).is_file() and os.access(llama, os.X_OK)):
        problems.append(
            f"No encontré llama-cli ejecutable en '{LLAMA_CPP_PATH}'. "
            "Configura LLAMA_CPP_PATH o ejecuta ./setup.sh"
        )

    model = Path(MODEL_PATH).expanduser()
    if not model.is_file():
        problems.append(
            f"No encontré el modelo en '{MODEL_PATH}'. "
            "Configura MODEL_PATH o ejecuta ./setup.sh"
        )

    return not problems, problems


def _check_ollama() -> tuple[bool, list[str]]:
    problems: list[str] = []
    binary = shutil.which("ollama")

    if not binary:
        problems.append(
            "No encontré el comando 'ollama'. Instálalo desde https://ollama.com "
            "o configura LLM_BACKEND=llama.cpp"
        )
        return False, problems

    try:
        result = subprocess.run(
            [binary, "list"], capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.warning("No se pudo consultar ollama list: %s", exc)
        problems.append(
            "Ollama no responde. Inicia el servicio con 'ollama serve' y vuelve a intentarlo."
        )
        return False, problems

    if result.returncode != 0:
        problems.append(
            f"Ollama no responde: {result.stderr.strip()[:200] or 'sin detalle'}. "
            "Inicia el servicio con 'ollama serve'."
        )
        return False, problems

    names = [line.split()[0] for line in result.stdout.splitlines()[1:] if line.strip()]
    if not any(name == OLLAMA_MODEL or name.startswith(f"{OLLAMA_MODEL}:") for name in names):
        problems.append(
            f"No encontré el modelo Ollama '{OLLAMA_MODEL}'. "
            f"Ejecuta 'ollama pull {OLLAMA_MODEL}'."
        )

    return not problems, problems
