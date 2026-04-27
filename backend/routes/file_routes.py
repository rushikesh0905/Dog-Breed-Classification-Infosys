from flask import Blueprint, current_app, send_from_directory


file_bp = Blueprint("files", __name__)


@file_bp.get("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@file_bp.get("/static/<path:filename>")
def static_file(filename):
    return send_from_directory(current_app.config["STATIC_FOLDER"], filename)
