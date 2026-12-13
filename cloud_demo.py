"""Opt-in synthetic university demonstration data for cloud deployments.

Never copies local SQLite files, biometric profiles, or real attendance.
Set ENABLE_CLOUD_DEMO_DATA=true only for a demonstration environment.
"""
import os
import runpy


def init_cloud_demo():
    if os.getenv("ENABLE_CLOUD_DEMO_DATA", "").strip().lower() != "true":
        return

    import db

    with db.connect() as con:
        existing_demo = con.execute(
            "SELECT 1 FROM accounts WHERE email LIKE '%@demo.invalid' LIMIT 1"
        ).fetchone()
        existing_courses = con.execute(
            "SELECT COUNT(*) FROM courses"
        ).fetchone()[0]

    if existing_demo:
        print("Cloud synthetic demo data already exists; skipping", flush=True)
        return

    # Avoid adding synthetic records to an existing real course dataset.
    if existing_courses:
        print(
            "Cloud demo seeding skipped: existing courses detected",
            flush=True,
        )
        return

    # Reuse the same synthetic dataset as the local demo.
    # seed_demo.py has its own duplicate-account guard.
    runpy.run_module("seed_demo", run_name="__main__")
    print("Cloud synthetic demo data initialized", flush=True)
