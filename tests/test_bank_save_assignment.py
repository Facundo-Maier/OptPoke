"""Asignación explícita de tareas Bank anteriores a partidas configuradas."""
from app.db import connect


def make_game(client, name, save_name="Principal"):
    assert client.patch(f"/api/games/{name}", json={"available": True}).status_code == 200
    response = client.post("/api/game-saves", json={"game": name, "name": save_name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def old_task(db, game, pokemon, *, caught=0, home=0, goal_id=None):
    db.execute("INSERT OR IGNORE INTO bank_game_status(game) VALUES (?)", (game,))
    return db.execute(
        "INSERT INTO bank_tasks(game,pokemon,required,caught,in_home,goal_id,source_row)"
        " VALUES(?, ?, 3, ?, ?, ?, NULL)",
        (game, pokemon, caught, home, goal_id)).lastrowid


def test_assign_only_unassigned_tasks_of_selected_game(client):
    crystal=make_game(client,"Crystal")
    other=make_game(client,"Emerald")
    with connect() as db:
        a=old_task(db,"Crystal","Celebi",caught=2,home=1)
        b=old_task(db,"Crystal","Suicune",caught=1)
        c=old_task(db,"Emerald","Rayquaza",caught=3,home=1)
        already=old_task(db,"Crystal","Raikou")
        db.execute("UPDATE bank_tasks SET save_id=? WHERE id=?", (crystal, already))
    resp=client.post("/api/bank/assign-save",json={"game":"Crystal","save_id":crystal})
    assert resp.status_code==200,resp.text
    assert resp.json()=={"game":"Crystal","save_id":crystal,"assigned":2}
    with connect() as db:
        values={r["id"]:dict(r) for r in db.execute(
            "SELECT id,game,save_id,caught,in_home FROM bank_tasks")}
    assert values[a]["save_id"]==crystal and values[a]["caught"]==2 and values[a]["in_home"]==1
    assert values[b]["save_id"]==crystal
    assert values[c]["save_id"] is None and values[c]["game"]=="Emerald"
    assert values[already]["save_id"]==crystal
    assert client.post("/api/bank/assign-save",json={"game":"Crystal","save_id":crystal}).json()["assigned"]==0
    assert client.post("/api/bank/assign-save",json={"game":"Emerald","save_id":other}).json()["assigned"]==1


def test_invalid_or_foreign_save_never_modifies_tasks(client):
    crystal=make_game(client,"Crystal")
    with connect() as db:
        old_task(db,"Emerald","Rayquaza")
    missing=client.post("/api/bank/assign-save",json={"game":"Emerald","save_id":123456789})
    assert missing.status_code==422
    wrong=client.post("/api/bank/assign-save",json={"game":"Emerald","save_id":crystal})
    assert wrong.status_code==422
    assert client.patch("/api/games/Crystal",json={"available":False}).status_code==200
    disabled=client.post("/api/bank/assign-save",json={"game":"Crystal","save_id":crystal})
    assert disabled.status_code==422
    with connect() as db:
        assert db.execute("SELECT save_id FROM bank_tasks").fetchone()[0] is None


def test_bulk_assignment_preserves_dex_credit_import_floor_and_backup(client):
    save=make_game(client,"Crystal")
    goal=client.get("/api/goals?kind=normal&search=Bulbasaur").json()["items"][0]
    response=client.post("/api/bank",json={
        "game":"Crystal","pokemon":"Bulbasaur","shiny":False,
        "goal_id":goal["id"],"ot_origin":"own",
        "required":2,"caught":1,"in_home":1})
    assert response.status_code==201,response.text
    task_id=response.json()["id"]
    before=client.get("/api/bank?pending=false").json()["items"][0]
    home=client.get("/api/goals?kind=normal&search=Bulbasaur").json()["items"][0]["in_home"]
    result=client.post("/api/bank/assign-save",json={"game":"Crystal","save_id":save})
    assert result.status_code==200 and result.json()["assigned"]==1
    after=client.get("/api/bank?pending=false").json()["items"][0]
    assert after["id"]==task_id and after["save_id"]==save
    for field in ("game","caught","in_home","goal_id","synced_home","imported_home_floor","ot_origin"):
        assert before[field]==after[field], field
    assert client.get("/api/goals?kind=normal&search=Bulbasaur").json()["items"][0]["in_home"]==home
    backup=client.get("/api/backup").json()
    assert any(x["id"]==task_id and x["save_id"]==save for x in backup["data"]["bank_tasks"])
    restored=client.post("/api/backup",json=backup)
    assert restored.status_code==200,restored.text
    with connect() as db:
        assert db.execute("SELECT save_id FROM bank_tasks WHERE id=?",(task_id,)).fetchone()[0]==save


def test_create_unassigned_task_without_available_game_or_save(client):
    # Selecting a catalog game is enough to plan a task, even when unavailable.
    assert not next(g for g in client.get("/api/games").json() if g["name"] == "Crystal")["available"]
    created=client.post("/api/bank",json={
        "game":"Crystal","save_id":None,"pokemon":"Celebi",
        "required":2,"caught":0,"in_home":0
    })
    assert created.status_code==201,created.text
    task=created.json()
    assert task["game"]=="Crystal" and task["save_id"] is None
    assert task["caught"]==0 and task["in_home"]==0
    visible=client.get("/api/bank?pending=false").json()["items"]
    assert visible[0]["id"]==task["id"] and visible[0]["save_name"] is None
    assert client.get("/api/bank?pending=false&save_id=0").json()["items"][0]["id"]==task["id"]
    # Assigning later retains the same task and counters.
    save=make_game(client,"Crystal")
    changed=client.patch(f'/api/bank/{task["id"]}',json={"save_id":save})
    assert changed.status_code==200,changed.text
    assert changed.json()["id"]==task["id"]
    assert changed.json()["save_id"]==save
    assert changed.json()["caught"]==0 and changed.json()["in_home"]==0
