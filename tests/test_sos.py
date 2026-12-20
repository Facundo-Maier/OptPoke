from math import isclose

from app.hunts.sos import stats


def test_sos_rolls_at_boundaries_and_rollover():
    for game in ("Sun", "Moon", "Ultra Sun", "Ultra Moon"):
        for charm in (False, True):
            config = {"breaks": [], "charm": charm}
            for n, rolls in [(1, 1), (10, 1), (11, 5), (20, 5), (21, 9), (30, 9), (31, 13), (255, 13)]:
                assert stats(game, config, n - 1)["next_rolls"] == rolls + 2 * charm
            expected = 13 if game.startswith("Ultra") else 1
            assert stats(game, config, 255)["next_rolls"] == expected + 2 * charm
            assert stats(game, config, 266)["next_rolls"] == (13 if expected == 13 else 5) + 2 * charm


def test_sos_phase_reset_and_backup(client):
    data = {"game": "Sword", "method_key": "sos", "pokemon": "Pichu"}
    assert client.post("/api/hunts", json=data).status_code == 422
    data["game"] = "Moon"
    hunt = client.post("/api/hunts", json=data).json()
    url = f"/api/hunts/{hunt['id']}"
    first = client.patch(url, json={"attempts": 10}).json()
    assert first["instances"][0]["next_rolls"] == 5
    client.post(url + "/phases", json={"at_attempt": 10})
    second = client.patch(url, json={"delta": 1}).json()
    assert isclose(second["phase_cumulative"], 1 - (4095/4096)**5)
    reset = client.patch(url, json={"reset_chain": True}).json()
    assert reset["attempts"] == 11 and reset["instances"][0]["chain"] == 0
    assert reset["cumulative"] == second["cumulative"]
    current = client.patch(url, json={"delta": 1}).json()
    assert isclose(current["cumulative"], 1 - (4095/4096)**16)
    assert isclose(current["phase_cumulative"], 1 - (4095/4096)**6)
    assert client.patch(url, json={"probability": .5}).status_code == 422
    backup = client.get("/api/backup").json()
    assert client.post("/api/backup", json=backup).status_code == 200
    assert client.get("/api/hunts").json()[0]["instances"] == current["instances"]
    backup["data"]["hunts"][0]["sos_chains"] = '{}'
    assert client.post("/api/backup", json=backup).status_code == 422
    assert client.patch(url, json={"attempts": 9}).status_code == 422
    assert client.patch(url, json={"attempts": 10}).json()["instances"][0]["chain"] == 10


def test_sos_independent_chains_and_charm(client):
    client.patch("/api/games/Sun", json={"available": True})
    saves = [client.post("/api/game-saves", json={"game": "Sun", "name": name,
             "shiny_charm": charm}).json()["id"] for name, charm in [("A", False), ("B", True)]]
    hunt = client.post("/api/hunts", json={"pokemon": "Pichu", "game": "Sun", "method_key": "sos"}).json()
    url = f"/api/hunts/{hunt['id']}"
    client.patch(url, json={"delta": 12})
    client.patch(url, json={"reset_chain": True})
    client.post(url + "/instances", json={"save_id": saves[0], "assign_history": True})
    client.post(url + "/instances", json={"save_id": saves[1]})
    result = client.patch(url, json={"save_id": saves[1], "delta": 10}).json()
    assert [row["chain"] for row in result["instances"]] == [0, 10]
    assert [row["next_rolls"] for row in result["instances"]] == [1, 7]
    assert isclose(result["cumulative"], 1 - (4095/4096)**50)
