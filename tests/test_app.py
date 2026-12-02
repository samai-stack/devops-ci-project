import pytest

from taskmanager import __version__
from taskmanager.app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "version": __version__}


def test_create_and_get_task(client):
    resp = client.post("/tasks", json={"title": "CI", "priority": "high"})
    assert resp.status_code == 201
    task = resp.get_json()
    assert task["title"] == "CI"

    resp = client.get(f"/tasks/{task['id']}")
    assert resp.status_code == 200
    assert resp.get_json()["priority"] == "high"


def test_create_task_validation_error(client):
    resp = client.post("/tasks", json={"title": ""})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_create_task_without_body(client):
    resp = client.post("/tasks", data="not json")
    assert resp.status_code == 400


def test_get_missing_task_returns_404(client):
    resp = client.get("/tasks/999")
    assert resp.status_code == 404


def test_list_and_filter_tasks(client):
    client.post("/tasks", json={"title": "A"})
    client.post("/tasks", json={"title": "B"})
    client.post("/tasks/1/complete")

    assert len(client.get("/tasks").get_json()) == 2
    done = client.get("/tasks?done=true").get_json()
    pending = client.get("/tasks?done=false").get_json()
    assert [t["title"] for t in done] == ["A"]
    assert [t["title"] for t in pending] == ["B"]


def test_update_task(client):
    client.post("/tasks", json={"title": "Old"})
    resp = client.patch("/tasks/1", json={"title": "New"})
    assert resp.status_code == 200
    assert resp.get_json()["title"] == "New"


def test_delete_task(client):
    client.post("/tasks", json={"title": "Temp"})
    assert client.delete("/tasks/1").status_code == 204
    assert client.get("/tasks/1").status_code == 404


def test_stats(client):
    client.post("/tasks", json={"title": "A"})
    client.post("/tasks", json={"title": "B"})
    client.post("/tasks/2/complete")
    assert client.get("/stats").get_json() == {
        "total": 2, "done": 1, "pending": 1, "progress": 50.0,
    }


def test_metrics_endpoint(client):
    client.post("/tasks", json={"title": "A"})
    client.post("/tasks/1/complete")
    client.get("/tasks/999")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert 'http_requests_total{endpoint="/tasks",method="POST",status="201"}' in body
    assert 'endpoint="/tasks/<int:task_id>",method="GET",status="404"' in body
    assert 'taskmanager_tasks{state="done"} 1.0' in body
    assert "http_request_duration_seconds_bucket" in body


def test_unknown_url_is_counted_as_unmatched(client):
    assert client.get("/no-such-page").status_code == 404
    body = client.get("/metrics").get_data(as_text=True)
    assert 'endpoint="unmatched",method="GET",status="404"' in body
