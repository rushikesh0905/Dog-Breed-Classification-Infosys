from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity

from backend.models import (
    create_user,
    ensure_user_indexes,
    find_user_by_username,
    find_user_by_username_or_email,
    get_cart_count,
    public_user_payload,
    verify_password,
)


auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or request.form or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    full_name = (data.get("full_name") or "").strip()
    password = data.get("password")

    if not username or not email or not password:
        return jsonify({"success": False, "message": "username, email and password are required"}), 400

    user, error = create_user(username=username, email=email, password=password, full_name=full_name or username)
    if error:
        return jsonify({"success": False, "message": error}), 409

    return jsonify({"success": True, "message": "Account created successfully", "user": public_user_payload(user)})


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or request.form or {}
    username = (data.get("username") or "").strip()
    password = data.get("password")

    user = find_user_by_username_or_email(username)
    if not user or not verify_password(password or "", user.get("password_hash", "")):
        return jsonify({"success": False, "message": "Invalid username or password"}), 401

    token = create_access_token(identity=user["username"])
    return jsonify(
        {
            "success": True,
            "token": token,
            "user": public_user_payload(user, cart_count=get_cart_count(user["username"])),
        }
    )


@auth_bp.get("/me")
@jwt_required()
def me():
    username = get_jwt_identity()
    user = find_user_by_username(username)
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404

    return jsonify({"success": True, "user": public_user_payload(user, cart_count=get_cart_count(username))})
