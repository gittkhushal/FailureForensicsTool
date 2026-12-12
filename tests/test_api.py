"""FastAPI surface tests that require no running Ollama instance."""

from fastapi.testclient import TestClient

import server


class FakeProvider:
    model = "fake-model"


def test_presets_endpoint_returns_all_scenarios():
    response = TestClient(server.app).get("/api/presets")

    assert response.status_code == 200
    assert len(response.json()["presets"]) == 4


def test_pipeline_factory_injects_one_provider_into_llm_steps():
    provider = FakeProvider()
    pipeline = server.create_pipeline(llm=provider)

    assert pipeline.steps["extraction"].llm is provider
    assert pipeline.steps["classification"].llm is provider
    assert pipeline.steps["summarization"].llm is provider
