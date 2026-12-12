from fastapi.testclient import TestClient

import server
from src.pipeline.long_document import chunk_document


def test_chunks_preserve_all_source_text_and_stay_bounded():
    source = ("Methods\n\nRevenue was $842.5 million. The patient denied chest pain.\n" * 400) + "UNIQUE END"
    chunks = chunk_document(source)
    assert len(chunks) > 1
    assert "".join(chunk["text"] for chunk in chunks) == source
    assert all(len(chunk["text"]) <= 3200 for chunk in chunks)
    assert chunks[-1]["text"].endswith("UNIQUE END")


def test_long_endpoint_processes_every_part_and_marks_failure(monkeypatch):
    calls = []

    def fake_pipeline(req):
        calls.append(req.input_text)
        if len(calls) == 2:
            raise RuntimeError("provider unavailable")
        return {"trace": {"spans": [], "final_score": 0.9}, "failures": [],
                "final_document": {"status": "verified", "sections": [{"heading": "Findings", "items": [req.input_text]}],
                                   "citations": [{"claim": req.input_text, "source_quote": req.input_text}]}}

    monkeypatch.setattr(server, "run_pipeline", fake_pipeline)
    source = "Test section.\n\n" * 1700
    response = TestClient(server.app).post("/api/pipeline/run-document", json={"input_text": source, "inject_fault": False})
    assert response.status_code == 200
    body = response.json()
    assert "".join(calls) == source
    assert body["final_document"]["status"] == "partial"
    assert body["final_document"]["coverage"]["failed_parts"] == ["2"]
    assert len(body["chunk_results"]) == len(calls)
