import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get('SECRET_KEY', 'smart-food-donation-secret-key-9f82d3')
    
    # Database configuration
    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'food_donation.db')
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH}"
    
    # Upload configurations
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    
    # Models folder
    MODELS_DIR = os.path.join(BASE_DIR, 'models')
    
    # Mock settings for notifications
    EMAIL_SENDER = "notifications@smartfooddonation.org"
    SMS_API_URL = "https://api.sms-gateway.mock/send"
