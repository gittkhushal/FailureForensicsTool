import json

import pytest
import requests
from fastapi.testclient import TestClient

import server
from src.llm.provider import DEFAULT_GEMINI_MODEL
from src.storage.database import Database


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "Database", lambda: Database(str(tmp_path / "writing.db")))
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    return TestClient(server.app)


def test_gemini_correction_review_and_pdf_export(client, monkeypatch):
    replies = iter([{"corrected_text": "The logs are ready at 250 ms."},
                    {"overall_score": 1, "issues": []}])
    calls = []

    def post(url, *, headers, json, timeout):
        assert url.endswith(f"/{DEFAULT_GEMINI_MODEL}:generateContent")
        assert headers["x-goog-api-key"] == "test-key"
        assert json["generationConfig"]["responseMimeType"] == "application/json"
        calls.append(json["contents"][0]["parts"][0]["text"])
        return gemini_reply(next(replies))

    monkeypatch.setattr(requests, "post", post)
    response = client.post("/api/documents/proofread", json={
        "text": "The logs is ready at 250 ms.", "provider": "gemini"})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "completed"
    assert result["corrected_text"] == "The logs are ready at 250 ms."
    assert result["trace"]["metadata"]["writing_model"] == DEFAULT_GEMINI_MODEL
    assert len(calls) == 2
    pdf = client.post("/api/documents/proofread-pdf", json={
        "text": result["corrected_text"],
        "edits": [{field: edit[field] for field in ("original", "replacement", "reason")}
                  for edit in result["edits"]],
    })
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert len(calls) == 2


def test_gemini_quota_stays_unverified_and_hides_provider_details(client, monkeypatch):
    def post(*args, **kwargs):
        response = requests.Response()
        response.status_code = 429
        response._content = b'{"error": {"message": "sensitive provider details"}}'
        return response

    monkeypatch.setattr(requests, "post", post)
    response = client.post("/api/documents/proofread", json={"text": "A test.", "provider": "gemini"})
    assert response.json()["status"] == "partial"
    assert "choose local Qwen" in response.json()["errors"][0]["error"]
    assert "sensitive provider details" not in response.text


def test_gemini_without_key_returns_actionable_error(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    response = client.post("/api/documents/proofread", json={"text": "A test.", "provider": "gemini"})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def gemini_reply(data):
    response = requests.Response()
    response.status_code = 200
    response._content = json.dumps({"candidates": [{"finishReason": "STOP", "content": {"parts": [
        {"text": "internal reasoning", "thought": True}, {"text": json.dumps(data)},
    ]}}]}).encode()
    return response
