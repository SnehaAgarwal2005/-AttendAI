import secrets
from flask import Blueprint, render_template, request, redirect, flash, session, abort
from flask_login import current_user
from security import roles_required
import db

enrollment = Blueprint("enrollment", __name__)

def init_enrollment():
    with db.connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS enrollments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(student_id) REFERENCES accounts(id),
                FOREIGN KEY(course_id) REFERENCES courses(id),
                UNIQUE(student_id, course_id)
            )
        """)

@enrollment.route("/admin/enrollments", methods=["GET", "POST"])
@roles_required("admin")
def manage_enrollments():

    if "enrollment_token" not in session:
        session["enrollment_token"] = secrets.token_hex(32)

    with db.connect() as con:

        if request.method == "POST":

            if not secrets.compare_digest(
                request.form.get("csrf_token", ""),
                session["enrollment_token"]
            ):
                abort(403)

            student_id = request.form.get("student_id", type=int)
            course_id = request.form.get("course_id", type=int)

            student = con.execute(
                "SELECT id FROM accounts WHERE id=? AND role='student'",
                (student_id,)
            ).fetchone()

            course = con.execute(
                "SELECT id FROM courses WHERE id=?",
                (course_id,)
            ).fetchone()

            if not student or not course:
                flash("Invalid student or course.", "error")
            else:
                result = con.execute("""
                    INSERT OR IGNORE INTO enrollments
                    (student_id, course_id) VALUES (?, ?)
                """, (student_id, course_id))

                flash(
                    "Student enrolled successfully."
                    if result.rowcount else "Already enrolled."
                )

            return redirect("/admin/enrollments")

        students = con.execute("""
            SELECT id,name,email FROM accounts
            WHERE role='student'
        """).fetchall()

        courses = con.execute(
            "SELECT * FROM courses ORDER BY name"
        ).fetchall()

        records = con.execute("""
            SELECT a.name AS student_name,
                   c.code, c.name AS course_name, c.section
            FROM enrollments e
            JOIN accounts a ON e.student_id=a.id
            JOIN courses c ON e.course_id=c.id
        """).fetchall()

    return render_template(
        "dashboard/enrollments.html",
        students=students,
        courses=courses,
        records=records,
        csrf_token=session["enrollment_token"]
    )

@enrollment.get("/my-courses")
@roles_required("student", "faculty")
def my_courses():

    with db.connect() as con:

        if current_user.role == "student":
            records = con.execute("""
                SELECT c.*, a.name AS faculty_name
                FROM enrollments e
                JOIN courses c ON e.course_id=c.id
                JOIN accounts a ON c.faculty_id=a.id
                WHERE e.student_id=?
            """, (current_user.id,)).fetchall()

        else:
            records = con.execute("""
                SELECT c.*, a.name AS faculty_name,
                (SELECT COUNT(*) FROM enrollments e
                 WHERE e.course_id=c.id) AS student_count
                FROM courses c
                JOIN accounts a ON c.faculty_id=a.id
                WHERE c.faculty_id=?
            """, (current_user.id,)).fetchall()

    return render_template(
        "dashboard/my_courses.html",
        courses=records,
        user=current_user
    )

@enrollment.get("/faculty/courses/<int:course_id>/students")
@roles_required("faculty")
def course_students(course_id):

    with db.connect() as con:

        course = con.execute("""
            SELECT * FROM courses
            WHERE id=? AND faculty_id=?
        """, (course_id,current_user.id)).fetchone()

        if not course:
            abort(403)

        students = con.execute("""
            SELECT a.name,a.email,a.face_user_id
            FROM enrollments e
            JOIN accounts a ON e.student_id=a.id
            WHERE e.course_id=?
        """, (course_id,)).fetchall()

    return render_template(
        "dashboard/course_students.html",
        course=course,
        students=students
    )
