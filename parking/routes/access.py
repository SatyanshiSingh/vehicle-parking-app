from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def role_required(role):
    """Allow a view only for signed-in accounts with this role."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


admin_required = role_required("admin")
user_required = role_required("user")
