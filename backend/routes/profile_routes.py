from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.models import (
    add_cart_item,
    clear_cart_items,
    count_cart_items,
    ensure_cart_indexes,
    ensure_chat_indexes,
    find_user_by_username,
    list_cart_items,
    list_chat_history,
    public_user_payload,
    remove_cart_item,
    update_user_profile,
)


profile_bp = Blueprint("profile", __name__)


@profile_bp.get("/api/profile")
@jwt_required()
def get_profile():
    username = get_jwt_identity()
    user = find_user_by_username(username)
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404

    return jsonify({"success": True, **public_user_payload(user, cart_count=count_cart_items(username))})


@profile_bp.post("/api/profile")
@jwt_required()
def update_profile():
    username = get_jwt_identity()
    user = find_user_by_username(username)
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404

    data = request.get_json(silent=True) or request.form or {}
    full_name = data.get("full_name", user.get("full_name"))
    email = data.get("email", user.get("email"))
    update_user_profile(username, full_name=full_name, email=email)

    return jsonify({"success": True, "message": "Profile updated successfully"})


@profile_bp.get("/api/cart")
@jwt_required()
def get_cart():
    username = get_jwt_identity()
    items = list_cart_items(username)
    for item in items:
        item["_id"] = str(item.get("_id"))
    return jsonify({"success": True, "items": items, "cart_count": len(items)})


@profile_bp.post("/add_to_cart")
@jwt_required()
def add_to_cart():
    username = get_jwt_identity()
    data = request.get_json(silent=True) or request.form or {}
    breed = data.get("breed")
    price = data.get("price")

    if not breed:
        return jsonify({"success": False, "message": "Missing breed"}), 400

    add_cart_item(username=username, breed=breed, price=price)
    count = count_cart_items(username)
    return jsonify({"success": True, "cart_count": count})


@profile_bp.post("/remove_from_cart")
@jwt_required()
def remove_from_cart():
    username = get_jwt_identity()
    data = request.get_json(silent=True) or request.form or {}
    breed = data.get("breed")

    remove_cart_item(username=username, breed=breed)
    count = count_cart_items(username)
    return jsonify({"success": True, "cart_count": count})


@profile_bp.post("/clear_cart")
@jwt_required()
def clear_cart():
    username = get_jwt_identity()
    clear_cart_items(username)
    return jsonify({"success": True})


@profile_bp.get("/api/chat_history")
@jwt_required()
def chat_history():
    username = get_jwt_identity()
    rows = list_chat_history(username)
    for row in rows:
        row["_id"] = str(row.get("_id"))
    return jsonify({"success": True, "items": rows})
