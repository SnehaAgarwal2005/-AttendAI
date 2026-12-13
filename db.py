import sqlite3, json
from pathlib import Path

import os

DB_PATH = Path(
    os.getenv(
        "DATABASE_PATH",
        str(Path(__file__).with_name("attendance.db"))
    )
)

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    with connect() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            encoding TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            distance_m REAL NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id),
            UNIQUE(user_id, date)
        );
        ''')

def add_user(name, encoding):
    with connect() as con:
        con.execute('INSERT INTO users(name, encoding) VALUES (?, ?)', (name, json.dumps(encoding.tolist())))

def all_users():
    with connect() as con:
        return con.execute('SELECT id, name, encoding FROM users ORDER BY id').fetchall()

def already_marked(user_id, date):
    with connect() as con:
        return con.execute('SELECT 1 FROM attendance WHERE user_id=? AND date=?', (user_id, date)).fetchone() is not None

def mark_attendance(user_id, date, time, lat, lon, distance):
    with connect() as con:
        con.execute('INSERT INTO attendance(user_id,date,time,lat,lon,distance_m) VALUES(?,?,?,?,?,?)',
                    (user_id, date, time, lat, lon, distance))

def attendance_rows():
    with connect() as con:
        rows = con.execute('''SELECT u.name,a.date,a.time,a.lat,a.lon,a.distance_m
                              FROM attendance a JOIN users u ON u.id=a.user_id
                              ORDER BY a.date DESC,a.time DESC''').fetchall()
        return [tuple(row) for row in rows]

from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash


def init_accounts():
    with connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('student', 'faculty', 'admin')),
                face_user_id INTEGER UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(face_user_id) REFERENCES users(id)
            )
        """)


def create_account(name, email, password, role, face_user_id=None):
    if role not in ("student", "faculty", "admin"):
        raise ValueError("Invalid role")

    with connect() as con:
        con.execute("""
            INSERT INTO accounts
            (name, email, password_hash, role, face_user_id)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            email.strip().lower(),
            generate_password_hash(password),
            role,
            face_user_id
        ))


def get_account(account_id):
    with connect() as con:
        return con.execute(
            "SELECT * FROM accounts WHERE id = ?",
            (account_id,)
        ).fetchone()


def authenticate(email, password):
    with connect() as con:
        account = con.execute(
            "SELECT * FROM accounts WHERE email = ?",
            (email.strip().lower(),)
        ).fetchone()

    if account and check_password_hash(
        account["password_hash"], password
    ):
        return account

    return None


def student_attendance(face_user_id):
    with connect() as con:
        return con.execute("""
            SELECT date, time, distance_m
            FROM attendance
            WHERE user_id = ?
            ORDER BY date DESC
        """, (face_user_id,)).fetchall()


def dashboard_stats():
    with connect() as con:
        return {
            "students": con.execute(
                "SELECT COUNT(*) FROM accounts WHERE role='student'"
            ).fetchone()[0],

            "faculty": con.execute(
                "SELECT COUNT(*) FROM accounts WHERE role='faculty'"
            ).fetchone()[0],

            "registered_faces": con.execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0],

            "attendance_records": con.execute(
                "SELECT COUNT(*) FROM attendance"
            ).fetchone()[0]
        }


def admin_analytics():
    with connect() as con:

        def count(sql):
            return con.execute(sql).fetchone()[0]

        stats = dashboard_stats()

        stats["courses"] = count(
            "SELECT COUNT(*) FROM courses"
        )

        stats["enrollments"] = count(
            "SELECT COUNT(*) FROM enrollments"
        )

        stats["active_sessions"] = count(
            "SELECT COUNT(*) FROM class_sessions WHERE status='open'"
        )

        stats["completed_sessions"] = count(
            "SELECT COUNT(*) FROM class_sessions WHERE status='closed'"
        )

        stats["subject_records"] = count(
            "SELECT COUNT(*) FROM subject_attendance"
        )

        stats["linked_students"] = count("""
            SELECT COUNT(*) FROM accounts
            WHERE role='student'
            AND face_user_id IS NOT NULL
        """)

        stats["pending_students"] = (
            stats["students"] - stats["linked_students"]
        )

        course_stats = con.execute("""
            SELECT
                c.id,
                c.code,
                c.name,
                c.semester,
                c.section,
                a.name AS faculty,
                (
                    SELECT COUNT(*)
                    FROM enrollments e
                    WHERE e.course_id=c.id
                ) AS students,
                (
                    SELECT COUNT(*)
                    FROM class_sessions s
                    WHERE s.course_id=c.id
                    AND s.status='closed'
                ) AS sessions
            FROM courses c
            LEFT JOIN accounts a ON a.id=c.faculty_id
            ORDER BY c.code
        """).fetchall()

        attendance = con.execute("""
            SELECT
                c.code,
                c.name,
                COUNT(s.id) AS total,
                COUNT(sa.id) AS present
            FROM courses c
            JOIN class_sessions s
                ON s.course_id=c.id
                AND s.status='closed'
            JOIN enrollments e
                ON e.course_id=c.id
                AND replace(e.enrolled_at,' ','T')
                    <= s.started_at
            LEFT JOIN subject_attendance sa
                ON sa.session_id=s.id
                AND sa.student_id=e.student_id
            GROUP BY c.id
            ORDER BY c.code
        """).fetchall()

        total = sum(r["total"] for r in attendance)
        present = sum(r["present"] for r in attendance)

        stats["average_attendance"] = (
            round(present * 100 / total, 1)
            if total else None
        )

        stats["present"] = present
        stats["absent"] = total - present

        stats["course_stats"] = [
            dict(r) for r in course_stats
        ]

        stats["attendance_chart"] = [
            {
                "code": r["code"],
                "name": r["name"],
                "percentage": round(
                    r["present"] * 100 / r["total"], 1
                ) if r["total"] else None
            }
            for r in attendance
        ]

        stats["recent_users"] = [
            dict(r) for r in con.execute("""
                SELECT id, name, email, role, created_at
                FROM accounts
                ORDER BY id DESC
                LIMIT 8
            """).fetchall()
        ]

        stats["live_sessions"] = [
            dict(r) for r in con.execute("""
                SELECT s.id, c.code, c.name,
                       s.started_at,
                       a.name AS faculty
                FROM class_sessions s
                JOIN courses c ON c.id=s.course_id
                LEFT JOIN accounts a ON a.id=c.faculty_id
                WHERE s.status='open'
                ORDER BY s.started_at DESC
            """).fetchall()
        ]

        return stats


def faculty_analytics(faculty_id):
    with connect() as con:
        courses = con.execute("""
            SELECT c.*,
            (SELECT COUNT(*) FROM enrollments e
             WHERE e.course_id=c.id) AS students,
            (SELECT COUNT(*) FROM class_sessions s
             WHERE s.course_id=c.id
             AND s.status='closed') AS sessions
            FROM courses c
            WHERE c.faculty_id=?
            ORDER BY c.code
        """, (faculty_id,)).fetchall()

        students = con.execute("""
            SELECT COUNT(DISTINCT e.student_id)
            FROM enrollments e
            JOIN courses c ON c.id=e.course_id
            WHERE c.faculty_id=?
        """, (faculty_id,)).fetchone()[0]

        sessions = con.execute("""
            SELECT s.*, c.name, c.code,
            (SELECT COUNT(*) FROM subject_attendance a
             WHERE a.session_id=s.id) AS present
            FROM class_sessions s
            JOIN courses c ON c.id=s.course_id
            WHERE c.faculty_id=?
            ORDER BY s.started_at DESC
        """, (faculty_id,)).fetchall()

        return {
            "courses": [dict(r) for r in courses],
            "total_courses": len(courses),
            "students": students,
            "active_sessions": sum(
                r["status"] == "open" for r in sessions
            ),
            "completed_sessions": sum(
                r["status"] == "closed" for r in sessions
            ),
            "attendance_records": sum(
                r["present"] for r in sessions
            ),
            "recent_sessions": [
                dict(r) for r in sessions[:10]
            ]
        }


def student_analytics(student_id):
    with connect() as con:
        courses = con.execute("""
            SELECT c.id, c.code, c.name,
                   c.semester, c.section,
                   a.name AS faculty,

            (SELECT COUNT(*)
             FROM class_sessions s
             WHERE s.course_id=c.id
             AND s.status='closed'
             AND s.started_at >=
                 replace(e.enrolled_at,' ','T')
            ) AS total,

            (SELECT COUNT(*)
             FROM subject_attendance sa
             JOIN class_sessions s ON s.id=sa.session_id
             WHERE s.course_id=c.id
             AND s.status='closed'
             AND sa.student_id=e.student_id
             AND s.started_at >=
                 replace(e.enrolled_at,' ','T')
            ) AS present

            FROM enrollments e
            JOIN courses c ON c.id=e.course_id
            LEFT JOIN accounts a ON a.id=c.faculty_id
            WHERE e.student_id=?
            ORDER BY c.code
        """, (student_id,)).fetchall()

        subjects = []

        for row in courses:
            item = dict(row)

            item["absent"] = item["total"] - item["present"]

            item["percentage"] = (
                round(item["present"] * 100 / item["total"], 1)
                if item["total"] else None
            )

            subjects.append(item)

        total = sum(s["total"] for s in subjects)
        present = sum(s["present"] for s in subjects)

        active = con.execute("""
            SELECT s.id, c.code, c.name
            FROM class_sessions s
            JOIN courses c ON c.id=s.course_id
            JOIN enrollments e ON e.course_id=c.id
            WHERE e.student_id=?
            AND s.status='open'
        """, (student_id,)).fetchall()

        history = con.execute("""
            SELECT c.code, c.name,
                   sa.marked_at, sa.distance_m
            FROM subject_attendance sa
            JOIN class_sessions s ON s.id=sa.session_id
            JOIN courses c ON c.id=s.course_id
            WHERE sa.student_id=?
            ORDER BY sa.marked_at DESC
            LIMIT 15
        """, (student_id,)).fetchall()

        return {
            "subjects": subjects,
            "total_courses": len(subjects),
            "total_classes": total,
            "present": present,
            "absent": total - present,
            "percentage": round(present * 100 / total, 1)
                          if total else None,
            "shortage": [
                s for s in subjects
                if s["percentage"] is not None
                and s["percentage"] < 75
            ],
            "active": [dict(r) for r in active],
            "history": [dict(r) for r in history]
        }

