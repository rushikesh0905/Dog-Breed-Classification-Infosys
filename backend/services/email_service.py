import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timezone


ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "rrushikeshargade@gmail.com")


def _format_contact_email(name: str, email: str, subject: str, message: str, timestamp: str) -> tuple[str, str]:
    email_subject = "New Contact Form Submission"
    body = (
        "A new contact form submission was received.\n\n"
        f"Name: {name}\n"
        f"Email: {email}\n"
        f"Subject: {subject}\n"
        f"Message: {message}\n"
        f"Timestamp: {timestamp}\n"
    )
    return email_subject, body


def send_contact_email(name: str, email: str, subject: str, message: str, timestamp: datetime | None = None):
    smtp_user = os.getenv("EMAIL_USER")
    smtp_pass = os.getenv("EMAIL_PASS")
    if not smtp_user or not smtp_pass:
        return False, "EMAIL_USER or EMAIL_PASS is not configured"

    ts = (timestamp or datetime.now(timezone.utc)).isoformat()
    email_subject, body = _format_contact_email(name, email, subject, message, ts)

    msg = MIMEMultipart()
    msg["From"] = smtp_user
    msg["To"] = ADMIN_EMAIL
    msg["Subject"] = email_subject
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return True, None
    except Exception as exc:
        return False, str(exc)
