import io
import json
import unittest
import urllib.error
from unittest.mock import MagicMock, Mock, patch

from backend.llm_client import LlamaClient, OllamaClient, create_client
from config import settings


def fake_response(payload):
    response = MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps(payload).encode("utf-8")
    return response


class OllamaClientTests(unittest.TestCase):
    def test_generate_sync_uses_chat_endpoint(self):
        client = OllamaClient()

        with patch("backend.llm_client.urllib.request.urlopen",
                   return_value=fake_response({"message": {"content": "Miau~"}})) as urlopen:
            reply = client.generate_sync("Hola")

        self.assertEqual(reply, "Miau~")
        self.assertEqual(client.history, [{"user": "Hola", "assistant": "Miau~"}])

        request = urlopen.call_args.args[0]
        self.assertTrue(request.full_url.endswith("/api/chat"))
        self.assertEqual(request.get_method(), "POST")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], settings.OLLAMA_MODEL)
        self.assertIs(payload["stream"], False)
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertEqual(payload["messages"][-1], {"role": "user", "content": "Hola"})
        self.assertIn("temperature", payload["options"])
        self.assertIn("num_predict", payload["options"])

    def test_history_is_sent_as_chat_messages(self):
        client = OllamaClient()
        client.history = [{"user": "u1", "assistant": "a1"}]

        with patch("backend.llm_client.urllib.request.urlopen",
                   return_value=fake_response({"message": {"content": "a2"}})) as urlopen:
            client.generate_sync("u2")

        payload = json.loads(urlopen.call_args.args[0].data.decode("utf-8"))
        self.assertEqual(
            [(m["role"], m["content"]) for m in payload["messages"][1:]],
            [("user", "u1"), ("assistant", "a1"), ("user", "u2")],
        )

    def test_model_not_found_message(self):
        error = urllib.error.HTTPError(
            "http://localhost/api/chat", 404, "Not Found", {},
            io.BytesIO(b'{"error":"model not found"}'),
        )
        with patch("backend.llm_client.urllib.request.urlopen", side_effect=error):
            reply = OllamaClient().generate_sync("Hola")

        self.assertIn("ollama pull tinyllama", reply)
        self.assertEqual(OllamaClient().history, [])

    def test_daemon_down_message(self):
        with patch("backend.llm_client.urllib.request.urlopen",
                   side_effect=urllib.error.URLError("connection refused")):
            reply = OllamaClient().generate_sync("Hola")

        self.assertIn("ollama serve", reply)


class FactoryTests(unittest.TestCase):
    def test_backend_selection(self):
        with patch("backend.llm_client.LLM_BACKEND", "ollama"):
            self.assertIsInstance(create_client(), OllamaClient)
        with patch("backend.llm_client.LLM_BACKEND", "llama.cpp"):
            self.assertIsInstance(create_client(), LlamaClient)


class RuntimeCheckTests(unittest.TestCase):
    def test_ollama_ready_with_tinyllama(self):
        output = Mock(returncode=0, stdout="NAME\tID\ntinyllama:latest\t1234\n", stderr="")
        with patch.object(settings, "LLM_BACKEND", "ollama"), \
             patch("config.settings.shutil.which", return_value="/usr/bin/ollama"), \
             patch("config.settings.subprocess.run", return_value=output):
            ready, problems = settings.check_runtime()

        self.assertTrue(ready, problems)
        self.assertEqual(problems, [])

    def test_ollama_missing_model_reports_pull_command(self):
        output = Mock(returncode=0, stdout="NAME\tID\nllama3:latest\t1234\n", stderr="")
        with patch.object(settings, "LLM_BACKEND", "ollama"), \
             patch("config.settings.shutil.which", return_value="/usr/bin/ollama"), \
             patch("config.settings.subprocess.run", return_value=output):
            ready, problems = settings.check_runtime()

        self.assertFalse(ready)
        self.assertTrue(any("ollama pull tinyllama" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
