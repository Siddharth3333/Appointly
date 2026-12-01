import re

from app.security.auth import login_required
from flask import Blueprint, request, jsonify, session
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User
from app.security.passwords import hash_password, verify_password


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def valid_email(email):
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return re.match(pattern, email) is not None


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    business_name = data.get("business_name")

    if not all(isinstance(value, str) for value in (name, email, password)):
        return jsonify({
            "error": "Name, email and password are required."
        }), 400

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return jsonify({
            "error": "Name, email and password are required."
        }), 400

    if len(name) > 120:
        return jsonify({
            "error": "Name must not exceed 120 characters."
        }), 400

    if len(email) > 255 or not valid_email(email):
        return jsonify({
            "error": "Please provide a valid email address."
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must be at least 8 characters long."
        }), 400

    if len(password) > 128:
        return jsonify({
            "error": "Password must not exceed 128 characters."
        }), 400

    if business_name is not None:
        if not isinstance(business_name, str):
            return jsonify({
                "error": "Business name must be a string."
            }), 400

        business_name = business_name.strip() or None

        if business_name and len(business_name) > 150:
            return jsonify({
                "error": "Business name must not exceed 150 characters."
            }), 400

    existing_user = db.session.scalar(
        db.select(User).where(User.email == email)
    )

    if existing_user:
        return jsonify({
            "error": "An account with this email already exists."
        }), 409

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        business_name=business_name
    )

    try:
        db.session.add(user)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "error": "An account with this email already exists."
        }), 409

    return jsonify({
        "message": "Account created successfully.",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "business_name": user.business_name
        }
    }), 201

@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON."
        }), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "error": "Email and password are required."
        }), 400

    email = email.strip().lower()

    if not email or not password:
        return jsonify({
            "error": "Email and password are required."
        }), 400

    if len(email) > 255 or len(password) > 128:
        return jsonify({
            "error": "Invalid email or password."
        }), 400

    user = db.session.scalar(
        db.select(User).where(User.email == email)
    )

    if user is None or not user.is_active:
        return jsonify({
            "error": "Invalid email or password."
        }), 401

    if not verify_password(password, user.password_hash):
        return jsonify({
            "error": "Invalid email or password."
        }), 401

    session.clear()
    session["user_id"] = user.id
    session.permanent = True

    return jsonify({
        "message": "Login successful.",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "business_name": user.business_name
        }
    }), 200

@auth_bp.post("/logout")
def logout():
    session.clear()

    return jsonify({
        "message": "Logout successful."
    }), 200

@auth_bp.get("/me")
@login_required
def get_current_user():

    user = db.session.get(User, session["user_id"])

    if user is None or not user.is_active:
        session.clear()

        return jsonify({
            "error": "Authentication required."
        }), 401

    return jsonify({
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "business_name": user.business_name
        }
    }), 200