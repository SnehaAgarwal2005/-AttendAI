from app import app
import db
from flask import render_template
from flask_login import login_user
from auth import Account

with app.test_request_context("/dashboard/admin"):
    with db.connect() as con:
        admin = con.execute(
            "SELECT * FROM accounts WHERE role='admin' LIMIT 1"
        ).fetchone()

    login_user(Account(admin))

    html = render_template(
        "dashboard/admin.html",
        user=Account(admin),
        stats=db.admin_analytics()
    )

    print("SUCCESS: Admin dashboard rendered.")
    print("HTML length:", len(html))
