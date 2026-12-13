from app import app
import db
from flask_login import login_user
from auth import Account

with app.test_request_context("/dashboard/student"):

    with db.connect() as con:
        student = con.execute("""
            SELECT * FROM accounts
            WHERE role='student'
            ORDER BY id LIMIT 1
        """).fetchone()

    assert student is not None, "No student account found"

    login_user(Account(student))

    response = app.view_functions[
        "auth.student_dashboard"
    ]()

    print("SUCCESS: Student dashboard rendered.")
    print("HTML length:", len(response))

