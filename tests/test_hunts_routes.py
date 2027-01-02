"""Contratos HTTP que deben conservarse al extraer el módulo de cacerías."""

from math import isclose


def test_delete_hunt_preserves_shared_saves_and_other_history(client):
    client.patch("/api/games/Sword", json={"available": True})
    saves = [client.post("/api/game-saves", json={"game": "Sword", "name": name}).json()["id"]
             for name in ("A", "B")]
    urls = []
    for _ in range(2):
        hunt = client.post("/api/hunts", json={"pokemon": "Lugia", "probability": .1}).json()
        url = f"/api/hunts/{hunt['id']}"
        urls.append(url)
        client.patch(url, json={"attempts": 10})
        client.post(url + "/phases", json={"at_attempt": 5})
        client.post(url + "/instances", json={"save_id": saves[0], "assign_history": True})
    client.post(urls[0] + "/instances", json={"save_id": saves[1]})
    client.patch(urls[0], json={"status": "paused"})
    before = client.get("/api/backup").json()["data"]
    assert len(before["hunt_instances"]) == 3 and len(before["hunt_phases"]) == 2
    assert client.delete(urls[0]).status_code == 200
    assert client.delete(urls[0]).status_code == 404
    after = client.get("/api/backup").json()["data"]
    assert after["game_saves"] == before["game_saves"]
    assert after["hunts"] == [row for row in before["hunts"] if row["id"] == hunt["id"]]
    for table in ("hunt_instances", "hunt_phases"):
        assert after[table] == [row for row in before[table] if row["hunt_id"] == hunt["id"]]
    client.patch(urls[1], json={"status": "completed"})
    assert client.delete(urls[1]).status_code == 200
    assert client.get("/api/hunts").json() == []


def test_inactive_hunts_lock_attempts_until_reactivated(client):
    hunt = client.post("/api/hunts", json={"pokemon": "Mew", "probability": .1}).json()
    url = f"/api/hunts/{hunt['id']}"
    client.patch(url, json={"attempts": 12})
    for status in ("paused", "completed"):
        assert client.patch(url, json={"status": status}).status_code == 200
        for change in ({"delta": 1}, {"delta": -1}, {"attempts": 0},
                       {"status": "active", "save_id": 0, "attempts": 13}):
            assert client.patch(url, json=change).status_code == 422
        saved = client.patch(url, json={"seconds_per_attempt": 15}).json()
        assert saved["attempts"] == 12 and saved["status"] == status
        assert client.patch(url, json={"status": "active"}).status_code == 200
        assert client.patch(url, json={"delta": 1}).json()["attempts"] == 13
        assert client.patch(url, json={"delta": -1}).json()["attempts"] == 12


def test_delete_phase_is_scoped_and_recalculates_current_probability(client):
    def create():
        hunt = client.post("/api/hunts", json={"pokemon": "Mew", "probability": .1}).json()
        return f"/api/hunts/{hunt['id']}"

    other, hunt = create(), create()
    client.patch(hunt, json={"attempts": 20})
    for attempt in (5, 15, 15):
        client.post(hunt + "/phases", json={"at_attempt": attempt})
    initial = client.get("/api/hunts").json()[0]
    first, second, last = initial["phases"]
    target = f"/phases/{last['id']}"
    assert client.delete(other + target).status_code == 404
    assert client.delete(hunt + target).status_code == 200
    assert client.delete(hunt + target).status_code == 404
    assert client.get("/api/hunts").json()[0]["phases"] == [first, second]
    client.delete(f"{hunt}/phases/{second['id']}")
    current = client.get("/api/hunts").json()[0]
    assert current["recorded_phases"] == 1 and current["phase_attempts"] == 15
    assert abs(current["phase_cumulative"] - (1 - .9**15)) < 1e-12
    assert current["attempts"] == 20 and current["cumulative"] == initial["cumulative"]
    client.delete(f"{hunt}/phases/{first['id']}")
    assert client.get("/api/hunts").json()[0]["phase_cumulative"] == initial["cumulative"]


def test_remove_unknown_phase_only_once(client):
    hunt = client.post("/api/hunts", json={"pokemon": "Mew", "probability": .1}).json()
    backup = client.get("/api/backup").json()
    backup["data"]["hunts"][0]["unknown_phases"] = 2
    assert client.post("/api/backup", json=backup).status_code == 200
    url = f"/api/hunts/{hunt['id']}/phases/unknown?expected=2"
    assert client.delete(url).status_code == 200
    assert client.delete(url).status_code == 422
    assert client.get("/api/hunts").json()[0]["recorded_phases"] == 1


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
    assert result["phase_attempts"] == 165
    assert abs(result["phase_cumulative"] - (1 - (299/300)**85 * .99**80)) < 1e-12
    client.post(url + "/phases", json={"at_attempt": 200, "note": "Golduck"})
    result = client.patch(url, json={"delta": 3, "save_id": saves[1]}).json()
    assert result["phase_attempts"] == 3
    assert abs(result["phase_cumulative"] - (1 - .99**3)) < 1e-12
    assert client.delete(f"/api/game-saves/{saves[0]}").status_code == 409
    backup = client.get("/api/backup").json()
    assert backup["version"] == 2
    assert client.post("/api/backup", json=backup).status_code == 200
    backup["data"]["hunt_instances"][0]["attempts"] = 999
    assert client.post("/api/backup", json=backup).status_code == 422
    restored = client.get("/api/hunts").json()[0]
    assert restored["recorded_phases"] == 2
    assert restored["phases"][-1]["note"] == "Golduck"
    assert restored["phases"][-1]["recorded_at"].endswith("Z")
    assert restored["phase_cumulative"] == result["phase_cumulative"]
    assert restored["instances"] == result["instances"]


def test_phase_probability_resets_without_changing_global_and_reads_old_logs(client):
    hunt = client.post("/api/hunts", json={"pokemon": "Mew", "probability": .1}).json()
    url = f"/api/hunts/{hunt['id']}"
    before = client.patch(url, json={"delta": 10}).json()
    assert before["phase_cumulative"] == before["cumulative"]
    client.post(url + "/phases", json={"at_attempt": 10, "note": "A"})
    after = client.get("/api/hunts").json()[0]
    assert after["phase_cumulative"] == 0 and after["cumulative"] == before["cumulative"]
    client.post(url + "/phases", json={"at_attempt": 4, "note": "B"})
    backup = client.get("/api/backup").json()
    for phase in backup["data"]["hunt_phases"]:
        del phase["recorded_at"], phase["attempts_by_save"]
    assert client.post("/api/backup", json=backup).status_code == 200
    current = client.patch(url, json={"delta": 2}).json()
    assert [p["note"] for p in current["phases"]] == ["B", "A"]
    assert current["phases"][0]["recorded_at"] is None
    assert current["phase_attempts"] == 2
    assert abs(current["phase_cumulative"] - .19) < 1e-12


def test_dv_breeding(client):
    data = {"pokemon": "Pichu", "game": "Crystal", "method_key": "dv_breeding", "shiny_charm": True}
    assert client.post("/api/hunts", json=data).status_code == 422
    for cross, eligible in (("ditto", 8), ("equal", 4), ("female_25", 6), ("male_25", 2)):
        hunt = client.post("/api/hunts", json=dict(data, dv_cross=cross)).json()
        assert hunt["probability"] == eligible / 512
        url = f"/api/hunts/{hunt['id']}"
        assert client.patch(url, json={"probability": .1}).status_code == 422
        assert isclose(client.patch(url, json={"delta": 1}).json()["cumulative"], eligible / 512)
    backup = client.get("/api/backup").json()
    assert client.post("/api/backup", json=backup).status_code == 200
    assert {h["dv_cross"] for h in client.get("/api/hunts").json()} == {
        "ditto", "equal", "female_25", "male_25"}


def test_methods_by_game_and_custom_hunts(client):
    catalog = client.get("/api/hunts/methods").json()
    keys = {row["game"]: [m["key"] for m in row["methods"]] for row in catalog}
    assert keys["Sword"] == keys["Shield"] == ["custom", "dynamax_adventures"]
    assert keys["Crystal"] == ["custom", "dv_breeding"]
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
