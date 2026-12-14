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


@demo.get("/demo")
@demo.get("/demo/<role>")
def preview(role="student"):
    if role not in ("student", "faculty", "admin"):
        abort(404)
    data = {
        "student": student_data,
        "faculty": faculty_data,
        "admin": admin_data,
    }[role]()
    response = render_template("demo.html", role=role, data=data)
    # Demo is public, but avoid caching a response across app versions.
    from flask import make_response
    result = make_response(response)
    result.headers["Cache-Control"] = "no-store"
    return result
