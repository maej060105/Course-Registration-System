"""Course Registration System - Flask backend entrypoint.

Run from the backend directory:
    pip install -r requirements.txt
    python app.py
"""

import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS

from controllers.auth_controller import auth_bp
from controllers.courses_controller import courses_bp
from controllers.registrations_controller import registrations_bp
from controllers.admin_controller import admin_bp

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


def create_app():
    app = Flask(__name__)
    CORS(app, supports_credentials=True)

    app.register_blueprint(auth_bp)
    app.register_blueprint(courses_bp)
    app.register_blueprint(registrations_bp)
    app.register_blueprint(admin_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "course-registration-api"}), 200

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"message": "Endpoint not found"}), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify({"message": "Internal server error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("FLASK_PORT", "5000")), debug=True)
