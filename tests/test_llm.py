import io
import json
from src.llm import classify_question, llm_available


def enable(monkeypatch):
    monkeypatch.setenv("FACTORYIQ_ENABLE_LLM", "true")
    monkeypatch.setenv("OPENAI_API_KEY", "test-not-a-real-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")


def test_disabled_never_calls_network(monkeypatch):
    monkeypatch.delenv("FACTORYIQ_ENABLE_LLM", raising=False)
    def forbidden(*args, **kwargs):
        raise AssertionError("Network must not be used")
    monkeypatch.setattr("src.llm.urlopen", forbidden)
    assert not llm_available()
    assert classify_question("highest scrap line")[0] == "line_scrap"


def test_schema_and_data_minimization(monkeypatch):
    enable(monkeypatch)
    def fake(request, timeout):
        payload = json.loads(request.data)
        assert payload["input"] == "Where are rejects most costly?"
        assert payload["store"] is False
        assert "tools" not in payload
        assert payload["text"]["format"]["strict"] is True
        assert timeout == 20
        return io.StringIO(json.dumps({"status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": '{"intent":"priority"}'}]}]}))
    monkeypatch.setattr("src.llm.urlopen", fake)
    intent, mode = classify_question("Where are rejects most costly?")
    assert intent == "priority" and "LLM" in mode


def test_invalid_output_and_errors_fall_back(monkeypatch):
    enable(monkeypatch)
    monkeypatch.setattr("src.llm.urlopen", lambda *a, **kw: io.StringIO('{"status":"completed","output":[]}'))
    assert classify_question("highest scrap line") == ("line_scrap", "Offline fallback")
    def failed(*args, **kwargs):
        raise TimeoutError("credential-like provider error")
    monkeypatch.setattr("src.llm.urlopen", failed)
    assert classify_question("highest scrap line") == ("line_scrap", "Offline fallback")
