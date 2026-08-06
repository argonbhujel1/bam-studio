import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'bam-studio-secret-key-2024-change-in-production'
    _basedir = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///' + os.path.join(_basedir, 'bam_studio.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
    ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp', 'gif'}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 3600 * 8  # 8 hours

    # Email (Gmail) – notification when contact form is submitted
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') or 'argonbhujel1@gmail.com'
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') or 'gygaxharvgvmmswd'
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'argonbhujel1@gmail.com'
    MAIL_RECEIVER = os.environ.get('MAIL_RECEIVER') or 'argonbhujel1@gmail.com'
    # Public site URL for email links (Render sets RENDER_EXTERNAL_URL)
    PUBLIC_URL = os.environ.get('PUBLIC_URL') or os.environ.get('RENDER_EXTERNAL_URL') or 'http://127.0.0.1:5000'
