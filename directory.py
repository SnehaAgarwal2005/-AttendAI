from flask import (
    Blueprint, render_template, request,
    abort, Response
)
from flask_login import login_required, current_user
import csv
import io
import db

directory = Blueprint("directory", __name__)


@directory.get("/directory")
@login_required
def people():

    if current_user.role not in ("admin", "faculty"):
        abort(403)

    with db.connect() as con:

        if current_user.role == "admin":

            rows = con.execute("""
                SELECT id, name, email, role, face_user_id
                FROM accounts
                WHERE role IN ('student', 'faculty')
                ORDER BY role, name
            """).fetchall()

        else:

            rows = con.execute("""
                SELECT DISTINCT a.id, a.name, a.email,
                       a.role, a.face_user_id
                FROM accounts a
                JOIN enrollments e ON e.student_id=a.id
                JOIN courses c ON c.id=e.course_id
                WHERE c.faculty_id=?
                AND a.role='student'
                ORDER BY a.name
            """, (current_user.id,)).fetchall()

    return render_template(
        "dashboard/directory.html",
        records=[dict(r) for r in rows]
    )


@directory.get("/attendance-analysis")
@login_required
def attendance_analysis():

    if current_user.role not in ("admin", "faculty"):
        abort(403)

    sql = """
        SELECT
            a.id AS student_id,
            a.name AS student,
            c.code,
            c.name AS course,
            COUNT(s.id) AS total,
            COUNT(sa.id) AS present

        FROM enrollments e

        JOIN accounts a ON a.id=e.student_id
        JOIN courses c ON c.id=e.course_id

        LEFT JOIN class_sessions s
            ON s.course_id=c.id
            AND s.status='closed'
            AND s.started_at >=
                replace(e.enrolled_at,' ','T')

        LEFT JOIN subject_attendance sa
            ON sa.session_id=s.id
            AND sa.student_id=e.student_id

        WHERE a.role='student'
    """

    params = []

    if current_user.role == "faculty":
        sql += " AND c.faculty_id=?"
        params.append(current_user.id)

    sql += " GROUP BY a.id, c.id ORDER BY c.code, a.name"

    with db.connect() as con:
        rows = con.execute(sql, params).fetchall()

    records = []

    for row in rows:

        r = dict(row)

        r["absent"] = r["total"] - r["present"]

        r["percentage"] = (
            round(r["present"] * 100 / r["total"], 1)
            if r["total"] else None
        )

        r["status"] = (
            "No Classes"
            if r["percentage"] is None
            else "Shortage"
            if r["present"] * 100 < 75 * r["total"]
            else "Good"
        )

        records.append(r)

    shortage = [
        r for r in records
        if r["status"] == "Shortage"
    ]

    mode = request.args.get("mode", "all")

    if mode == "defaulters":
        records = shortage

    if request.args.get("format") == "csv":

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Student", "Course Code", "Course",
            "Total Classes", "Present", "Absent",
            "Attendance Percentage", "Status"
        ])

        def safe(value):
            value = str(value)
            if value.lstrip().startswith(
                ("=", "+", "-", "@")
            ):
                return "'" + value
            return value

        for r in records:

            writer.writerow([
                safe(r["student"]),
                safe(r["code"]),
                safe(r["course"]),
                r["total"],
                r["present"],
                r["absent"],
                r["percentage"]
                if r["percentage"] is not None else "",
                r["status"]
            ])

        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                    "attachment; filename=attendance_report.csv"
            }
        )

    return render_template(
        "dashboard/attendance_analysis.html",
        records=records,
        shortage_count=len(shortage),
        mode=mode
    )
