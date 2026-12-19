"""Contratos HTTP que deben conservarse al extraer el módulo de cacerías."""


def test_instances_preserve_history_and_combine_odds(client):
    client.patch("/api/games/Sword", json={"available": True})
    saves = [client.post("/api/game-saves", json={
        "game": "Sword", "name": name, "shiny_charm": charm}).json()["id"]
        for name, charm in [("A", False), ("B", True)]]
    hunt = client.post("/api/hunts", json={
        "pokemon": "Lugia", "method": "Dynamax Adventures", "probability": 1/300}).json()
    url = f"/api/hunts/{hunt['id']}"
    client.patch(url, json={"attempts": 120})
    client.post(url + "/phases", json={"at_attempt": 35, "note": "Fase"})
    old = client.get("/api/backup").json()
    assert old["version"] == 1 and "hunt_instances" not in old["data"]
    assert client.post("/api/backup", json=old).status_code == 200
    link = url + "/instances"
    result = client.post(link, json={"save_id": saves[1]}).json()
    assert result["game"] == "Sword"
    assert [i["attempts"] for i in result["instances"]] == [0, 120]
    assert client.post(link, json={"save_id": saves[1]}).status_code == 422
    assert client.post(link, json={"save_id": saves[0], "assign_history": True}).status_code == 201
    assert client.patch(url, json={"delta": 1}).status_code == 422
    assert client.patch(url, json={"delta": -1, "save_id": saves[1]}).status_code == 422
    result = client.patch(url, json={"delta": 80, "save_id": saves[1]}).json()
    assert result["attempts"] == 200
    assert abs(result["cumulative"] - (1 - (299/300)**120 * .99**80)) < 1e-12
    assert client.delete(f"/api/game-saves/{saves[0]}").status_code == 409
    backup = client.get("/api/backup").json()
    assert backup["version"] == 2
    assert client.post("/api/backup", json=backup).status_code == 200
    backup["data"]["hunt_instances"][0]["attempts"] = 999
    assert client.post("/api/backup", json=backup).status_code == 422
    restored = client.get("/api/hunts").json()[0]
    assert restored["recorded_phases"] == 1
    assert restored["instances"] == result["instances"]


def test_methods_by_game_and_custom_hunts(client):
    catalog = client.get("/api/hunts/methods").json()
    keys = {row["game"]: [m["key"] for m in row["methods"]] for row in catalog}
    assert keys["Sword"] == keys["Shield"] == ["custom", "dynamax_adventures"]
    assert keys["Crystal"] == ["custom"]
    data = {"pokemon": "Celebi", "game": "Crystal", "method_key": "dynamax_adventures"}
    assert client.post("/api/hunts", json=data).status_code == 422
    data.update(method_key="custom", method="Resets", probability=1/8192)
    hunt = client.post("/api/hunts", json=data).json()
    assert hunt["method"] == "Resets" and hunt["probability"] == 1/8192


def test_adventure_odds_use_matching_save_at_creation(client):
    client.patch("/api/games/Sword", json={"available": True})
    save = client.post("/api/game-saves", json={
        "game": "Sword", "name": "A", "shiny_charm": True}).json()
    data = {"pokemon": "Lugia", "game": "Shield", "method_key": "dynamax_adventures"}
    hunt = client.post("/api/hunts", json=data).json()
    assert hunt["probability"] == 1/300
    assert hunt["method"] == "Dynamax Adventures"
    data["save_id"] = save["id"]
    assert client.post("/api/hunts", json=data).status_code == 422
    data.update(game="Sword", probability=1/20)
    hunt = client.post("/api/hunts", json=data).json()
    assert hunt["probability"] == 1/100
    client.patch(f"/api/game-saves/{save['id']}", json={"shiny_charm": False})
    assert client.get("/api/hunts").json()[0]["probability"] == 1/100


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
