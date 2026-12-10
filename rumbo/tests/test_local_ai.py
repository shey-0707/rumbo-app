import io
import json
from app import local_ai


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps({"choices": [{"message": {"content": "respuesta de prueba"}}]}).encode()


def test_gemma_remota_envia_solicitud_y_devuelve_respuesta(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured["url"] = req.full_url
        captured["headers"] = dict(req.header_items())
        captured["body"] = json.loads(req.data.decode())
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(local_ai.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(local_ai, "OPENROUTER_KEY", "test-secret")
    monkeypatch.setattr(local_ai, "GEMMA_MODEL", "google/gemma-test:free")

    result = local_ai._generar_openrouter(["Responde hola"], {"type": "object", "properties": {"ok": {"type": "boolean"}}})

    assert result == "respuesta de prueba"
    assert captured["url"].endswith("/chat/completions")
    assert captured["body"]["model"] == "google/gemma-test:free"
    assert captured["body"]["response_format"] == {"type": "json_object"}
    assert "Responde hola" in captured["body"]["messages"][0]["content"]
    assert captured["timeout"] == 180


def test_gemma_remota_admite_imagenes(monkeypatch):
    captured = {}

    def fake_urlopen(req, timeout):
        captured["body"] = json.loads(req.data.decode())
        return FakeResponse()

    monkeypatch.setattr(local_ai.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(local_ai, "OPENROUTER_KEY", "test-secret")
    local_ai._generar_openrouter(["Describe la imagen", (b"fake-image", "image/png")])
    content = captured["body"]["messages"][0]["content"]
    assert content[1]["type"] == "image_url"
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")
