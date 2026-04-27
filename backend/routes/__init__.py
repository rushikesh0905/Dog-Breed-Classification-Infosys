from .auth_routes import auth_bp
from .predict_routes import predict_bp
from .chat_routes import chat_bp
from .marketplace_routes import marketplace_bp
from .profile_routes import profile_bp
from .file_routes import file_bp
from .health_routes import health_bp
from .contact_routes import contact_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(predict_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(marketplace_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(file_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(contact_bp)
