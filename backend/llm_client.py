import subprocess
import logging
from typing import List
from config.settings import (
    LLAMA_CPP_PATH, MODEL_PATH, MAX_TOKENS,
    CONTEXT_WINDOW, TEMPERATURE, SYSTEM_PROMPT,
    LLAMA_TIMEOUT, MAX_HISTORY_TURNS
)

logger = logging.getLogger(__name__)


class LlamaClient:
    def __init__(self):
        self.llama_path = LLAMA_CPP_PATH
        self.model_path = MODEL_PATH
        self.temperature = TEMPERATURE
        self.max_tokens = MAX_TOKENS
        self.timeout = LLAMA_TIMEOUT
        self.history: List[dict] = []

    def _build_prompt(self, user_message: str) -> str:
        prompt = f"{SYSTEM_PROMPT}\n\n"
        
        for turn in self.history[-MAX_HISTORY_TURNS:]:
            prompt += f"Usuario: {turn['user']}\n"
            prompt += f"Gatito: {turn['assistant']}\n"
        
        prompt += f"Usuario: {user_message}\n"
        prompt += "Gatito:"
        
        return prompt

    def generate_sync(self, user_message: str) -> str:
        prompt = self._build_prompt(user_message)
        
        cmd = [
            self.llama_path,
            "-m", self.model_path,
            "-p", prompt,
            "--temp", str(self.temperature),
            "-n", str(self.max_tokens),
            "--ctx-size", str(CONTEXT_WINDOW),
            "--no-display-prompt",
            "-e"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            if result.returncode != 0:
                logger.error(f"llama.cpp error: {result.stderr}")
                return "Miau... algo salió mal con mi cabecita de gatito 🐱"
            
            response = self._clean_response(result.stdout.strip())
            
            self.history.append({"user": user_message, "assistant": response})
            
            return response if response else "Miau~ *te mira con curiosidad*"
            
        except subprocess.TimeoutExpired:
            logger.error("Timeout waiting for llama.cpp")
            return "Miau... me quedé pensando demasiado 😴"
        except FileNotFoundError:
            logger.error(f"llama.cpp not found at {self.llama_path}")
            return "Miau! No encuentro mi cerebro de gatito... ¿está instalado llama.cpp? 🐱"
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"Miau... algo falló: {str(e)[:50]} 💔"

    def clear_history(self):
        self.history = []

    @staticmethod
    def _clean_response(raw: str) -> str:
        for marker in ("\nUsuario:", "\nGatito:"):
            if marker in raw:
                raw = raw.split(marker)[0].strip()
        return raw.strip()