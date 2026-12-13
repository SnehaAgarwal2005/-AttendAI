import sqlite3
import secrets

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, session, abort
)

from security import roles_required
import db

courses = Blueprint("courses", __name__)


def init_courses():

    with db.connect() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                semester INTEGER NOT NULL,
                section TEXT NOT NULL,
                faculty_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(faculty_id) REFERENCES accounts(id)
            )
        """)


@courses.route("/admin/courses", methods=["GET", "POST"])
@roles_required("admin")
def manage_courses():

    if "course_token" not in session:
        session["course_token"] = secrets.token_hex(32)

    if request.method == "POST":

        if not secrets.compare_digest(
            request.form.get("csrf_token", ""),
            session["course_token"]
        ):
            abort(403)

        code = request.form.get("code", "").strip().upper()
        name = request.form.get("name", "").strip()
        section = request.form.get("section", "").strip().upper()

        semester = request.form.get("semester", type=int)
        faculty_id = request.form.get("faculty_id", type=int)

        if not code or not name or not section or semester not in range(1, 9):
            flash("Enter valid course details.", "error")
            return redirect(url_for("courses.manage_courses"))

        try:

            with db.connect() as con:

                faculty = con.execute("""
                    SELECT id FROM accounts
                    WHERE id=? AND role='faculty'
                """, (faculty_id,)).fetchone()

                if not faculty:
                    flash("Select a valid faculty member.", "error")
                    return redirect(url_for("courses.manage_courses"))

                con.execute("""
                    INSERT INTO courses
                    (code, name, semester, section, faculty_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (code, name, semester, section, faculty_id))

            flash("Course created successfully.", "success")

        except sqlite3.IntegrityError:
            flash("Course code already exists.", "error")

        return redirect(url_for("courses.manage_courses"))

    with db.connect() as con:

        faculty = con.execute("""
            SELECT id, name FROM accounts
            WHERE role='faculty'
            ORDER BY name
        """).fetchall()

        records = con.execute("""
            SELECT c.*, a.name AS faculty_name
            FROM courses c
            JOIN accounts a ON c.faculty_id=a.id
            ORDER BY c.id DESC
        """).fetchall()

    return render_template(
        "dashboard/courses.html",
        faculty=faculty,
        courses=records,
        csrf_token=session["course_token"]
    )
