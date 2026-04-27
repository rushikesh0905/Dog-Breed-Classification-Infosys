from backend.models import create_user, ensure_user_indexes
from backend.models import ensure_cart_indexes, ensure_chat_indexes, ensure_contact_indexes


def init_database():
    ensure_user_indexes()
    ensure_contact_indexes()
    ensure_cart_indexes()
    ensure_chat_indexes()


def seed_demo_users():
    demo_users = [
        {"username": "admin", "email": "admin@pawfinder.test", "full_name": "Administrator", "password": "admin123"},
        {"username": "user", "email": "user@pawfinder.test", "full_name": "Regular User", "password": "user123"},
        {"username": "demo", "email": "demo@pawfinder.test", "full_name": "Demo User", "password": "demo123"},
    ]

    for item in demo_users:
        try:
            from backend.models import find_user_by_username

            exists = find_user_by_username(item["username"])
        except Exception:
            exists = None

        if exists:
            continue
        create_user(
            username=item["username"],
            email=item["email"],
            password=item["password"],
            full_name=item["full_name"],
        )
