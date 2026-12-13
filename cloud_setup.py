import os
import sqlite3

from werkzeug.security import generate_password_hash

import db


ACCOUNTS = (
    ("Demo Student", "student@attendai.com", "STUDENT_PASSWORD", "student"),
    ("Demo Faculty", "faculty@attendai.com", "FACULTY_PASSWORD", "faculty"),
    ("Administrator", "admin@attendai.com", "ADMIN_PASSWORD", "admin"),
)


def init_cloud_accounts():
    if os.getenv("ENABLE_CLOUD_SETUP", "").strip().lower() != "true":
        return

    db.init_db()
    db.init_accounts()

    # Validate the full configuration before changing any accounts.
    credentials = []
    for name, email, env_key, role in ACCOUNTS:
        password = os.getenv(env_key, "")
        if len(password) < 12:
            raise RuntimeError(
                f"Cloud account setup requires {env_key} (at least 12 characters)."
            )
        credentials.append((name, email, password, role))

    # Password updates are opt-in. This repairs accounts left from an older
    # deployment without silently resetting credentials on every restart.
    reset_existing = (
        os.getenv("RESET_CLOUD_DEMO_PASSWORDS", "").strip().lower() == "true"
    )

    for name, email, password, role in credentials:
        with db.connect() as con:
            existing = con.execute(
                "SELECT id, role FROM accounts WHERE email = ?", (email,)
            ).fetchone()

            if existing:
                if existing["role"] != role:
                    raise RuntimeError(
                        f"Account {email} has unexpected role; refusing to change it."
                    )
                if reset_existing:
                    con.execute(
                        "UPDATE accounts SET password_hash=? WHERE id=?",
                        (generate_password_hash(password), existing["id"]),
                    )
                    print(f"Cloud {role} password refreshed", flush=True)
                else:
                    print(
                        f"Cloud {role} already exists (password unchanged)",
                        flush=True,
                    )
                continue

            try:
                con.execute(
                    "INSERT INTO accounts(name,email,password_hash,role)"
                    " VALUES(?,?,?,?)",
                    (name, email, generate_password_hash(password), role),
                )
            except sqlite3.IntegrityError as exc:
                raise RuntimeError(
                    f"Could not create cloud {role}; inspect existing accounts."
                ) from exc
            print(f"Cloud {role} account created", flush=True)

    print("Cloud account initialization completed", flush=True)
