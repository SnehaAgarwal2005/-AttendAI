from pathlib import Path

p = Path("app.py")
s = p.read_text(encoding="utf-8-sig")

if "app.register_blueprint(academic)" not in s:

    anchor = "app.register_blueprint(enrollment)"

    if anchor not in s:
        raise SystemExit("Enrollment blueprint missing.")

    s = s.replace(
        anchor,
        anchor + "\nfrom academic import academic, init_academic\ninit_academic()\napp.register_blueprint(academic)",
        1
    )

    p.write_text(s, encoding="utf-8")

links = {
    "student": '<a href="/student/subjects">Subject Attendance</a>',
    "faculty": '<a href="/faculty/sessions">Attendance Sessions</a>'
}

for role, link in links.items():

    p = Path(f"templates/dashboard/{role}.html")
    s = p.read_text(encoding="utf-8-sig")

    if link not in s:

        s = s.replace(
            '<form class="logout"',
            link + '\n<form class="logout"',
            1
        )

        p.write_text(s, encoding="utf-8")

print("Academic attendance module installed!")
