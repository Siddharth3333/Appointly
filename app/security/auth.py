from functools import wraps

from flask import session, jsonify


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if "user_id" not in session:
            return jsonify({
                "error": "Authentication required."
            }), 401

        return view(*args, **kwargs)

    return wrapped_view