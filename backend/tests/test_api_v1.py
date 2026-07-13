import pytest

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_get_stats_empty(client):
    response = client.get("/api/v1/stats")
    assert response.status_code == 200
    assert response.json()["active_signals"] == 0
    assert response.json()["win_rate"] == "0%"

def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Welcome" in response.json()["message"]
