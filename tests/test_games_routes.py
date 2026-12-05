"""Contratos HTTP y vínculo Bank al separar juegos y partidas."""


def test_game_save_routes_keep_errors_and_bank_link_transaction(client):
    missing = client.patch("/api/games/Inexistente", json={"available": True})
    assert missing.status_code == 404 and missing.json()["detail"] == "Juego no encontrado"
    null = client.patch("/api/games/Crystal", json={"available": None})
    assert null.status_code == 422 and null.json()["detail"] == "Valor nulo no permitido"
    assert client.patch("/api/games/Crystal", json={"available": True}).status_code == 200

    created = client.post("/api/game-saves", json={"game": "Crystal", "name": " Principal "})
    assert created.status_code == 201 and created.json()["name"] == "Principal"
    save_id = created.json()["id"]
    duplicate = client.post("/api/game-saves", json={"game": "Crystal", "name": "principal"})
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Ya existe una partida con ese nombre para el juego"
    assert client.patch(f"/api/game-saves/{save_id}", json={"name": "  "}).status_code == 422
    assert client.patch(f"/api/game-saves/{save_id}", json={"shiny_charm": None}).status_code == 422
    assert client.get("/api/game-saves").json()["items"][0]["name"] == "Principal"

    task = client.post("/api/bank", json={"game": "Crystal", "save_id": save_id,
                                          "pokemon": "Bulbasaur"})
    assert task.status_code == 201
    linked = client.delete(f"/api/game-saves/{save_id}")
    assert linked.status_code == 409
    assert linked.json()["detail"] == "Esta partida tiene tareas de Bank; reasignalas antes de eliminarla"
    assert client.get("/api/game-saves").json()["items"][0]["id"] == save_id
    assert client.patch(f"/api/bank/{task.json()['id']}", json={"save_id": None}).status_code == 200
    assert client.delete(f"/api/game-saves/{save_id}").status_code == 204
    assert client.delete(f"/api/game-saves/{save_id}").status_code == 404
