from flask import Blueprint, jsonify, request

from backend.models import create_contact_submission, ensure_contact_indexes
from backend.services.email_service import send_contact_email

contact_bp = Blueprint("contact", __name__)


@contact_bp.post("/contact")
def contact_submit():
    data = request.get_json(silent=True) or request.form or {}
    name = data.get("name")
    email = data.get("email")
    subject = data.get("subject")
    message = data.get("message")

    if not name or not email or not subject or not message:
        return jsonify({"success": False, "message": "All fields are required."}), 400

    try:
        saved = create_contact_submission(name=name, email=email, subject=subject, message=message)
    except Exception as exc:
        return jsonify({"success": False, "message": f"Failed to save contact message: {exc}"}), 500

    email_sent, email_error = send_contact_email(
        name=name,
        email=email,
        subject=subject,
        message=message,
        timestamp=saved.get("timestamp"),
    )

    response = {
        "success": True,
        "message": "Thank you for your message! We will get back to you soon.",
        "saved": True,
        "email_sent": email_sent,
    }
    if not email_sent:
        response["warning"] = email_error or "Contact saved but email could not be sent."

    return jsonify(response), 201 if email_sent else 200
