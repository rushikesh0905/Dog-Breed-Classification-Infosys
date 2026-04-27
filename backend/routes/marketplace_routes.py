from flask import Blueprint, current_app, jsonify
from backend.services.breed_service import get_marketplace_items


marketplace_bp = Blueprint("marketplace", __name__)


@marketplace_bp.get("/marketplace_items")
def marketplace_items():
    breed_info = current_app.config["BREED_INFO"]
    items = get_marketplace_items(breed_info, limit=12)
    return jsonify({"success": True, "items": items})
