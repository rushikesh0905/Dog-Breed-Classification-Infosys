import os
from functools import lru_cache

from pymongo import MongoClient


class MongoConnectionError(RuntimeError):
    pass


def _build_mongo_uri() -> str:
    return os.getenv("MONGO_URI", "mongodb://localhost:27017")


def _build_database_name() -> str:
    return os.getenv("MONGO_DB_NAME", "pawfinder")


@lru_cache(maxsize=1)
def get_mongo_client() -> MongoClient:
    try:
        client = MongoClient(_build_mongo_uri(), serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        return client
    except Exception as exc:
        raise MongoConnectionError(f"Unable to connect to MongoDB: {exc}") from exc


def get_mongo_db():
    return get_mongo_client()[_build_database_name()]


def get_collection(name: str):
    return get_mongo_db()[name]
