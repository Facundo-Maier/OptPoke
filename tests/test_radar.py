from math import isclose, prod

from app.hunts import radar


def test_radar_odds():
    for chain, checks in [(1, 9), (39, 164), (40, 328), (41, 328)]:
        expected = 1 - prod(1 - checks / 65536 * p for p in (.28, .48, .68, .88))
        assert isclose(radar.probability(chain), expected)


def test_radar_counter(client):
    data = {"pokemon": "Shinx", "method_key": "poke_radar"}
    assert client.post("/api/hunts", json=dict(data, game="Sword")).status_code == 422
    hunt = client.post("/api/hunts", json=dict(data, game="Diamond")).json()
    url = f"/api/hunts/{hunt['id']}"

    def change(**values):
        response = client.patch(url, json=values)
        assert response.status_code == 200, response.text
        return response.json()["instances"][0]

    assert change(attempts=39)["chain"] == 39
    full = change(delta=1)
    assert full["chain"] == 40 and full["scans"] == 0
    client.post(url + "/phases", json={"at_attempt": 40})
    scan = change(delta=1)
    assert scan["chain"] == 40 and scan["scans"] == 1
    assert isclose(client.get("/api/hunts").json()[0]["phase_cumulative"], radar.probability(40))
    assert change(delta=-1) == full
    assert change(reset_chain=True)["cumulative"] == full["cumulative"]
    assert change(delta=1)["chain"] == 1
    backup = client.get("/api/backup").json()
    assert client.post("/api/backup", json=backup).status_code == 200
    assert change(delta=1)["chain"] == 2
    change(status="paused")
    assert client.patch(url, json={"reset_chain": True}).status_code == 422
