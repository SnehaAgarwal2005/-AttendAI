import os
import db

def init_cloud_accounts():
    if os.getenv("ENABLE_CLOUD_SETUP") != "true":
        return

    db.init_db()
    db.init_accounts()

    accounts = [
        ("Demo Student", "student@attendai.com", "STUDENT_PASSWORD", "student"),
        ("Demo Faculty", "faculty@attendai.com", "FACULTY_PASSWORD", "faculty"),
        ("Administrator", "admin@attendai.com", "ADMIN_PASSWORD", "admin")
    ]

    for name, email, password_key, role in accounts:
        password = os.getenv(password_key)

        if not password or len(password) < 12:
            print(f"Skipping {role}: missing or weak password")
            continue

        with db.connect() as con:
            existing = con.execute(
                "SELECT id FROM accounts WHERE email = ?",
                (email,)
            ).fetchone()

        if existing:
            print(f"{role} account already exists")
            continue

        db.create_account(name, email, password, role)
        print(f"SUCCESS: {role} account created")

    print("Cloud account initialization completed.")
