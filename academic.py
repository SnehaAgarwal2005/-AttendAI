import secrets
import math
from datetime import datetime
from flask import (
    Blueprint, render_template, request,
    jsonify, redirect, session, abort, flash
)
from flask_login import current_user
from security import roles_required
import db
import geo
import face_utils
import challenge

academic = Blueprint("academic", __name__)


def init_academic():

    with db.connect() as con:

        con.executescript("""
            CREATE TABLE IF NOT EXISTS class_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                status TEXT DEFAULT 'open',
                FOREIGN KEY(course_id) REFERENCES courses(id)
            );

            CREATE UNIQUE INDEX IF NOT EXISTS one_open_session
            ON class_sessions(course_id)
            WHERE status='open';

            CREATE TABLE IF NOT EXISTS subject_attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                marked_at TEXT NOT NULL,
                distance_m REAL NOT NULL,
                UNIQUE(session_id, student_id),
                FOREIGN KEY(session_id) REFERENCES class_sessions(id),
                FOREIGN KEY(student_id) REFERENCES accounts(id)
            );
        """)


def token():

    if "academic_token" not in session:
        session["academic_token"] = secrets.token_hex(32)

    return session["academic_token"]


@academic.route("/faculty/sessions", methods=["GET", "POST"])
@roles_required("faculty")
def faculty_sessions():

    csrf = token()

    with db.connect() as con:

        if request.method == "POST":

            if not secrets.compare_digest(
                request.form.get("csrf_token", ""), csrf
            ):
                abort(403)

            action = request.form.get("action")

            if action == "start":

                course_id = request.form.get("course_id", type=int)

                course = con.execute("""
                    SELECT id FROM courses
                    WHERE id=? AND faculty_id=?
                """, (course_id, current_user.id)).fetchone()

                if not course:
                    abort(403)

                result = con.execute("""
                    INSERT OR IGNORE INTO class_sessions
                    (course_id, started_at)
                    VALUES (?, ?)
                """, (
                    course_id,
                    datetime.now().isoformat(timespec="seconds")
                ))

                flash(
                    "Attendance session opened."
                    if result.rowcount
                    else "A session is already open."
                )

            elif action == "close":

                session_id = request.form.get("session_id", type=int)

                result = con.execute("""
                    UPDATE class_sessions
                    SET status='closed', ended_at=?
                    WHERE id=? AND status='open'
                    AND course_id IN (
                        SELECT id FROM courses WHERE faculty_id=?
                    )
                """, (
                    datetime.now().isoformat(timespec="seconds"),
                    session_id,
                    current_user.id
                ))

                flash(
                    "Session closed."
                    if result.rowcount
                    else "No authorized open session found."
                )

            return redirect("/faculty/sessions")

        courses = con.execute("""
            SELECT * FROM courses WHERE faculty_id=?
        """, (current_user.id,)).fetchall()

        records = con.execute("""
            SELECT s.*, c.name, c.code,
            (SELECT COUNT(*) FROM subject_attendance a
             WHERE a.session_id=s.id) AS present
            FROM class_sessions s
            JOIN courses c ON s.course_id=c.id
            WHERE c.faculty_id=?
            ORDER BY s.id DESC
        """, (current_user.id,)).fetchall()

    return render_template(
        "dashboard/sessions.html",
        courses=courses,
        records=records,
        csrf_token=csrf
    )


@academic.get("/student/subjects")
@roles_required("student")
def student_subjects():

    with db.connect() as con:

        records = con.execute("""
            SELECT c.id, c.code, c.name,

            (SELECT COUNT(*) FROM class_sessions s
             WHERE s.course_id=c.id
             AND s.status='closed'
             AND s.started_at >=
                 replace(e.enrolled_at, ' ', 'T')
            ) AS total,

            (SELECT COUNT(*) FROM subject_attendance a
             JOIN class_sessions s ON a.session_id=s.id
             WHERE s.course_id=c.id
             AND s.status='closed'
             AND a.student_id=e.student_id
             AND s.started_at >=
                 replace(e.enrolled_at, ' ', 'T')
            ) AS present

            FROM enrollments e
            JOIN courses c ON e.course_id=c.id
            WHERE e.student_id=?
        """, (current_user.id,)).fetchall()

        active = con.execute("""
            SELECT s.id, c.name, c.code
            FROM class_sessions s
            JOIN courses c ON s.course_id=c.id
            JOIN enrollments e ON e.course_id=c.id
            WHERE e.student_id=? AND s.status='open'
        """, (current_user.id,)).fetchall()

    return render_template(
        "dashboard/subjects.html",
        records=records,
        active=active,
        csrf_token=token()
    )




def valid_csrf():
    expected = session.get("academic_token")
    received = request.headers.get("X-CSRF-Token", "")

    return bool(expected) and secrets.compare_digest(
        received, expected
    )


def session_allowed(session_id):
    with db.connect() as con:
        return con.execute("""
            SELECT s.id FROM class_sessions s
            JOIN enrollments e ON e.course_id=s.course_id
            WHERE s.id=? AND s.status='open'
            AND e.student_id=?
        """, (session_id, current_user.id)).fetchone()


@academic.post("/api/liveness/start")
@roles_required("student")
def start_liveness():

    if not valid_csrf():
        abort(403)

    if current_user.face_user_id is None:
        return jsonify(
            ok=False,
            message="Face enrollment pending."
        ), 403

    data = request.get_json(silent=True) or {}

    try:
        session_id = int(data.get("session_id"))
    except (TypeError, ValueError, AttributeError):
        return jsonify(
            ok=False,
            message="Invalid session."
        ), 400

    if not session_allowed(session_id):
        return jsonify(
            ok=False,
            message="Session unavailable."
        ), 403

    challenge_id = challenge.create_challenge(
        current_user.id,
        session_id
    )

    return jsonify(
        ok=True,
        challenge_id=challenge_id,
        message="Close your mouth."
    )


@academic.post("/api/liveness/frame")
@roles_required("student")
def liveness_frame():

    if not valid_csrf():
        abort(403)

    if current_user.face_user_id is None:
        return jsonify(
            ok=False,
            message="Face enrollment pending."
        ), 403

    data = request.get_json(silent=True) or {}

    try:
        session_id = int(data.get("session_id"))
        challenge_id = data.get("challenge_id")
        image = data.get("image")

        if not isinstance(challenge_id, str):
            raise ValueError()

        if not isinstance(image, str) or not image:
            raise ValueError()

    except (TypeError, ValueError, AttributeError):
        return jsonify(
            ok=False,
            message="Invalid request."
        ), 400

    if not session_allowed(session_id):
        return jsonify(
            ok=False,
            message="Session unavailable."
        ), 403

    verified, message = challenge.verify_frame(
        challenge_id,
        current_user.id,
        session_id,
        current_user.face_user_id,
        image
    )

    return jsonify(
        ok=True,
        verified=verified,
        message=message
    )


@academic.post("/api/subject-attendance")
@roles_required("student")
def mark_subject():

    if not valid_csrf():
        abort(403)

    if current_user.face_user_id is None:
        return jsonify(ok=False, message="Face enrollment pending."), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(ok=False, message="Invalid request."), 400

    try:

        session_id = int(data.get("session_id"))
        lat = float(data.get("lat"))
        lon = float(data.get("lon"))
        image = data.get("image")

        if (
            not math.isfinite(lat)
            or not math.isfinite(lon)
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
            or not isinstance(image, str)
            or not image
        ):
            return jsonify(ok=False, message="Invalid input."), 400

        with db.connect() as con:

            allowed = con.execute("""
                SELECT s.id FROM class_sessions s
                JOIN enrollments e ON e.course_id=s.course_id
                WHERE s.id=? AND s.status='open'
                AND e.student_id=?
            """, (session_id, current_user.id)).fetchone()

        if not allowed:
            return jsonify(
                ok=False,
                message="Session closed or access denied."
            ), 403

        inside, distance = geo.check_location(lat, lon)

        if not inside:
            return jsonify(ok=False, message="Outside allowed area."), 403

        encoding, error = face_utils.encoding_from_data_url(image)

        if error:
            return jsonify(ok=False, message=error), 400

        user, error = face_utils.identify(encoding)

        if error or user is None:
            return jsonify(ok=False, message="Face not recognized."), 401

        if int(user["id"]) != int(current_user.face_user_id):
            return jsonify(ok=False, message="Face mismatch."), 403

        challenge_id = data.get("challenge_id")

        if (
            not isinstance(challenge_id, str)
            or not challenge.consume_challenge(
                challenge_id,
                current_user.id,
                session_id
            )
        ):
            return jsonify(
                ok=False,
                message="Complete liveness verification first."
            ), 403

        with db.connect() as con:

            con.execute("BEGIN IMMEDIATE")

            allowed = con.execute("""
                SELECT s.id FROM class_sessions s
                JOIN enrollments e ON e.course_id=s.course_id
                WHERE s.id=? AND s.status='open'
                AND e.student_id=?
            """, (session_id, current_user.id)).fetchone()

            if not allowed:
                return jsonify(ok=False, message="Session unavailable."), 403

            result = con.execute("""
                INSERT OR IGNORE INTO subject_attendance
                (session_id, student_id, marked_at, distance_m)
                VALUES (?, ?, ?, ?)
            """, (
                session_id,
                current_user.id,
                datetime.now().isoformat(timespec="seconds"),
                distance
            ))

            if not result.rowcount:
                return jsonify(
                    ok=False,
                    message="Attendance already marked."
                ), 409

        return jsonify(
            ok=True,
            message="Subject attendance marked successfully!"
        )

    except (ValueError, TypeError):

        return jsonify(ok=False, message="Invalid input."), 400
