from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.models import append_chat_history, ensure_chat_indexes
from backend.services.chat_service import build_chat_response


chat_bp = Blueprint("chat", __name__)


@chat_bp.post("/chat")
@jwt_required(optional=True)
def chat():
    data = request.get_json(silent=True) or request.form or {}
    message = (data.get("message") or "").strip()

    top_prediction = None
    ml_service = current_app.config["ML_SERVICE"]

    if "image" in request.files:
        file = request.files["image"]
        if file and file.filename:
            try:
                _, image_path = ml_service.save_upload(file)
                pred_result = ml_service.predict(image_path, top_k=3)
                top_prediction = pred_result.get("top_prediction")
            except Exception:
                top_prediction = None

    username = get_jwt_identity() or "anonymous"
    breed_info = current_app.config["BREED_INFO"]
    response_text = build_chat_response(
        message=message,
        breed_info=breed_info,
        session_id=str(username),
        top_prediction=top_prediction,
    )

    if username != "anonymous":
        append_chat_history(username=username, user_message=message, bot_response=response_text)

    return jsonify(
        {
            "success": True,
            "response": response_text,
            "top_prediction": top_prediction,
        }
    )
