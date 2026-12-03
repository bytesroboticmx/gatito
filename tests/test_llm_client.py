import subprocess
import unittest
from unittest.mock import Mock, patch

from backend.llm_client import IM_END, IM_START, LlamaClient


class PromptTests(unittest.TestCase):
    def test_uses_chatml_template(self):
        client = LlamaClient()
        prompt = client._build_prompt("Hola")

        self.assertTrue(prompt.startswith(f"{IM_START}system\n"))
        self.assertIn(f"{IM_START}user\nHola{IM_END}", prompt)
        self.assertTrue(prompt.endswith(f"{IM_START}assistant\n"))

    def test_respects_history_limit(self):
        client = LlamaClient()
        for index in range(5):
            client.history.append({"user": f"u{index}", "assistant": f"a{index}"})

        with patch("backend.llm_client.MAX_HISTORY_TURNS", 2):
            prompt = client._build_prompt("nuevo")

        self.assertNotIn(f"{IM_START}user\nu2{IM_END}", prompt)
        self.assertIn(f"{IM_START}user\nu3{IM_END}", prompt)
        self.assertIn(f"{IM_START}user\nu4{IM_END}", prompt)
        self.assertIn(f"{IM_START}user\nnuevo{IM_END}", prompt)
        self.assertEqual(prompt.count(f"{IM_START}assistant\n"), 3)


class CleanResponseTests(unittest.TestCase):
    def test_removes_chatml_tokens(self):
        raw = f"{IM_START}assistant\nMiau~ *ronronea*{IM_END}"
        self.assertEqual(LlamaClient._clean_response(raw), "Miau~ *ronronea*")

    def test_keeps_valid_multiline_text(self):
        raw = "Miau~\nSoy un gatito curioso"
        self.assertEqual(LlamaClient._clean_response(raw), raw)

    def test_removes_legacy_role_markers(self):
        self.assertEqual(LlamaClient._clean_response("Miau\nUsuario: otra pregunta"), "Miau")
        self.assertEqual(LlamaClient._clean_response("Miau\nGatito: otra respuesta"), "Miau")


class GenerateTests(unittest.TestCase):
    def test_flags_and_history(self):
        client = LlamaClient()
        result = Mock(returncode=0, stdout=f"Miau~{IM_END}", stderr="")

        with patch("backend.llm_client.subprocess.run", return_value=result) as run:
            response = client.generate_sync("Hola")

        self.assertEqual(response, "Miau~")
        self.assertEqual(client.history, [{"user": "Hola", "assistant": "Miau~"}])
        cmd = run.call_args.args[0]
        self.assertIn("--no-display-prompt", cmd)
        self.assertNotIn("-e", cmd)

    def test_timeout_returns_friendly_message_without_polluting_history(self):
        client = LlamaClient()

        with patch("backend.llm_client.subprocess.run",
                   side_effect=subprocess.TimeoutExpired(cmd="llama-cli", timeout=1)):
            response = client.generate_sync("Hola")

        self.assertIn("pensando demasiado", response)
        self.assertEqual(client.history, [])


if __name__ == "__main__":
    unittest.main()
