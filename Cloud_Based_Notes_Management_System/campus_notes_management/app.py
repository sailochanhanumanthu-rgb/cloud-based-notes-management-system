"""Cloud Based Notes Management System for Campus - Flask academic prototype."""
from __future__ import annotations

import os
import secrets
import sqlite3
import uuid
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import (
    Flask, abort, flash, g, redirect, render_template, request,
    send_from_directory, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx", "ppt", "pptx", "txt", "odt"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    department TEXT NOT NULL,
    semester TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subject TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    department TEXT NOT NULL,
    semester TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL UNIQUE,
    uploader_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    downloads INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notes_created ON notes(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notes_subject ON notes(subject);
"""


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret"),
        DATABASE=os.environ.get("DATABASE_PATH", str(Path(app.instance_path) / "campus_notes.sqlite3")),
        UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER", str(Path(app.instance_path) / "uploads")),
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES + 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    init_db(app)

    @app.before_request
    def attach_user_and_check_csrf():
        g.user = None
        user_id = session.get("user_id")
        if user_id:
            g.user = get_db().execute(
                "SELECT id, full_name, email, department, semester FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if g.user is None:
                session.clear()
        if request.method == "POST":
            submitted = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not secrets.compare_digest(submitted, expected):
                abort(400, description="Your form session expired. Please go back, refresh, and try again.")

    @app.context_processor
    def inject_template_values():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["csrf_token"], "current_year": datetime.now().year}

    @app.errorhandler(413)
    def file_too_large(_error):
        flash("The selected file is too large. Maximum upload size is 20 MB.", "error")
        return redirect(request.referrer or url_for("upload_note"))

    @app.route("/")
    def index():
        if not g.user:
            return render_template("index.html", notes=[], filters={})
        query = request.args.get("q", "").strip()
        subject = request.args.get("subject", "").strip()
        department = request.args.get("department", "").strip()
        semester = request.args.get("semester", "").strip()
        sql = """SELECT n.*, u.full_name AS uploader_name
                 FROM notes n JOIN users u ON u.id = n.uploader_id WHERE 1=1"""
        params: list[str] = []
        if query:
            sql += " AND (n.title LIKE ? OR n.subject LIKE ? OR n.description LIKE ? OR n.original_filename LIKE ?)"
            like = f"%{query}%"
            params.extend([like, like, like, like])
        if subject:
            sql += " AND n.subject LIKE ?"
            params.append(f"%{subject}%")
        if department:
            sql += " AND n.department = ?"
            params.append(department)
        if semester:
            sql += " AND n.semester = ?"
            params.append(semester)
        sql += " ORDER BY n.created_at DESC LIMIT 100"
        notes = get_db().execute(sql, params).fetchall()
        return render_template(
            "index.html", notes=notes,
            filters={"q": query, "subject": subject, "department": department, "semester": semester},
        )

    @app.route("/register", methods=("GET", "POST"))
    def register():
        if g.user:
            return redirect(url_for("index"))
        if request.method == "POST":
            name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            department = request.form.get("department", "").strip()
            semester = request.form.get("semester", "").strip()
            error = None
            if len(name) < 2 or len(name) > 80:
                error = "Enter your full name (2–80 characters)."
            elif "@" not in email or len(email) > 120:
                error = "Enter a valid email address."
            elif len(password) < 8:
                error = "Password must contain at least 8 characters."
            elif not department or not semester:
                error = "Select your department and semester."
            if error is None:
                try:
                    cursor = get_db().execute(
                        "INSERT INTO users(full_name,email,password_hash,department,semester,created_at) VALUES(?,?,?,?,?,?)",
                        (name, email, generate_password_hash(password), department, semester, now_iso()),
                    )
                    get_db().commit()
                    session.clear()
                    session["user_id"] = cursor.lastrowid
                    flash("Your account is ready. Welcome to Campus Notes!", "success")
                    return redirect(url_for("index"))
                except sqlite3.IntegrityError:
                    error = "An account with that email address already exists."
            flash(error, "error")
        return render_template("register.html")

    @app.route("/login", methods=("GET", "POST"))
    def login():
        if g.user:
            return redirect(url_for("index"))
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Email or password is incorrect.", "error")
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash("You are now signed in.", "success")
                return redirect(url_for("index"))
        return render_template("login.html")

    @app.route("/logout", methods=("POST",))
    @login_required
    def logout():
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("index"))

    @app.route("/upload", methods=("GET", "POST"))
    @login_required
    def upload_note():
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            subject = request.form.get("subject", "").strip()
            description = request.form.get("description", "").strip()
            department = request.form.get("department", "").strip()
            semester = request.form.get("semester", "").strip()
            uploaded = request.files.get("note_file")
            error = None
            if not title or len(title) > 120:
                error = "Enter a title (up to 120 characters)."
            elif not subject or len(subject) > 80:
                error = "Enter a subject (up to 80 characters)."
            elif not department or not semester:
                error = "Select the department and semester."
            elif not uploaded or not uploaded.filename:
                error = "Choose a notes file to upload."
            elif not allowed_file(uploaded.filename):
                error = "Unsupported file type. Upload PDF, DOC, DOCX, PPT, PPTX, ODT, or TXT."
            if error:
                flash(error, "error")
                return render_template("upload.html")

            original = secure_filename(uploaded.filename)
            extension = original.rsplit(".", 1)[1].lower()
            stored = f"{uuid.uuid4().hex}.{extension}"
            destination = Path(app.config["UPLOAD_FOLDER"]) / stored
            uploaded.save(destination)
            if destination.stat().st_size > MAX_UPLOAD_BYTES:
                destination.unlink(missing_ok=True)
                flash("The selected file is too large. Maximum upload size is 20 MB.", "error")
                return render_template("upload.html")
            get_db().execute(
                """INSERT INTO notes(title,subject,description,department,semester,original_filename,
                   stored_filename,uploader_id,created_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                (title, subject, description[:1000], department, semester, original, stored, g.user["id"], now_iso()),
            )
            get_db().commit()
            flash("Your notes have been uploaded and shared with the campus community.", "success")
            return redirect(url_for("my_notes"))
        return render_template("upload.html")

    @app.route("/my-notes")
    @login_required
    def my_notes():
        notes = get_db().execute(
            "SELECT * FROM notes WHERE uploader_id = ? ORDER BY created_at DESC", (g.user["id"],)
        ).fetchall()
        return render_template("my_notes.html", notes=notes)

    @app.route("/notes/<int:note_id>/download")
    @login_required
    def download_note(note_id: int):
        note = get_db().execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if note is None:
            abort(404)
        file_path = Path(app.config["UPLOAD_FOLDER"]) / note["stored_filename"]
        if not file_path.is_file():
            abort(404, description="The stored file is missing from the server.")
        get_db().execute("UPDATE notes SET downloads = downloads + 1 WHERE id = ?", (note_id,))
        get_db().commit()
        return send_from_directory(
            app.config["UPLOAD_FOLDER"], note["stored_filename"],
            as_attachment=True, download_name=note["original_filename"],
        )

    @app.route("/notes/<int:note_id>/delete", methods=("POST",))
    @login_required
    def delete_note(note_id: int):
        note = get_db().execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        if note is None:
            abort(404)
        if note["uploader_id"] != g.user["id"]:
            abort(403)
        get_db().execute("DELETE FROM notes WHERE id = ?", (note_id,))
        get_db().commit()
        (Path(app.config["UPLOAD_FOLDER"]) / note["stored_filename"]).unlink(missing_ok=True)
        flash("The note has been deleted.", "success")
        return redirect(url_for("my_notes"))

    return app


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.get("user") is None:
            flash("Please sign in to access campus notes.", "error")
            return redirect(url_for("login"))
        return view(**kwargs)
    return wrapped_view


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        connection = sqlite3.connect(current_app_config_database())
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def current_app_config_database() -> str:
    from flask import current_app
    return current_app.config["DATABASE"]


def close_db(_error=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app: Flask) -> None:
    database = Path(app.config["DATABASE"])
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    connection.commit()
    connection.close()
    app.teardown_appcontext(close_db)


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
