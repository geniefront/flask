import sqlite3
from datetime import datetime

import click
from flask import current_app
from flask import g
from flask.cli import with_appcontext


def get_db():
    """Connect to the application's configured database. The connection
    is unique for each request and will be reused if this is called
    again.
    """
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"], detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(e=None):
    """If this request connected to the database, close the
    connection.
    """
    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    """Clear existing data and create new tables."""
    db = get_db()

    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf8"))


@click.command("init-db")
def init_db_command():
    """Clear existing data and create new tables."""
    init_db()
    click.echo("Initialized the database.")

@click.command("upgrade-publication")
@with_appcontext
def upgrade_publication_command():
    """Add publication fields to an existing Flaskr detabbase."""
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")
        columns = {column["name"] for column in db.execute("PRAGMA table_info(post)")}

        if not columns:
            raise click.ClickException("Run init-db for a new detabase first.")

        if "is_draft" not in columns:
            db.execute(
                "ALTER TABLE post ADD COLUMN is_draft INTEGER NOT NULL DEFAULT 0"
                " CHECK (is_draft IN (0, 1))"
            )

        if "revision" not in columns:
            db.execute(
              "ALTER TABLE post ADD COLUMN revision INTEGER NOT NULL DEFAULT 1"
              " CHECK (revision >= 1)"
            )

    click.echo("Publication schema is ready.")

sqlite3.register_converter("timestamp", lambda v: datetime.fromisoformat(v.decode()))


def init_app(app):
    """Register database functions with the Flask app. This is called by
    the application factory.
    """
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(upgrade_publication_command)
