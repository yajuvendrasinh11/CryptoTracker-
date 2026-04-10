from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    
    # Enhanced User Management Fields
    role = db.Column(db.String(20), default='user')  # user, analyst, researcher, trader, admin
    is_blocked = db.Column(db.Boolean, default=False)
    is_approved = db.Column(db.Boolean, default=True)
    last_activity = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # OTP Support for Password Reset
    otp_code = db.Column(db.String(6), nullable=True)
    otp_expiry = db.Column(db.DateTime, nullable=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class UserActivity(db.Model):
    """Track user actions for audit and monitoring"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='activities')

class Crypto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

class DataSource(db.Model):
    """Manage external data sources and APIs"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    api_type = db.Column(db.String(50), nullable=False)  # coingecko, binance, yahoo, news
    api_key = db.Column(db.Text, nullable=True)
    api_secret = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    last_update = db.Column(db.DateTime, nullable=True)
    update_frequency = db.Column(db.Integer, default=3600)  # seconds
    rate_limit = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class APIError(db.Model):
    """Log API errors for monitoring"""
    id = db.Column(db.Integer, primary_key=True)
    data_source_id = db.Column(db.Integer, db.ForeignKey('data_source.id'), nullable=True)
    error_type = db.Column(db.String(50), nullable=False)
    error_message = db.Column(db.Text, nullable=False)
    endpoint = db.Column(db.String(200), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    data_source = db.relationship('DataSource', backref='errors')

class ModelPerformance(db.Model):
    """Track model accuracy metrics"""
    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(50), nullable=False)  # ARIMA, LSTM, Prophet
    symbol = db.Column(db.String(20), nullable=False)
    rmse = db.Column(db.Float, nullable=True)
    mae = db.Column(db.Float, nullable=True)
    mape = db.Column(db.Float, nullable=True)
    r2_score = db.Column(db.Float, nullable=True)
    training_time = db.Column(db.Float, nullable=True)  # seconds
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class ModelConfig(db.Model):
    """Store model hyperparameters and settings"""
    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(50), unique=True, nullable=False)
    model_type = db.Column(db.String(50), nullable=True)  # Added model_type
    is_enabled = db.Column(db.Boolean, default=True)
    hyperparameters = db.Column(db.Text, nullable=True)  # JSON string
    last_trained = db.Column(db.DateTime, nullable=True)
    version = db.Column(db.Integer, default=1)

class BackupSchedule(db.Model):
    """Manage database backup schedules"""
    id = db.Column(db.Integer, primary_key=True)
    frequency = db.Column(db.String(20), default='daily')  # daily, weekly, monthly
    last_backup = db.Column(db.DateTime, nullable=True)
    next_backup = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    backup_path = db.Column(db.String(200), nullable=True)
    retention_days = db.Column(db.Integer, default=30)

class SystemSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Data Source Config
    coingecko_api_key = db.Column(db.String(100), nullable=True)
    binance_api_key = db.Column(db.String(100), nullable=True)
    refresh_rate = db.Column(db.Integer, default=60) # In seconds
    
    # Model Config
    default_model = db.Column(db.String(20), default='ARIMA') # ARIMA/LSTM/Prophet
    enable_cleaning = db.Column(db.Boolean, default=True)
    
    # Data Preprocessing
    missing_value_strategy = db.Column(db.String(20), default='forward_fill')  # mean, median, forward_fill, drop
    outlier_detection = db.Column(db.String(20), default='iqr')  # iqr, zscore, isolation_forest
    normalization_method = db.Column(db.String(20), default='minmax')  # minmax, standard, robust
    
    # Sentiment Config
    news_api_key = db.Column(db.String(100), nullable=True)
    sentiment_threshold = db.Column(db.Float, default=0.2)
    sentiment_sources = db.Column(db.Text, nullable=True)  # JSON array
    
    # Dashboard Config
    chart_update_frequency = db.Column(db.Integer, default=5)  # seconds
    default_chart_type = db.Column(db.String(20), default='candlestick')
    
    # Twilio / SMS Config
    twilio_account_sid = db.Column(db.String(100), nullable=True)
    twilio_auth_token = db.Column(db.String(100), nullable=True)
    twilio_phone_number = db.Column(db.String(20), nullable=True)
    
    # Security
    enable_2fa = db.Column(db.Boolean, default=False)
    maintenance_mode = db.Column(db.Boolean, default=False)
    session_timeout = db.Column(db.Integer, default=3600)  # seconds
    max_login_attempts = db.Column(db.Integer, default=5)

class SystemLog(db.Model):
    """System-wide logging for monitoring"""
    id = db.Column(db.Integer, primary_key=True)
    level = db.Column(db.String(20), nullable=False)  # INFO, WARNING, ERROR, CRITICAL
    category = db.Column(db.String(50), nullable=False)  # system, prediction, api, user
    message = db.Column(db.Text, nullable=False)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
