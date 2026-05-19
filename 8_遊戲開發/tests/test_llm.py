import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from offline_voice_ime.config import LLMConfig, OllamaConfig
from offline_voice_ime.llm import OllamaProvider


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self._send({"models": [{"name": "qwen2.5:7b"}]})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        self._send({"message": {"content": "測試完成。"}})

    def log_message(self, format, *args):  # noqa: A002, ANN001
        return

    def _send(self, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def test_ollama_provider_health_and_polish():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        config = LLMConfig(ollama=OllamaConfig(base_url=f"http://127.0.0.1:{server.server_port}", model="qwen2.5:7b"))
        provider = OllamaProvider(config)
        assert provider.health() == "ok"
        result = provider.polish("測試", "system", "user")
        assert result.text == "測試完成。"
    finally:
        server.shutdown()
