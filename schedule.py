from flask import (
    Blueprint, render_template, request,
    redirect, abort, session, flash
)
from flask_login import login_required, current_user
from datetime import date, time
import secrets
import db

schedule = Blueprint("schedule", __name__)


def init_schedule():
    with db.connect() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS timetable (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                class_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                room TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                FOREIGN KEY(course_id) REFERENCES courses(id)
            );

            CREATE TABLE IF NOT EXISTS announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                course_id INTEGER,
                created_by INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)


def csrf_token():
    if "schedule_csrf" not in session:
        session["schedule_csrf"] = secrets.token_hex(32)
    return session["schedule_csrf"]


def verify_csrf():
    if not secrets.compare_digest(
        request.form.get("csrf_token", ""),
        session.get("schedule_csrf", "missing")
    ):
        abort(403)


def allowed_courses(con):
    if current_user.role == "admin":
        return con.execute(
            "SELECT * FROM courses ORDER BY code"
        ).fetchall()

    if current_user.role == "faculty":
        return con.execute("""
            SELECT * FROM courses
            WHERE faculty_id=?
            ORDER BY code
        """, (current_user.id,)).fetchall()

    return con.execute("""
        SELECT c.* FROM courses c
        JOIN enrollments e ON e.course_id=c.id
        WHERE e.student_id=?
        ORDER BY c.code
    """, (current_user.id,)).fetchall()


@schedule.route("/timetable", methods=["GET", "POST"])
@login_required
def timetable():
    with db.connect() as con:
        courses = allowed_courses(con)
        ids = [c["id"] for c in courses]

        if request.method == "POST":
            if current_user.role not in ("admin", "faculty"):
                abort(403)

            verify_csrf()

            try:
                course_id = int(request.form["course_id"])
                day = date.fromisoformat(
                    request.form["class_date"]
                ).isoformat()
                start = time.fromisoformat(
                    request.form["start_time"]
                ).strftime("%H:%M")
                end = time.fromisoformat(
                    request.form["end_time"]
                ).strftime("%H:%M")
                room = request.form["room"].strip()
            except (ValueError, KeyError):
                abort(400)

            if course_id not in ids:
                abort(403)

            if end <= start or not room or len(room) > 100:
                flash("Invalid class timing or room.")
                return redirect("/timetable")

            con.execute("BEGIN IMMEDIATE")

            conflict = con.execute("""
                SELECT t.id
                FROM timetable t
                JOIN courses c ON c.id=t.course_id
                WHERE t.class_date=?
                AND t.start_time < ?
                AND t.end_time > ?
                AND (
                    lower(t.room)=lower(?)
                    OR t.course_id=?
                    OR c.faculty_id=(
                        SELECT faculty_id FROM courses
                        WHERE id=?
                    )
                )
            """, (day, end, start, room,
                  course_id, course_id)).fetchone()

            if conflict:
                flash("Scheduling conflict detected.")
                return redirect("/timetable")

            con.execute("""
                INSERT INTO timetable
                (course_id, class_date, start_time,
                 end_time, room, created_by)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                course_id, day, start, end,
                room, current_user.id
            ))

            flash("Class scheduled successfully.")
            return redirect("/timetable")

        rows = con.execute("""
            SELECT t.*, c.code, c.name,
                   a.name AS faculty
            FROM timetable t
            JOIN courses c ON c.id=t.course_id
            LEFT JOIN accounts a ON a.id=c.faculty_id
            ORDER BY t.class_date, t.start_time
        """).fetchall()

        records = [
            dict(r) for r in rows
            if r["course_id"] in ids
        ]

    return render_template(
        "dashboard/timetable.html",
        courses=courses,
        records=records,
        csrf_token=csrf_token(),
        today=date.today().isoformat()
    )


@schedule.post("/timetable/delete/<int:item_id>")
@login_required
def delete_class(item_id):
    if current_user.role not in ("admin", "faculty"):
        abort(403)

    verify_csrf()

    with db.connect() as con:
        ids = [c["id"] for c in allowed_courses(con)]

        row = con.execute(
            "SELECT course_id FROM timetable WHERE id=?",
            (item_id,)
        ).fetchone()

        if not row:
            abort(404)

        if row["course_id"] not in ids:
            abort(403)

        con.execute(
            "DELETE FROM timetable WHERE id=?",
            (item_id,)
        )

    flash("Scheduled class removed.")
    return redirect("/timetable")


@schedule.route("/notifications", methods=["GET", "POST"])
@login_required
def notifications():
    with db.connect() as con:
        courses = allowed_courses(con)
        ids = [c["id"] for c in courses]

        if request.method == "POST":
            if current_user.role not in ("admin", "faculty"):
                abort(403)

            verify_csrf()

            title = request.form.get("title", "").strip()
            message = request.form.get("message", "").strip()
            raw_course = request.form.get("course_id", "")

            try:
                course_id = int(raw_course) if raw_course else None
            except ValueError:
                abort(400)

            if course_id is None:
                if current_user.role != "admin":
                    abort(403)
            elif course_id not in ids:
                abort(403)

            if not title or not message:
                abort(400)

            if len(title) > 150 or len(message) > 3000:
                abort(400)

            con.execute("""
                INSERT INTO announcements
                (title, message, course_id, created_by)
                VALUES (?, ?, ?, ?)
            """, (
                title, message, course_id,
                current_user.id
            ))

            flash("Announcement published.")
            return redirect("/notifications")

        rows = con.execute("""
            SELECT n.*, c.name AS course,
                   a.name AS author
            FROM announcements n
            LEFT JOIN courses c ON c.id=n.course_id
            LEFT JOIN accounts a ON a.id=n.created_by
            ORDER BY n.id DESC
        """).fetchall()

        records = [
            dict(r) for r in rows
            if current_user.role == "admin"
            or r["course_id"] is None
            or r["course_id"] in ids
        ]

    return render_template(
        "dashboard/notifications.html",
        courses=courses,
        records=records,
        csrf_token=csrf_token()
    )
