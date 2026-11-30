from pathlib import Path

from flaskr import create_app
from flaskr.db import init_db

app = create_app()
database = Path(app.config["DATABASE"])
if database.exists():
    print(f"Using existing database: {database}")
else:
    with app.app_context():
        init_db()
    print(f"Initialized a new database: {database}")
