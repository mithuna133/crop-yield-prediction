"""Authentication utilities: password hashing, token generation, and route protection."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable, Dict

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from backend.database import get_user_by_id


def hash_password(password: str) -> str:
    """Hash a plain-text password securely using Werkzeug."""
    return generate_password_hash(password, method="pbkdf2:sha256")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plain-text password against its stored hash."""
    return check_password_hash(password_hash, password)


def _get_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="crop-yield-auth")


def generate_auth_token(user_id: int, email: str) -> str:
    """Create a signed expiring authentication token."""
    serializer = _get_serializer()
    return serializer.dumps({"user_id": user_id, "email": email})


def verify_auth_token(token: str) -> Dict[str, Any]:
    """Validate and decode a signed authentication token."""
    max_age = current_app.config.get("JWT_EXPIRY_HOURS", 24) * 3600
    serializer = _get_serializer()
    return serializer.loads(token, max_age=max_age)


def require_auth(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator enforcing Bearer token authentication on protected API routes."""

    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Authentication token required."}), 401

        token = auth_header.split(" ", 1)[1].strip()
        if not token:
            return jsonify({"error": "Authentication token is empty."}), 401

        try:
            payload = verify_auth_token(token)
        except SignatureExpired:
            return jsonify({"error": "Session expired. Please log in again."}), 401
        except BadSignature:
            return jsonify({"error": "Invalid authentication token."}), 401

        user = get_user_by_id(int(payload["user_id"]))
        if not user:
            return jsonify({"error": "Authenticated user no longer exists."}), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper
