from flaskr import create_app
from flaskr.db import get_db
from werkzeug.security import generate_password_hash

with create_app().app_context():
    db = get_db()
    with db:
        for name in ("alex", "sam"):
            db.execute(
                "INSERT OR IGNORE INTO user(username, password) VALUES (?, ?)",
                (name, generate_password_hash("workshop-only")),
            )
        user_id = db.execute("SELECT id FROM user WHERE username='alex'").fetchone()[0]
        db.execute(
            "INSERT INTO post(title, body, author_id) "
            "SELECT ?, ?, ? WHERE NOT EXISTS(SELECT 1 FROM post WHERE title = ?)",
            ("Release playbook", "Initial copy.", user_id, "Release playbook"),
        )
print("Fictional accounts: alex and sam. Password: workshop-only.")
