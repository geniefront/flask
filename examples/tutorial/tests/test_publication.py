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
        assert row["revision"] == 1

def test_stale_edit_retains_the_local_text_and_latest_version(client, auth, app):
    auth.login()
    latest = client.post(
        "/1/update", data={"title": "Editor A", "body": "Current copy", "revision": 1}
    )
    assert latest.status_code in (302, 303)

    stale = client.post(
        "/1/update", data={"title": "Editor B", "body": "Unsaved copy", "revision": 1}
    )
    assert stale.status_code == 409
    assert b"Current copy" in stale.data
    assert b"Unsaved copy" in stale.data
    assert b'Save reviewed edit' in stale.data

    with app.app_context():
        row = get_db().execute("SELECT title, revision FROM post WHERE id = 1").fetchone()
        assert (row["title"], row["revision"]) == ("Editor A", 2)

    reviewed = client.post(
        "/1/update", data={"title": "Reviewed edit", "body": "", "revision": 2}
    )
    assert reviewed.status_code in (302, 303)

    with app.app_context():
        row = get_db().execute("SELECT title, body, revision FROM post WHERE id = 1").fetchone()
        assert (row["title"], row["body"], row["revision"]) == ("Reviewed edit", "", 3)

def test_missing_revision_cannot_overwrite_post(client, auth):
    auth.login()
    response = client.post("/1/update", data={"title": "Missing revision", "body": ""})
    assert response.status_code == 400
    assert b"Missing revision" not in client.get("/").data

def test_publishing_invalidates_an_open_draft_form(client, auth, app):
    auth.login()
    with app.app_context():
        db = get_db()
        db.execute(
            "UPDATE post SET is_draft = 1 WHERE id = 1"
        )
        db.commit()

    assert client.post("/1/publish").status_code in (302, 303)
    assert client.post(
        "/1/update", data={"title": "Old draft", "body":"", "revision": 1}
    ).status_code == 409