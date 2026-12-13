"""Opt-in synthetic university data for Render demos only."""
import os
import random
import secrets
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import db

SUBJECTS = [
    "Data Structures", "Database Systems", "Operating Systems",
    "Computer Networks", "Software Engineering", "Algorithms",
    "Machine Learning", "Deep Learning", "Computer Vision",
    "Natural Language Processing", "AI Ethics", "Data Mining",
    "Network Security", "Cryptography", "Digital Forensics",
    "Secure Coding", "Cloud Security", "Web Security",
    "Learning Analytics", "Instructional Design", "AR and VR",
    "Educational Psychology", "Digital Learning",
    "Human Computer Interaction", "Engineering Mathematics",
    "Statistics", "Physics", "Discrete Mathematics",
    "Linear Algebra", "Probability",
]


def init_cloud_demo():
    if os.getenv("ENABLE_CLOUD_DEMO_DATA", "").strip().lower() != "true":
        return

    rng = random.Random(42)
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT 1 FROM courses WHERE code='DEMO001'").fetchone():
            print("Cloud synthetic demo data already exists; skipped", flush=True)
            return
        # Do not insert test records into a university database with real courses.
        if con.execute("SELECT 1 FROM courses LIMIT 1").fetchone():
            print("Cloud synthetic demo skipped: existing courses detected", flush=True)
            return

        student_login = con.execute(
            "SELECT id FROM accounts WHERE email=? AND role='student'",
            ("student@attendai.com",)
        ).fetchone()
        faculty_login = con.execute(
            "SELECT id FROM accounts WHERE email=? AND role='faculty'",
            ("faculty@attendai.com",)
        ).fetchone()
        if student_login is None or faculty_login is None:
            raise RuntimeError("Cloud student/faculty accounts must be initialized first.")

        def fake_account(name, email, role):
            existing = con.execute(
                "SELECT id FROM accounts WHERE email=?", (email,)
            ).fetchone()
            if existing:
                return existing["id"]
            return con.execute(
                "INSERT INTO accounts(name,email,password_hash,role) "
                "VALUES(?,?,?,?)",
                (name, email, generate_password_hash(secrets.token_urlsafe(32)), role)
            ).lastrowid

        faculty = [
            fake_account(f"Demo Faculty {i:02d}", f"faculty{i:02d}@demo.invalid", "faculty")
            for i in range(1, 21)
        ]
        students = [
            fake_account(f"Demo Student {i:03d}", f"student{i:03d}@demo.invalid", "student")
            for i in range(1, 201)
        ]
        course_ids = []
        for i, name in enumerate(SUBJECTS):
            teacher_id = faculty_login["id"] if i < 4 else faculty[(i - 4) % 20]
            course_ids.append(con.execute(
                "INSERT INTO courses(code,name,semester,section,faculty_id) "
                "VALUES(?,?,?,?,?)",
                (f"DEMO{i + 1:03d}", name, 5, "A", teacher_id)
            ).lastrowid)

        now = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        enrolled_at = (now - timedelta(days=45)).isoformat()
        for student_id in students:
            for course_id in rng.sample(course_ids, 6):
                con.execute(
                    "INSERT OR IGNORE INTO enrollments(student_id,course_id,enrolled_at) "
                    "VALUES(?,?,?)", (student_id, course_id, enrolled_at)
                )
        for course_id in course_ids[:6]:
            con.execute(
                "INSERT OR IGNORE INTO enrollments(student_id,course_id,enrolled_at) "
                "VALUES(?,?,?)", (student_login["id"], course_id, enrolled_at)
            )

        for course_id in course_ids:
            roster = [
                r["student_id"] for r in con.execute(
                    "SELECT student_id FROM enrollments WHERE course_id=?",
                    (course_id,)
                )
            ]
            for day in range(20, 0, -1):
                start = now - timedelta(days=day)
                session_id = con.execute(
                    "INSERT INTO class_sessions(course_id,started_at,ended_at,status) "
                    "VALUES(?,?,?,'closed')",
                    (course_id, start.isoformat(),
                     (start + timedelta(hours=1)).isoformat())
                ).lastrowid
                for student_id in roster:
                    if rng.random() < (0.65 if student_id % 7 == 0 else 0.92):
                        con.execute(
                            "INSERT INTO subject_attendance"
                            "(session_id,student_id,marked_at,distance_m) VALUES(?,?,?,?)",
                            (session_id, student_id,
                             (start + timedelta(minutes=5)).isoformat(), 0)
                        )

    print(
        "Cloud synthetic demo initialized: 200 fake students, "
        "20 fake faculty, 30 courses, 600 completed sessions; "
        "sign-in accounts have sample courses and attendance. "
        "No face profiles or real records imported.",
        flush=True
    )
