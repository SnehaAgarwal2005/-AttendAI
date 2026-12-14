
import os
import csv
import io
import math
import sqlite3

from datetime import datetime
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    send_file,
    redirect,
    url_for
)

from flask_login import current_user
from dotenv import load_dotenv
from auth import auth, login_manager
from security import roles_required

import db
import face_utils
import geo


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

db.init_db()
db.init_accounts()

from cloud_setup import init_cloud_accounts
init_cloud_accounts()



# ==========================================
# AUTHENTICATION CONFIGURATION
# ==========================================

login_manager.init_app(app)
app.register_blueprint(auth)
from recruiter_demo import demo
app.register_blueprint(demo)
from courses import courses, init_courses
init_courses()
app.register_blueprint(courses)
from enrollment import enrollment, init_enrollment
init_enrollment()
app.register_blueprint(enrollment)
from academic import academic, init_academic
init_academic()

from cloud_demo import init_cloud_demo
init_cloud_demo()

app.register_blueprint(academic)
from management import management
app.register_blueprint(management)
from portal import portal
app.register_blueprint(portal)


# ==========================================
# HOME PAGE
# ==========================================

@app.get("/")
def index():

    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    return redirect(url_for("auth.login"))


# ==========================================
# ATTENDANCE PAGE - STUDENT ONLY
# ==========================================

@app.get("/attendance")
@roles_required("student")
def attendance_page():

    return redirect(url_for("academic.student_subjects"))


# ==========================================
# FACE REGISTRATION PAGE
# FACULTY AND ADMIN ONLY
# ==========================================

@app.get("/register")
@roles_required("faculty", "admin")
def register_page():

    return render_template("register.html")


# ==========================================
# FACE REGISTRATION API
# ==========================================

@app.post("/api/register")
@roles_required("faculty", "admin")
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            ok=False,
            message="Invalid request data."
        ), 400

    name = data.get("name")
    image = data.get("image")

    if not isinstance(name, str):
        return jsonify(
            ok=False,
            message="Invalid student name."
        ), 400

    name = name.strip()

    if not name or not isinstance(image, str) or not image:
        return jsonify(
            ok=False,
            message="Enter a name and capture a face."
        ), 400

    try:

        encoding, error = face_utils.encoding_from_data_url(
            image
        )

        if error:
            return jsonify(
                ok=False,
                message=error
            ), 400

        db.add_user(name, encoding)

        return jsonify(
            ok=True,
            message=f"{name} registered successfully."
        )

    except Exception:

        app.logger.exception("Registration failed")

        return jsonify(
            ok=False,
            message="Could not register face. Check server terminal."
        ), 500


# ==========================================
# AI ATTENDANCE API - STUDENT ONLY
# ==========================================

@app.post("/api/mark")
@roles_required("student")
def mark_attendance():

    # Check student face enrollment

    if current_user.face_user_id is None:

        return jsonify(
            ok=False,
            message="Your account is not linked to a registered face. Contact your faculty."
        ), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            ok=False,
            message="Invalid request data."
        ), 400

    image = data.get("image")
    lat = data.get("lat")
    lon = data.get("lon")

    if (
        not isinstance(image, str)
        or not image
        or lat is None
        or lon is None
    ):

        return jsonify(
            ok=False,
            message="Camera image or location is missing."
        ), 400

    try:

        # ==================================
        # VALIDATE GPS COORDINATES
        # ==================================

        lat = float(lat)
        lon = float(lon)

        if (
            not math.isfinite(lat)
            or not math.isfinite(lon)
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
        ):

            return jsonify(
                ok=False,
                message="Invalid GPS coordinates."
            ), 400

        # ==================================
        # VERIFY LOCATION
        # ==================================

        inside, distance = geo.check_location(
            lat,
            lon
        )

        if not inside:

            return jsonify(
                ok=False,
                message=f"Outside allowed area ({distance:.0f} m away)."
            ), 403

        # ==================================
        # GENERATE FACIAL EMBEDDING
        # ==================================

        encoding, error = face_utils.encoding_from_data_url(
            image
        )

        if error:

            return jsonify(
                ok=False,
                message=error
            ), 400

        # ==================================
        # RECOGNIZE REGISTERED FACE
        # ==================================

        user, error = face_utils.identify(
            encoding
        )

        if error or user is None:

            return jsonify(
                ok=False,
                message=error or "Face not recognized."
            ), 401

        # ==================================
        # VERIFY FACE MATCHES LOGIN ACCOUNT
        # ==================================

        if int(user["id"]) != int(current_user.face_user_id):

            app.logger.warning(
                "Face-account mismatch for account ID %s",
                current_user.id
            )

            return jsonify(
                ok=False,
                message="Face does not match the logged-in student."
            ), 403

        # ==================================
        # GENERATE DATE AND TIME
        # ==================================

        now = datetime.now()

        date = now.strftime("%Y-%m-%d")
        time = now.strftime("%H:%M:%S")

        # ==================================
        # PREVENT DUPLICATE ATTENDANCE
        # ==================================

        if db.already_marked(user["id"], date):

            return jsonify(
                ok=False,
                message="You have already marked attendance today."
            ), 409

        # ==================================
        # SAVE ATTENDANCE
        # ==================================

        db.mark_attendance(
            user["id"],
            date,
            time,
            lat,
            lon,
            distance
        )

        # ==================================
        # SUCCESS RESPONSE
        # ==================================

        return jsonify(
            ok=True,
            message=f"Attendance marked for {user['name']} at {time}.",
            name=user["name"],
            date=date,
            time=time,
            distance=round(distance, 2)
        )

    except (ValueError, TypeError):

        return jsonify(
            ok=False,
            message="Invalid attendance input."
        ), 400

    except sqlite3.IntegrityError:

        return jsonify(
            ok=False,
            message="Attendance could not be saved or already exists."
        ), 409

    except Exception:

        app.logger.exception("Attendance failed")

        return jsonify(
            ok=False,
            message="Attendance could not be processed. Check server terminal."
        ), 500


# ==========================================
# EXPORT ATTENDANCE CSV
# FACULTY AND ADMIN ONLY
# ==========================================

@app.get("/api/export")
@roles_required("faculty", "admin")
def export_csv():

    rows = db.attendance_rows()

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "Name",
        "Date",
        "Time",
        "Latitude",
        "Longitude",
        "Distance (m)"
    ])

    # Prevent spreadsheet formula injection

    def safe_csv_value(value):

        if isinstance(value, str):

            if value.lstrip().startswith(
                ("=", "+", "-", "@")
            ) or value.startswith(("\t", "\r", "\n")):

                return "'" + value

        return value

    for row in rows:

        writer.writerow([
            safe_csv_value(value)
            for value in row
        ])

    mem = io.BytesIO(
        output.getvalue().encode("utf-8-sig")
    )

    mem.seek(0)

    return send_file(
        mem,
        mimetype="text/csv",
        as_attachment=True,
        download_name="attendance.csv"
    )


# ==========================================
# SYSTEM HEALTH CHECK
# ==========================================

@app.get("/api/health")
@roles_required("faculty", "admin")
def health():

    return jsonify(
        status="online",
        application="AttendAI",
        version="2.1.0"
    )


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(403)
def forbidden(error):

    return jsonify(
        ok=False,
        message="Access denied."
    ), 403


@app.errorhandler(404)
def not_found(error):

    return jsonify(
        ok=False,
        message="Page not found."
    ), 404


@app.errorhandler(413)
def request_too_large(error):

    return jsonify(
        ok=False,
        message="Image or request size is too large."
    ), 413


@app.errorhandler(500)
def internal_error(error):

    return jsonify(
        ok=False,
        message="An internal server error occurred."
    ), 500


# ==========================================
# START APPLICATION
# ==========================================


from schedule import schedule, init_schedule

init_schedule()
app.register_blueprint(schedule)



from directory import directory
app.register_blueprint(directory)


@app.get("/health")
def public_health():
    return jsonify(
        status="healthy",
        application="AttendAI"
    ), 200


from cloud_demo import init_cloud_demo
init_cloud_demo()


if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
