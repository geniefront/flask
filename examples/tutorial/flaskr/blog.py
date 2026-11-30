from flask import Blueprint
from flask import flash
from flask import g
from flask import redirect
from flask import render_template
from flask import request
from flask import url_for
from werkzeug.exceptions import abort

from .auth import login_required
from .db import get_db

bp = Blueprint("blog", __name__)


@bp.route("/")
def index():
    """Show all the posts, most recent first."""
    db = get_db()
    posts = db.execute(
        "SELECT p.id, title, body, created, author_id, username"
        " FROM post p JOIN user u ON p.author_id = u.id"
        " WHERE p.is_draft = 0 ORDER BY created DESC"
    ).fetchall()
    return render_template("blog/index.html", posts=posts)


def get_post(id, check_author=True):
    """Get a post and its author by id.

    Checks that the id exists and optionally that the current user is
    the author.

    :param id: id of post to get
    :param check_author: require the current user to be the author
    :return: the post with author information
    :raise 404: if a post with the given id doesn't exist
    :raise 403: if the current user isn't the author
    """
    post = (
        get_db()
        .execute(
            "SELECT p.id, title, body, created, author_id, username, is_draft, revision"
            " FROM post p JOIN user u ON p.author_id = u.id"
            " WHERE p.id = ?",
            (id,),
        )
        .fetchone()
    )

    if post is None:
        abort(404, f"Post id {id} doesn't exist.")

    if check_author and post["author_id"] != g.user["id"]:
        abort(403)

    return post


@bp.route("/create", methods=("GET", "POST"))
@login_required
def create():
    """Create a new post for the current user."""
    if request.method == "POST":
        title = request.form["title"]
        body = request.form["body"]
        error = None

        if not title:
            error = "Title is required."

        if error is not None:
            flash(error)
        else:
            db = get_db()
            is_draft = request.form.get("action") == "draft"
            db.execute(
                "INSERT INTO post (title, body, author_id, is_draft) VALUES (?, ?, ?, ?)",
                (title, body, g.user["id"], is_draft),
            )
            db.commit()
            destination = "blog.drafts" if is_draft else "blog.index"
            return redirect(url_for(destination))

    return render_template("blog/create.html")

@bp.get("/drafts")
@login_required
def drafts():
    """List drafts belonging to the signed-in author."""
    posts = get_db().execute(
        "SELECT id, title, body FROM post WHERE author_id = ? AND is_draft = 1"
        "  ORDER BY created DESC, id DESC",
        (g.user["id"],),
    ).fetchall()
    return render_template("blog/drafts.html", posts=posts)

@bp.post("/<int:id>/publish")
@login_required
def publish(id):
    """Publish a draft belonging to the signed-in author."""
    get_post(id)
    db = get_db()
    db.execute(
        "UPDATE post SET is_draft = 0, revision = revision + 1"
        " WHERE id = ? AND is_draft = 1",
        (id,)
    )
    db.commit()
    return redirect(url_for("blog.index"))

@bp.route("/<int:id>/update", methods=("GET", "POST"))
@login_required
def update(id):
    """Update a post if the current user is the author."""
    post = get_post(id)

    if request.method == "POST":
        title = request.form["title"]
        body = request.form["body"]
        error = None

        if not title:
            error = "Title is required."

        if error is not None:
            flash(error)
        else:
            db = get_db()
            revision = request.form.get("revision", type=int)
            if revision is None or revision < 1:
                abort(400, "A valid post revision is required.")

            result = db.execute(
                "UPDATE post SET title = ?, body = ?, revision = revision + 1"
                " WHERE id = ? AND revision = ?",
                (title, body, id, revision)
            )
            if result.rowcount == 0:
                db.rollback()
                latest = get_post(id)
                return render_template("blog/update.html", post=latest, conflict=True), 409
            db.commit()
            destination = "blog.drafts" if post["is_draft"] else "blog.index"
            return redirect(url_for(destination))

    return render_template("blog/update.html", post=post)


@bp.route("/<int:id>/delete", methods=("POST",))
@login_required
def delete(id):
    """Delete a post.

    Ensures that the post exists and that the logged in user is the
    author of the post.
    """
    get_post(id)
    db = get_db()
    db.execute("DELETE FROM post WHERE id = ?", (id,))
    db.commit()
    return redirect(url_for("blog.index"))
