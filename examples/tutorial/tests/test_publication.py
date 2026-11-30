import sqlite3
from contextlib import closing

from flaskr.db import get_db

def test_draft_visibility_and_publication(app, client, auth):
    auth.login()
    response = client.post(
        "/create", data={"title": "Release draft", "body": "Private", "action": "draft"}
    )
    assert response.headers["Location"] == "/drafts"
    assert b"Release draft" in client.get("/drafts").data
    assert b"Release draft" not in client.get("/").data

    with app.app_context():
        post_id = get_db().execute(
            "SELECT id FROM post WHERE title = 'Release draft'"
        ).fetchone()["id"]

    auth.logout()
    assert client.get("/drafts").headers["Location"] == "/auth/login"
    assert b"Release draft" not in client.get("/").data
    client.post("/auth/register", data={"username":"reviewer", "password":"reviewer"})
    assert auth.login(username="reviewer", password="reviewer").status_code in (302, 303)
    assert b"Release draft" not in client.get("/drafts").data
    assert client.post(f"/{post_id}/publish").status_code == 403
    auth.logout()
    auth.login()
    assert client.post(f"/{post_id}/publish").headers["Location"] == "/"
    assert b"Release draft" in client.get("/").data
    assert b"Release draft" not in client.get("/drafts").data

def test_upgrade_keeps_existing_rows(runner, app, tmp_path):
    path = tmp_path / "legacy.sqlite"
    with closing(sqlite3.connect(path)) as legacy:
        legacy.executescript(
            "CREATE TABLE post (id INTEGER PRIMARY KEY, title TEXT);"
            "INSERT INTO POST VALUES (42, 'Existing release');"
        )

    app.config["DATABASE"] = path
    assert runner.invoke(args=["upgrade-publication"]).exit_code == 0
    assert runner.invoke(args=["upgrade-publication"]).exit_code == 0

    with app.app_context():
        row = get_db().execute("SELECT * FROM post WHERE id = 42").fetchone()
        assert row["title"] == "Existing release"
        assert row["is_draft"] == 0
