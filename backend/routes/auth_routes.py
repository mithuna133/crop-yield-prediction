"""Authentication routes: registration, login, and profile retrieval."""

from __future__ import annotations

import sqlite3

from flask import Blueprint, g, jsonify, request

from backend.auth import (
    generate_auth_token,
    hash_password,
    require_auth,
    verify_password,
)
from backend.database import create_user, get_user_by_email
from backend.models.schemas import (
    validate_login_payload,
    validate_registration_payload,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


@auth_bp.route("/register", methods=["POST"])
def register():
    payload = request.get_json(silent=True)
    cleaned, err = validate_registration_payload(payload)
    if err:
        return jsonify({"error": err}), 400

    existing = get_user_by_email(cleaned["email"])
    if existing:
        return jsonify({"error": "An account with this email already exists."}), 409

    password_hash = hash_password(cleaned["password"])
    try:
        user = create_user(cleaned["name"], cleaned["email"], password_hash)
    except sqlite3.IntegrityError:
        return jsonify({"error": "An account with this email already exists."}), 409

    token = generate_auth_token(user["id"], user["email"])
    return jsonify(
        {
            "message": "Registration successful.",
            "token": token,
            "user": user,
        }
    ), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True)
    cleaned, err = validate_login_payload(payload)
    if err:
        return jsonify({"error": err}), 400

    user = get_user_by_email(cleaned["email"])
    if not user or not verify_password(cleaned["password"], user["password_hash"]):
        return jsonify({"error": "Invalid email or password."}), 401

    token = generate_auth_token(user["id"], user["email"])
    public_user = {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "created_at": user["created_at"],
    }
    return jsonify(
        {
            "message": "Login successful.",
            "token": token,
            "user": public_user,
        }
    ), 200


@auth_bp.route("/profile", methods=["GET"])
@require_auth
def profile():
    return jsonify({"user": g.current_user}), 200
