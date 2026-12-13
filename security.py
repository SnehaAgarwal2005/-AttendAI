from functools import wraps
from flask import jsonify, request, redirect, url_for
from flask_login import current_user


def roles_required(*roles):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            if not current_user.is_authenticated:

                if request.path.startswith("/api/"):
                    return jsonify(
                        ok=False,
                        message="Authentication required."
                    ), 401

                return redirect(url_for("auth.login"))

            if current_user.role not in roles:

                return jsonify(
                    ok=False,
                    message="Access denied. Insufficient permissions."
                ), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator
