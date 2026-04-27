import os
import sys


CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from flask import Flask, jsonify
from flask_cors import CORS

from backend.config import Config
from backend.extensions import db, jwt
from backend.routes import register_blueprints
from backend.database.init_db import init_database, seed_demo_users
from backend.services.breed_service import load_breed_info
from backend.services.ml_service import MLService


def create_app():
    app = Flask(
        __name__,
        static_folder=Config.STATIC_FOLDER,
        static_url_path="/static",
    )
    app.config.from_object(Config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    CORS(
        app,
        resources={r"/*": {"origins": app.config["ALLOWED_ORIGINS"]}},
        allow_headers=["Content-Type", "Authorization"],
        supports_credentials=False,
    )

    db.init_app(app)
    jwt.init_app(app)

    breed_info = load_breed_info(app.config["BREED_INFO_PATH"])
    app.config["BREED_INFO"] = breed_info
    app.config["ML_SERVICE"] = MLService(
        models_dir=app.config["MODELS_DIR"],
        upload_folder=app.config["UPLOAD_FOLDER"],
        breed_info=breed_info,
    )

    register_blueprints(app)

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"success": False, "error": "Route not found"}), 404

    @app.errorhandler(500)
    def internal(_):
        return jsonify({"success": False, "error": "Internal server error"}), 500

    with app.app_context():
        init_database()
        seed_demo_users()

    return app


app = create_app()


if __name__ == "__main__":
    print("Starting API backend on http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
