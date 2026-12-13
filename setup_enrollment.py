from pathlib import Path

p = Path("app.py")
s = p.read_text(encoding="utf-8-sig")

if "app.register_blueprint(enrollment)" not in s:
    anchor = "app.register_blueprint(courses)"
    if anchor not in s:
        raise SystemExit("Course blueprint not found in app.py")

    Path("app_before_enrollment.py.bak").write_text(s, encoding="utf-8")

    s = s.replace(
        anchor,
        anchor + "\nfrom enrollment import enrollment, init_enrollment\ninit_enrollment()\napp.register_blueprint(enrollment)",
        1
    )

    p.write_text(s, encoding="utf-8")

for role in ("admin", "student", "faculty"):
    p = Path(f"templates/dashboard/{role}.html")
    s = p.read_text(encoding="utf-8-sig")

    link = (
        '<a href="/admin/enrollments">Student Enrollment</a>'
        if role == "admin"
        else '<a href="/my-courses">My Courses</a>'
    )

    if link not in s:
        s = s.replace(
            '<form class="logout"',
            link + '\n<form class="logout"',
            1
        )
        p.write_text(s, encoding="utf-8")

print("Enrollment module installed successfully!")
