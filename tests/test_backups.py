"""Formato de respaldo v1 y reversión de restauraciones incompletas."""
from copy import deepcopy


def test_backup_export_shape_and_late_restore_failure_is_atomic(client):
    goal = client.get("/api/goals?kind=normal&search=Bulbasaur").json()["items"][0]
    assert client.patch(f"/api/goals/{goal['id']}", json={"in_home": 1}).status_code == 200
    task = client.post("/api/bank", json={"game": "Crystal", "pokemon": "Bulbasaur"})
    assert task.status_code == 201
    exported = client.get("/api/backup")
    assert exported.status_code == 200
    assert exported.headers["content-disposition"] == 'attachment; filename="optpoke-backup.json"'
    baseline = exported.json()
    assert baseline["format"] == "optpoke-backup" and baseline["version"] == 1
    assert "bank_tasks" in baseline["data"] and "game_saves" in baseline["data"]

    invalid = deepcopy(baseline)
    invalid["data"]["bank_tasks"][0]["game"] = "Fuera del catálogo Bank"
    response = client.post("/api/backup", json=invalid)
    assert response.status_code == 422
    assert response.json()["detail"].startswith("Respaldo inconsistente:")
    assert client.get("/api/backup").json() == baseline

    invalid = deepcopy(baseline)
    invalid["data"]["goals"][0]["campo_desconocido"] = 1
    response = client.post("/api/backup", json=invalid)
    assert response.status_code == 422 and response.json()["detail"] == "Campos inválidos en goals"
    assert client.get("/api/backup").json() == baseline
