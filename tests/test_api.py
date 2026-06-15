from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_csv_export_uses_requested_columns() -> None:
    response = client.post(
        "/api/export/csv",
        json={"columns": ["wilayah", "nilai"], "rows": [{"wilayah": "Papua", "nilai": 12.5}]},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "wilayah,nilai" in response.content.decode("utf-8-sig")
    assert "Papua,12.5" in response.content.decode("utf-8-sig")
