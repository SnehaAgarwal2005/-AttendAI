from app import app
import db

app.config["TESTING"] = True
app.config["PROPAGATE_EXCEPTIONS"] = True

pages = {
    "admin": [
        "/dashboard/admin",
        "/admin/users",
        "/admin/courses",
        "/admin/enrollments",
        "/directory",
        "/attendance-analysis",
        "/attendance-analysis?mode=defaulters",
        "/attendance-analysis?format=csv",
        "/timetable",
        "/notifications",
        "/reports",
        "/register"
    ],
    "faculty": [
        "/dashboard/faculty",
        "/my-courses",
        "/faculty/sessions",
        "/directory",
        "/attendance-analysis",
        "/timetable",
        "/notifications",
        "/reports"
    ],
    "student": [
        "/dashboard/student",
        "/my-courses",
        "/student/subjects",
        "/timetable",
        "/notifications",
        "/reports"
    ]
}

passed = 0
failed = 0

with db.connect() as con:
    accounts = {
        role: con.execute(
            "SELECT id FROM accounts WHERE role=? ORDER BY id LIMIT 1",
            (role,)
        ).fetchone()
        for role in pages
    }

for role, routes in pages.items():

    print("\n" + "=" * 55)
    print(role.upper() + " DASHBOARD TEST")
    print("=" * 55)

    if accounts[role] is None:
        print("FAIL: Account missing")
        failed += 1
        continue

    with app.test_client() as client:

        with client.session_transaction() as session:
            session["_user_id"] = str(accounts[role]["id"])
            session["_fresh"] = True

        for route in routes:
            try:
                response = client.get(route)

                if response.status_code == 200:
                    print("PASS", route)
                    passed += 1
                else:
                    print("FAIL", route, response.status_code)
                    failed += 1

            except Exception as error:
                print("FAIL", route, str(error))
                failed += 1

        forbidden = {
            "student": [
                "/admin/users",
                "/admin/courses",
                "/directory",
                "/attendance-analysis",
                "/faculty/sessions"
            ],
            "faculty": [
                "/admin/users",
                "/admin/courses",
                "/admin/enrollments",
                "/dashboard/admin"
            ],
            "admin": []
        }

        for route in forbidden[role]:
            try:
                response = client.get(route)

                if response.status_code == 403:
                    print("SECURITY PASS", route)
                    passed += 1
                else:
                    print("SECURITY FAIL", route, response.status_code)
                    failed += 1

            except Exception as error:
                print("SECURITY FAIL", route, str(error))
                failed += 1

print("\n" + "=" * 55)
print("FINAL TEST RESULTS")
print("Passed:", passed)
print("Failed:", failed)
print("=" * 55)

