"""Fases con especie opcional: contratos API, respaldo y migración."""
from app.db import connect, initialize


def test_phase_species_note_and_probability_are_independent(client):
    hunt = client.post("/api/hunts", json={
        "pokemon": "Tapu Koko", "probability": 0.1
    }).json()
    url = f"/api/hunts/{hunt['id']}"
    before = client.patch(url, json={"attempts": 20}).json()
    created = client.post(url + "/phases", json={
        "at_attempt": 12, "species": "  Golduck  ",
        "note": "Encontrado durante cadena SOS",
    })
    assert created.status_code == 201, created.text
    assert created.json()["species"] == "Golduck"
    assert created.json()["note"] == "Encontrado durante cadena SOS"
    after = client.get("/api/hunts").json()[0]
    assert after["phases"][0]["species"] == "Golduck"
    assert after["phases"][0]["note"] == "Encontrado durante cadena SOS"
    assert after["attempts"] == before["attempts"]
    assert after["cumulative"] == before["cumulative"]
    assert abs(after["phase_cumulative"] - (1 - .9**8)) < 1e-12
    assert client.get(url + "/phases").json()[0]["species"] == "Golduck"
    assert client.delete(url + f"/phases/{created.json()['id']}").status_code == 200
    assert client.get("/api/hunts").json()[0]["phase_cumulative"] == before["cumulative"]


def test_legacy_phase_payload_and_blank_species_remain_valid(client):
    hunt = client.post("/api/hunts", json={
        "pokemon": "Mew", "probability": 0.1
    }).json()
    url = f"/api/hunts/{hunt['id']}/phases"
    old = client.post(url, json={"at_attempt": 0, "note": "Golduck"})
    assert old.status_code == 201
    assert old.json()["species"] is None
    blank = client.post(url, json={"at_attempt": 0, "species": "   "})
    assert blank.status_code == 201 and blank.json()["species"] is None
    assert client.post(url, json={"at_attempt": 0, "species": "x" * 101}).status_code == 422
    rows = client.get(url).json()
    assert [row["species"] for row in rows] == [None, None]
    assert rows[0]["note"] == "Golduck"


def test_species_survives_backup_and_old_backups_restore_as_unknown(client):
    hunt = client.post("/api/hunts", json={
        "pokemon": "Mew", "probability": 0.1
    }).json()
    url = f"/api/hunts/{hunt['id']}/phases"
    assert client.post(url, json={
        "at_attempt": 0, "species": "Pidgey", "note": "Primera"
    }).status_code == 201
    saved = client.get("/api/backup").json()
    assert saved["data"]["hunt_phases"][0]["species"] == "Pidgey"
    assert client.post("/api/backup", json=saved).status_code == 200
    assert client.get(url).json()[0]["species"] == "Pidgey"
    old = client.get("/api/backup").json()
    for row in old["data"]["hunt_phases"]:
        row.pop("species")
    assert client.post("/api/backup", json=old).status_code == 200
    after = client.get(url).json()[0]
    assert after["species"] is None and after["note"] == "Primera"
    invalid = client.get("/api/backup").json()
    invalid["data"]["hunt_phases"][0]["species"] = "   "
    assert client.post("/api/backup", json=invalid).status_code == 422
    assert client.get(url).json()[0]["species"] is None


def test_migration_retains_existing_phase_notes_without_inference(local_data):
    with connect() as db:
        db.execute("DROP TABLE hunt_phases")
        db.execute("""CREATE TABLE hunt_phases (
            id INTEGER PRIMARY KEY,
            hunt_id INTEGER NOT NULL REFERENCES hunts(id) ON DELETE CASCADE,
            at_attempt INTEGER NOT NULL CHECK (at_attempt >= 0),
            recorded_at TEXT,
            attempts_by_save TEXT,
            note TEXT NOT NULL DEFAULT ''
        )""")
        cur = db.execute(
            "INSERT INTO hunts(pokemon,probability) VALUES('Mew',0.1)")
        db.execute(
            "INSERT INTO hunt_phases(hunt_id,at_attempt,note) VALUES(?,?,?)",
            (cur.lastrowid, 0, "Golduck"))
    initialize()
    initialize()  # additive migration is idempotent
    with connect() as db:
        names = {row["name"] for row in db.execute("PRAGMA table_info(hunt_phases)")}
        assert "species" in names
        row = db.execute("SELECT note,species FROM hunt_phases").fetchone()
        assert row["note"] == "Golduck" and row["species"] is None
