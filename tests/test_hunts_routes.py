"""Contratos HTTP que deben conservarse al extraer el módulo de cacerías."""


def test_hunt_routes_preserve_counts_phases_errors_and_response_shapes(client):
    created = client.post("/api/hunts", json={"pokemon": " Mew ", "probability": 0.1})
    assert created.status_code == 201
    hunt = created.json()
    assert hunt["pokemon"] == "Mew" and hunt["attempts"] == 0
    assert "cumulative" not in hunt

    hunt_id = hunt["id"]
    assert client.patch(f"/api/hunts/{hunt_id}", json={"delta": 4}).status_code == 200
    first = client.post(f"/api/hunts/{hunt_id}/phases", json={"at_attempt": 3, "note": "Fase"})
    assert first.status_code == 201
    assert isinstance(first.json()["id"], int)
    assert first.json()["at_attempt"] == 3 and first.json()["note"] == "Fase"
    assert client.post(f"/api/hunts/{hunt_id}/phases", json={"at_attempt": 5}).status_code == 422
    assert client.patch(f"/api/hunts/{hunt_id}", json={"attempts": 1, "delta": 1}).status_code == 422
    assert client.patch(f"/api/hunts/{hunt_id}", json={"delta": -5}).status_code == 422
    assert client.patch(f"/api/hunts/{hunt_id}", json={"status": None}).status_code == 422

    listed = client.get("/api/hunts").json()[0]
    assert listed["attempts"] == 4 and listed["recorded_phases"] == 1
    assert abs(listed["cumulative"] - (1 - 0.9**4)) < 1e-12
    assert [row["at_attempt"] for row in client.get(f"/api/hunts/{hunt_id}/phases").json()] == [3]
    assert client.patch("/api/hunts/999999", json={"delta": 1}).status_code == 404
    assert client.post("/api/hunts/999999/phases", json={"at_attempt": 0}).status_code == 404
    assert client.get("/api/hunts/999999/phases").json() == []
