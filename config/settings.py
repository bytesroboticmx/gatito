import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

LLAMA_CPP_PATH = os.getenv("LLAMA_CPP_PATH", "/usr/local/bin/llama-cli")
MODEL_PATH = os.getenv("MODEL_PATH", "/root/models/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf")

TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "256"))
CONTEXT_WINDOW = int(os.getenv("CONTEXT_WINDOW", "4096"))

SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))

LLAMA_TIMEOUT = int(os.getenv("LLAMA_TIMEOUT", "60"))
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

MAX_HISTORY_TURNS = int(os.getenv("MAX_HISTORY_TURNS", "10"))