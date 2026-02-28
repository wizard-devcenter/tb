from __future__ import annotations

import os
import sqlite3
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data.db"


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "change-me-in-production"),
        ADMIN_USERNAME=os.environ.get("ADMIN_USERNAME", "admin"),
        ADMIN_PASSWORD_HASH=os.environ.get(
            "ADMIN_PASSWORD_HASH", generate_password_hash("admin123")
        ),
        DATABASE=str(DB_PATH),
    )

    @app.before_request
    def before_request() -> None:
        g.db = get_db(app.config["DATABASE"])

    @app.teardown_request
    def teardown_request(_exc: BaseException | None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.route("/")
    def public_stats():
        stats = fetch_stats(g.db)
        total = sum(item["count"] for item in stats)
        return render_template("public.html", stats=stats, total=total)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "")
            password = request.form.get("password", "")

            if username == app.config["ADMIN_USERNAME"] and check_password_hash(
                app.config["ADMIN_PASSWORD_HASH"], password
            ):
                session["is_admin"] = True
                flash("Autentificare reușită.", "success")
                return redirect(url_for("admin"))

            flash("Date invalide.", "error")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Ai fost deconectat.", "success")
        return redirect(url_for("public_stats"))

    @app.route("/admin")
    @admin_required
    def admin():
        stats = fetch_stats(g.db)
        total = sum(item["count"] for item in stats)
        return render_template("admin.html", stats=stats, total=total)

    @app.route("/admin/chests", methods=["POST"])
    @admin_required
    def add_chest():
        chest_type = request.form.get("chest_type", "").strip()
        amount = request.form.get("amount", "1").strip()

        if not chest_type:
            abort(400, "Tipul cufărului este obligatoriu")

        try:
            amount_int = int(amount)
        except ValueError:
            abort(400, "Valoare invalidă")

        if amount_int <= 0:
            abort(400, "Valoarea trebuie să fie mai mare decât 0")

        upsert_chest(g.db, chest_type, amount_int)
        flash("Statistica a fost actualizată.", "success")
        return redirect(url_for("admin"))

    with app.app_context():
        init_db(app.config["DATABASE"])

    return app


def get_db(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(path: str) -> None:
    conn = get_db(path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chest_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chest_type TEXT NOT NULL UNIQUE,
            count INTEGER NOT NULL DEFAULT 0
        );
        """
    )
    conn.commit()
    conn.close()


def fetch_stats(conn: sqlite3.Connection) -> list[dict[str, int | str]]:
    rows = conn.execute(
        "SELECT chest_type, count FROM chest_stats ORDER BY count DESC, chest_type ASC"
    ).fetchall()
    return [
        {
            "chest_type": row["chest_type"],
            "count": row["count"],
        }
        for row in rows
    ]


def upsert_chest(conn: sqlite3.Connection, chest_type: str, amount: int) -> None:
    conn.execute(
        """
        INSERT INTO chest_stats (chest_type, count)
        VALUES (?, ?)
        ON CONFLICT(chest_type) DO UPDATE SET count = count + excluded.count;
        """,
        (chest_type, amount),
    )
    conn.commit()


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
