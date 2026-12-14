"""Public read-only portfolio previews, entirely separate from login and SQLite.

This module never authenticates a visitor or queries institution records.
No route accepts POST, and no real account/session or biometric data is exposed.
"""
from flask import Blueprint, render_template, abort

demo = Blueprint("demo", __name__)

COURSES = [
    ("CS301", "Data Structures", "Dr. Ananya Rao", 24, 22),
    ("CS302", "Database Systems", "Dr. Rohan Mehta", 24, 21),
    ("CS303", "Operating Systems", "Dr. Kavya Shah", 24, 18),
    ("CS304", "Computer Networks", "Dr. Priya Nair", 24, 23),
    ("CS305", "Machine Learning", "Dr. Arjun Sen", 24, 20),
    ("CS306", "Software Engineering", "Dr. Neha Kapoor", 24, 24),
]


def student_data():
    subjects = [
        dict(code=code, name=name, faculty=faculty, total=total,
             present=present, absent=total - present,
             percentage=round(present * 100 / total, 1))
        for code, name, faculty, total, present in COURSES
    ]
    total = sum(s["total"] for s in subjects)
    present = sum(s["present"] for s in subjects)
    return dict(
        name="Demo Student", subjects=subjects, total_courses=len(subjects),
        total_classes=total, present=present, absent=total - present,
        percentage=round(100 * present / total, 1),
        shortage=[s for s in subjects if s["percentage"] < 75],
        history=[
            dict(course="Database Systems", when="13 Dec 2026, 09:05", status="Present"),
            dict(course="Data Structures", when="12 Dec 2026, 10:02", status="Present"),
            dict(course="Operating Systems", when="11 Dec 2026, 11:00", status="Absent"),
            dict(course="Machine Learning", when="10 Dec 2026, 09:07", status="Present"),
        ],
    )


def faculty_data():
    courses = [
        dict(code=code, name=name, students=40 + index * 3,
             sessions=20, attendance=round(84 + index * 2.1, 1))
        for index, (code, name, _, _, _) in enumerate(COURSES[:4])
    ]
    return dict(name="Demo Faculty", courses=courses,
                students=sum(c["students"] for c in courses),
                sessions=sum(c["sessions"] for c in courses),
                latest=[
                    dict(course="Data Structures", date="13 Dec 2026", present=37, total=40),
                    dict(course="Database Systems", date="12 Dec 2026", present=39, total=43),
                    dict(course="Operating Systems", date="11 Dec 2026", present=41, total=46),
                ])


def admin_data():
    courses = [
        dict(code=code, name=name, faculty=faculty, students=40 + i * 3,
             attendance=round(80 + i * 2.6, 1))
        for i, (code, name, faculty, _, _) in enumerate(COURSES)
    ]
    return dict(students=201, faculty=21, courses=30, enrollments=1206,
                completed=600, attendance=88.3, sample_courses=courses,
                recent=[
                    dict(name="Demo Student 001", role="Student", status="Enrolled"),
                    dict(name="Demo Faculty 003", role="Faculty", status="Active"),
                    dict(name="Demo Student 002", role="Student", status="Enrolled"),
                ])



class DemoUser:
    def __init__(self, name, role):
        self.name = name
        self.role = role
        self.email = f"demo.{role}@example.invalid"
        self.face_user_id = None


def as_student_stats(data):
    history = [
        dict(name=r["course"], marked_at=r["when"], distance_m=0)
        for r in data["history"] if r["status"] == "Present"
    ]
    return dict(
        subjects=data["subjects"], percentage=data["percentage"],
        total_courses=data["total_courses"],
        total_classes=data["total_classes"], present=data["present"],
        absent=data["absent"], shortage=data["shortage"],
        active=[], history=history,
    )


def as_faculty_stats(data):
    courses = [
        dict(id=i + 1, code=c["code"], name=c["name"],
             semester=5, section="A", students=c["students"],
             sessions=c["sessions"])
        for i, c in enumerate(data["courses"])
    ]
    sessions = [
        dict(name=c["course"], started_at=c["date"], present=c["present"],
             status="closed") for c in data["latest"]
    ]
    return dict(
        total_courses=len(courses), courses=courses,
        students=data["students"], active_sessions=0,
        completed_sessions=data["sessions"],
        attendance_records=sum(s["present"] for s in sessions),
        recent_sessions=sessions,
    )


def as_admin_stats(data):
    course_stats = [
        dict(code=c["code"], name=c["name"], semester=5, section="A",
             faculty=c["faculty"], students=c["students"], sessions=20)
        for c in data["sample_courses"]
    ]
    chart = [
        dict(code=c["code"], name=c["name"], percentage=c["attendance"])
        for c in data["sample_courses"]
    ]
    return dict(
        students=data["students"], faculty=data["faculty"],
        courses=data["courses"], enrollments=data["enrollments"],
        active_sessions=0, completed_sessions=data["completed"],
        subject_records=21200, average_attendance=data["attendance"],
        present=21200, absent=2800, linked_students=0,
        pending_students=data["students"], registered_faces=0,
        course_stats=course_stats, attendance_chart=chart,
        live_sessions=[],
        recent_users=[
            dict(name=r["name"], email="synthetic@example.invalid",
                 role=r["role"].lower(), created_at="2026-12-13")
            for r in data["recent"]
        ],
    )


@demo.get("/demo")
@demo.get("/demo/<role>")
def preview(role="student"):
    if role not in ("student", "faculty", "admin"):
        abort(404)

    example = {
        "student": student_data,
        "faculty": faculty_data,
        "admin": admin_data,
    }[role]()
    stats = {
        "student": as_student_stats,
        "faculty": as_faculty_stats,
        "admin": as_admin_stats,
    }[role](example)

    # Never log in a demo visitor or query real personal records.
    from flask import make_response
    result = make_response(render_template(
        f"demo_{role}.html",
        role=role,
        user=DemoUser(example.get("name", "Demo Administrator"), role),
        stats=stats,
    ))
    result.headers["Cache-Control"] = "no-store"
    result.headers["X-Robots-Tag"] = "noindex"
    return result
