from __future__ import annotations

from fastapi.testclient import TestClient


def test_liveness_probe(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "x-request-id" in response.headers
    assert "x-response-time-ms" in response.headers
