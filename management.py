import sqlite3
import secrets
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, session, abort
)
from security import roles_required
import db

management = Blueprint("management", __name__)


@management.route("/admin/users", methods=["GET", "POST"])
@roles_required("admin")
def users():

    if "management_token" not in session:
        session["management_token"] = secrets.token_hex(32)

    if request.method == "POST":

        token = request.form.get("csrf_token", "")

        if not secrets.compare_digest(
            token, session["management_token"]
        ):
            abort(403)

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if not name or "@" not in email:
            flash("Enter a valid name and email.", "error")

        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")

        elif role not in ("student", "faculty"):
            flash("Invalid account role.", "error")

        else:
            try:
                db.create_account(name, email, password, role)
                flash("Account created successfully.", "success")

            except sqlite3.IntegrityError:
                flash("Email already exists.", "error")

        return redirect(url_for("management.users"))

    with db.connect() as con:

        accounts = con.execute("""
            SELECT id, name, email, role, face_user_id
            FROM accounts
            ORDER BY id DESC
        """).fetchall()

    return render_template(
        "dashboard/users.html",
        accounts=accounts,
        csrf_token=session["management_token"]
    )
