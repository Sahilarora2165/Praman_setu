from fastapi.testclient import TestClient

from app.main import app


def test_run_endpoint_smoke() -> None:
    client = TestClient(app)
    payload = {
        "filename": "target.py",
        "language": "python",
        "broken_code": "def add(a, b):\n    return a - b\n",
        "error_message": "Expected 5 but got -1",
        "test_code": "from target import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    }
    response = client.post("/api/run", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["accepted"] is True
    assert "return a + b" in body["final_code"]
