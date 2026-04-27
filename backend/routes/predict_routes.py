import os
from flask import Blueprint, current_app, jsonify, request, url_for

from backend.services.breed_service import get_breed_details, normalize_breed_key


predict_bp = Blueprint("predict", __name__)


@predict_bp.post("/predict")
def predict():
    ml_service = current_app.config["ML_SERVICE"]

    if "image" not in request.files:
        return jsonify({"success": False, "error": "No image file provided"}), 400

    file = request.files["image"]
    if not file or not file.filename:
        return jsonify({"success": False, "error": "No file selected"}), 400

    try:
        top_k = int(request.form.get("top_k", 5))
        top_k = max(1, min(top_k, 10))
    except Exception:
        top_k = 5

    try:
        unique_name, path = ml_service.save_upload(file)
        result = ml_service.predict(path, top_k=top_k)

        if not result.get("top_prediction"):
            return jsonify({"success": False, "error": "Model returned no predictions"}), 500

        response = {
            "success": True,
            "predictions": [],
            "result_image_url": url_for("files.uploaded_file", filename=unique_name),
        }

        breed_info = current_app.config.get("BREED_INFO", {})

        for item in result["predictions"]:
            breed_name = item.get("breed", "")
            response["predictions"].append(
                {
                    **item,
                    "details": get_breed_details(breed_name, breed_info),
                }
            )

        top_prediction = result["top_prediction"]
        if top_prediction:
            response["top_prediction"] = {
                **top_prediction,
                "details": get_breed_details(top_prediction.get("breed", ""), breed_info),
            }

        return jsonify(response)
    except FileNotFoundError as exc:
        return jsonify({"success": False, "error": str(exc)}), 500
    except Exception as exc:
        return jsonify({"success": False, "error": f"Prediction failed: {exc}"}), 500
