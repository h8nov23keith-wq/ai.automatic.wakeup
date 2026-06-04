import os
from fastapi.testclient import TestClient

os.environ["APP_API_KEY"] = "test-key"
os.environ["CODEX_ENABLED"] = "false"
os.environ["CASE_WORKSPACE"] = "."
os.environ["CASE_DATA_DIR"] = "/tmp/shodan-strategy-test-data"
os.environ["CASE_OUTPUTS_DIR"] = "/tmp/shodan-strategy-test-outputs"
os.environ["PUBLIC_BASE_URL"] = "http://testserver"

from automation_app.main import app  # noqa: E402


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_cases_requires_api_key():
    response = client.post("/cases", json={"case_name": "認証テスト"})
    assert response.status_code == 401


def test_create_case_job():
    response = client.post(
        "/cases",
        headers={"X-API-Key": "test-key"},
        json={
            "case_name": "テスト案件",
            "customer_name": "山田様",
            "product_or_service": "GRAND LIFE",
            "appointment_goal": "初回アポイントで平屋希望を確認する",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["job_id"]
    assert body["status"] in {"queued", "completed"}

    job = client.get(f"/jobs/{body['job_id']}", headers={"X-API-Key": "test-key"})
    assert job.status_code == 200
    job_body = job.json()
    assert job_body["case_name"] == "テスト案件"
    assert job_body["word_url"]
    assert job_body["ppt_url"]

    word_path = job_body["word_url"].replace("http://testserver", "")
    ppt_path = job_body["ppt_url"].replace("http://testserver", "")
    word = client.get(word_path)
    ppt = client.get(ppt_path)
    assert word.status_code == 200
    assert ppt.status_code == 200
    assert word.content[:2] == b"PK"
    assert ppt.content[:2] == b"PK"
