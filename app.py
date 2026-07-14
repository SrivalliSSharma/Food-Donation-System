import os
import sys
from flask import Flask, render_template, redirect, url_for, flash
from flask_cors import CORS
from flask_login import LoginManager
import sqlite3

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from config import Config
from routes.auth import auth_bp, get_user_by_id
from routes.donor import donor_bp
from routes.ngo import ngo_bp
from routes.volunteer import volunteer_bp
from routes.admin import admin_bp
from routes.api import api_bp
from database.init_db import init_db

app = Flask(__name__)
app.config.from_object(Config)

# Enable CORS for APIs
CORS(app)

# Initialize Login Manager
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'warning'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)

# Register Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(donor_bp)
app.register_blueprint(ngo_bp)
app.register_blueprint(volunteer_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(api_bp)

# Check database existence and initialize it if missing
if not os.path.exists(Config.DATABASE_PATH):
    print("Database file not found. Running setup and seeding...")
    init_db()

@app.route('/')
def index():
    """Lobby landing page showing system impact counter metrics."""
    # Query summary impact metrics from DB for the public landing page
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        totals = conn.execute(
            """SELECT 
               (SELECT COUNT(*) FROM donations) as total_donations,
               (SELECT COUNT(*) FROM ngos) as total_ngos,
               (SELECT SUM(quantity) FROM donations WHERE status = 'Delivered') as total_saved_food"""
        ).fetchone()
        
        food_saved = totals['total_saved_food'] if totals['total_saved_food'] else 0.0
        carbon_reduced = round(food_saved * 2.5, 1)
        active_ngos = totals['total_ngos']
    except Exception:
        food_saved = 0.0
        carbon_reduced = 0.0
        active_ngos = 0
    finally:
        conn.close()
        
    return render_template(
        'index.html',
        food_saved=food_saved,
        carbon_reduced=carbon_reduced,
        active_ngos=active_ngos
    )

# --- Error Handlers ---
@app.errorhandler(404)
def page_not_found(e):
    return render_template('error.html', error_title="404 - Page Not Found", error_msg="The page you are looking for does not exist or has been moved."), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('error.html', error_title="500 - Internal Server Error", error_msg="An unexpected error occurred in our AI engine or database connection. Please try again later."), 500

@app.errorhandler(413)
def request_entity_too_large(e):
    return render_template('error.html', error_title="413 - Payload Too Large", error_msg="The file uploaded exceeds our maximum allowed size limit of 16 Megabytes."), 413

if __name__ == '__main__':
    # Verify/create folders
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(Config.MODELS_DIR, exist_ok=True)
    
    app.run(host='0.0.0.0', port=5000, debug=True)
