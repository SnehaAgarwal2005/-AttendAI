
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort
)

from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
)

import db

auth = Blueprint("auth", __name__)
login_manager = LoginManager()
login_manager.login_view = "auth.login"


class Account(UserMixin):
    def __init__(self, row):
        self.id = row["id"]
        self.name = row["name"]
        self.email = row["email"]
        self.role = row["role"]
        self.face_user_id = row["face_user_id"]


@login_manager.user_loader
def load_user(user_id):
    row = db.get_account(user_id)
    return Account(row) if row else None


@auth.route("/login", methods=["GET", "POST"])
@auth.route("/login/<role>", methods=["GET", "POST"])
def login(role=None):
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    role = role or request.args.get("role", "")
    if role not in ("student", "faculty", "admin"):
        role = ""

    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")

        account = db.authenticate(email, password)

        if account and (not role or account["role"] == role):
            login_user(Account(account))
            return redirect(url_for("auth.dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html", role=role)


@auth.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@auth.get("/dashboard")
@login_required
def dashboard():
    return redirect(url_for(
        "auth." + current_user.role + "_dashboard"
    ))


@auth.get("/dashboard/student")
@login_required
def student_dashboard():
    if current_user.role != "student":
        abort(403)

    return render_template(
        "dashboard/student.html",
        user=current_user,
        stats=db.student_analytics(current_user.id)
    )


@auth.get("/dashboard/faculty")
@login_required
def faculty_dashboard():
    if current_user.role != "faculty":
        abort(403)

    return render_template(
        "dashboard/faculty.html",
        user=current_user,
        stats=db.faculty_analytics(current_user.id)
    )


@auth.get("/dashboard/admin")
@login_required
def admin_dashboard():

    if current_user.role != "admin":
        abort(403)

    return render_template(
        "dashboard/admin.html",
        user=current_user,
        stats=db.admin_analytics()
    )

