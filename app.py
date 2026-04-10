"""
Flask Web Dashboard for Cryptocurrency Data
"""

import json
import sys
import os
import csv
import io
import shutil
import psutil
from flask import Flask, render_template, jsonify, request, redirect, url_for, flash, Response, send_file, session
import plotly
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime, timedelta
from twilio.rest import Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import models (this assumes models.py is in the same directory)
from models import (db, User, Crypto, SystemSettings, UserActivity, DataSource, 
                   APIError, ModelPerformance, ModelConfig, BackupSchedule, SystemLog)

from data_collector import CryptoDataCollector, calculate_correlation_matrix
from config import CRYPTO_SYMBOLS, PERIODS, INTERVALS, DEFAULT_CRYPTO, FLASK_HOST, FLASK_PORT, FLASK_DEBUG

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = 'dev-secret-key-change-this-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///crypto.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@app.after_request
def add_ngrok_header(response):
    """Add header to bypass ngrok's free-tier browser warning page."""
    response.headers['ngrok-skip-browser-warning'] = '1'
    return response

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_db():
    """Initialize the database with default data"""
    with app.app_context():
        db.create_all()
        
        # Create default admin if not exists
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
            print("Created default admin user (admin/admin123)")
        
        # Create default user if not exists
        if not User.query.filter_by(username='user').first():
            user = User(username='user', is_admin=False)
            user.set_password('user123')
            db.session.add(user)
            print("Created default regular user (user/user123)")
            
        # Seed cryptocurrencies from config if DB is empty
        if not Crypto.query.first():
            for symbol in CRYPTO_SYMBOLS:
                if not Crypto.query.filter_by(symbol=symbol).first():
                    new_crypto = Crypto(symbol=symbol)
                    db.session.add(new_crypto)
            print("Seeded default cryptocurrencies")
            
        # Seed AI Model Configurations
        if not ModelConfig.query.first():
            models = [
                ('ARIMA', 'ARIMA (Time Series)', '{"p": 5, "d": 1, "q": 0}'),
                ('LSTM', 'LSTM (Neural Network)', '{"epochs": 50, "batch_size": 32, "layers": [64, 32]}'),
                ('Prophet', 'Prophet (Facebook)', '{"daily_seasonality": true, "weekly_seasonality": true}')
            ]
            for name, mtype, hyper in models:
                db.session.add(ModelConfig(model_name=name, model_type=mtype, hyperparameters=hyper, version=1))
            print("Seeded default AI models")

        # Seed Model Performance Metrics
        if not ModelPerformance.query.first():
            metrics = [
                ('ARIMA', 'BTC-USD', 0.0245, 0.0182, 1.25, 0.94),
                ('LSTM', 'ETH-USD', 0.0312, 0.0245, 1.85, 0.91),
                ('Prophet', 'ADA-USD', 0.0198, 0.0142, 0.95, 0.96)
            ]
            for name, sym, rmse, mae, mape, r2 in metrics:
                db.session.add(ModelPerformance(
                    model_name=name, symbol=sym, rmse=rmse, mae=mae, mape=mape, 
                    r2_score=r2, training_time=12.5, timestamp=datetime.utcnow() - timedelta(hours=2)
                ))
            print("Seeded model performance metrics")

        # Seed Data Sources
        if not DataSource.query.first():
            sources = [
                ('Yahoo Finance API', 'yahoo', 3600),
                ('CoinGecko API', 'coingecko', 7200),
                ('Binance WebSocket', 'binance', 60)
            ]
            for name, api, freq in sources:
                db.session.add(DataSource(name=name, api_type=api, update_frequency=freq, is_active=True))
            print("Seeded default data sources")

        # Seed System Logs
        if not SystemLog.query.first():
            logs = [
                ('INFO', 'SYSTEM', 'Database initialized successfully'),
                ('INFO', 'CONFIG', 'Seeded default AI models and data sources'),
                ('DEBUG', 'NETWORK', 'Connected to Yahoo Finance WebSocket'),
                ('INFO', 'SECURITY', 'Admin session started from 127.0.0.1')
            ]
            for level, cat, msg in logs:
                db.session.add(SystemLog(level=level, category=cat, message=msg, timestamp=datetime.utcnow()))
            print("Seeded initial system logs")

        # Initialize System Settings
        if not SystemSettings.query.first():
            defaults = SystemSettings(
                refresh_rate=60,
                default_model='ARIMA',
                enable_cleaning=True
            )
            db.session.add(defaults)
            print("Initialized System Settings")

        db.session.commit()
        print("Database initialized!")

# ... (Chart generation functions remain the same) ...

def create_candlestick_chart(df, symbol):
    """Create a candlestick chart with volume subplot"""
    
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        subplot_titles=(f'{symbol} Price', 'Volume'),
        row_heights=[0.7, 0.3]
    )
    
    # Convert datetime to string to avoid timezone issues with Plotly JS
    # Also convert numeric columns to lists to prevent binary encoding in JSON
    dates = df['Datetime'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist()
    open_prices = df['Open'].tolist()
    high_prices = df['High'].tolist()
    low_prices = df['Low'].tolist()
    close_prices = df['Close'].tolist()
    volume = df['Volume'].tolist()

    # Candlestick chart
    fig.add_trace(
        go.Candlestick(
            x=dates,
            open=open_prices,
            high=high_prices,
            low=low_prices,
            close=close_prices,
            name='OHLC',
            increasing_line_color='#00ff88',
            decreasing_line_color='#ff4757'
        ),
        row=1, col=1
    )
    
    # Volume bar chart
    colors = ['#00ff88' if close >= open else '#ff4757' 
              for close, open in zip(close_prices, open_prices)]
    
    fig.add_trace(
        go.Bar(
            x=dates,
            y=volume,
            name='Volume',
            marker_color=colors,
            opacity=0.6
        ),
        row=2, col=1
    )
    
    # Update layout with dark theme
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis_rangeslider_visible=False,
        showlegend=False,
        height=600,
        margin=dict(l=50, r=50, t=50, b=50),
        font=dict(color='#ffffff'),
        xaxis=dict(
            gridcolor='rgba(255,255,255,0.1)',
            showgrid=True
        ),
        yaxis=dict(
            gridcolor='rgba(255,255,255,0.1)',
            showgrid=True,
            side='right'
        ),
        xaxis2=dict(
            gridcolor='rgba(255,255,255,0.1)',
            showgrid=True
        ),
        yaxis2=dict(
            gridcolor='rgba(255,255,255,0.1)',
            showgrid=True,
            side='right'
        )
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)


def create_line_chart(df, symbol):
    """Create a simple line chart"""
    
    fig = go.Figure()
    
    # Convert to lists for clean JSON
    dates = df['Datetime'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist()
    close_prices = df['Close'].tolist()

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=close_prices,
            mode='lines',
            name='Close Price',
            line=dict(color='#00ff88', width=2),
            fill='tozeroy',
            fillcolor='rgba(0, 255, 136, 0.1)'
        )
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=False,
        height=400,
        margin=dict(l=50, r=50, t=30, b=50),
        font=dict(color='#ffffff'),
        xaxis=dict(
            gridcolor='rgba(255,255,255,0.1)',
            showgrid=True
        ),
        yaxis=dict(
            gridcolor='rgba(255,255,255,0.1)',
            showgrid=True,
            side='right'
        )
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

# Routes


def get_common_context():
    """Helper to get common context for templates"""
    cryptos = Crypto.query.all()
    # Ensure unique symbols and sort them
    symbols = sorted(list(set([c.symbol for c in cryptos])))
    if not symbols:
        symbols = CRYPTO_SYMBOLS
    
    return {
        'symbols': symbols,
        'periods': PERIODS,
        'intervals': INTERVALS,
        'default_symbol': symbols[0] if symbols else DEFAULT_CRYPTO
    }

@app.route('/')
@app.route('/dashboard')
# @login_required  <-- Removed for Guest Access
def dashboard():
    """Main dashboard page"""
    context = get_common_context()
    return render_template('dashboard.html', **context)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('admin_panel'))
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        login_input = request.form.get('username')
        password = request.form.get('password')
        
        # Flexible Login: Check username, email, or phone
        user = User.query.filter((User.username == login_input) | 
                                 (User.email == login_input) | 
                                 (User.phone == login_input)).first()
        
        if user and user.check_password(password):
            login_user(user)
            if user.is_admin:
                return redirect(url_for('admin_panel'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'error')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        # Validation
        if not username or not password:
            flash('Username and password are required', 'error')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('register.html')

        # Check if username exists
        user = User.query.filter_by(username=username).first()
        if user:
            flash('Username already exists', 'error')
            return render_template('register.html')
        
        # Check if email exists (if provided)
        if email:
            existing_email = User.query.filter_by(email=email).first()
            if existing_email:
                flash('Email already registered', 'error')
                return render_template('register.html')
        
        # Handle empty strings for optional fields (convert to None)
        email_val = email if email else None
        phone_val = phone if phone else None

        # Create new user
        new_user = User(username=username, email=email_val, phone=phone_val)
        new_user.set_password(password)
        db.session.add(new_user)
        try:
            db.session.commit()
            # DIRECT DASHBOARD ACCESS
            login_user(new_user)
            flash('Account created successfully! Welcome to CryptoTracker.', 'success')
            return redirect(url_for('dashboard'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating account: {str(e)}', 'error')
            return render_template('register.html')


    return render_template('register.html')

# ==================== PASSWORD RESET (OTP via Gmail) ====================

def send_otp_email(to_email, otp, username):
    """Send OTP via Gmail SMTP"""
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    gmail_user = os.environ.get('GMAIL_EMAIL')
    gmail_password = os.environ.get('GMAIL_APP_PASSWORD')

    if not gmail_user or not gmail_password:
        return False, "Gmail not configured"

    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 480px; margin: auto; background: #0a0a14; 
                color: #ffffff; border-radius: 16px; padding: 32px; border: 1px solid rgba(255,255,255,0.1);">
        <div style="text-align: center; margin-bottom: 24px;">
            <h1 style="background: linear-gradient(135deg, #00f5a0, #00d9f5); 
                       -webkit-background-clip: text; -webkit-text-fill-color: transparent; 
                       font-size: 28px; margin: 0;">🔮 CryptoTracker</h1>
        </div>
        <h2 style="font-size: 20px; margin-bottom: 8px;">Password Reset OTP</h2>
        <p style="color: #94a3b8; margin-bottom: 24px;">Hi {username}, use this OTP to reset your password:</p>
        <div style="text-align: center; background: rgba(0,245,160,0.1); border: 1px solid rgba(0,245,160,0.3);
                    border-radius: 12px; padding: 24px; margin-bottom: 24px;">
            <span style="font-size: 40px; font-weight: 700; letter-spacing: 12px; color: #00f5a0;">{otp}</span>
        </div>
        <p style="color: #94a3b8; font-size: 14px; text-align: center;">
            ⏱️ This OTP expires in <strong style="color: #fff;">10 minutes</strong>.<br>
            If you didn't request this, ignore this email.
        </p>
    </div>
    """

    msg = MIMEMultipart('alternative')
    msg['Subject'] = f'🔑 Your CryptoTracker OTP: {otp}'
    msg['From'] = f'CryptoTracker <{gmail_user}>'
    msg['To'] = to_email
    msg.attach(MIMEText(html_body, 'html'))

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(gmail_user, gmail_password)
            server.sendmail(gmail_user, to_email, msg.as_string())
        return True, "Email sent"
    except Exception as e:
        print(f"Gmail Error: {e}")
        return False, str(e)


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        
        if user:
            import random
            otp = str(random.randint(1000, 9999))
            
            user.otp_code = otp
            user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
            db.session.commit()
            
            success, message = send_otp_email(email, otp, user.username)
            
            if success:
                flash(f'OTP sent to {email}. Check your inbox (and spam folder).', 'success')
            else:
                # Fallback: print to console in dev mode
                print(f"==========================================")
                print(f" [EMAIL SIMULATION] OTP for {user.username} ({email}): {otp} ")
                print(f"==========================================")
                flash(f'Could not send email ({message}). Check server console for OTP.', 'error')
            
            return redirect(url_for('verify_otp', email=email))
        else:
            flash('No account found with that email address.', 'error')
            
    return render_template('forgot_password.html')


@app.route('/verify-otp/<string:email>', methods=['GET', 'POST'])
def verify_otp(email):
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    # Check if OTP was already verified in this session
    otp_verified = session.get(f'otp_verified_{email}', False)

    if request.method == 'POST':
        step = request.form.get('step', '1')

        # ── Step 1: Verify the OTP ──
        if step == '1':
            otp_input = request.form.get('otp')
            user = User.query.filter_by(email=email).first()

            if not user:
                flash('User not found.', 'error')
                return redirect(url_for('login'))

            if user.otp_expiry < datetime.utcnow():
                flash('OTP has expired. Please request a new one.', 'error')
                session.pop(f'otp_verified_{email}', None)
                return redirect(url_for('forgot_password'))

            if user.otp_code != otp_input:
                flash('Incorrect OTP. Please try again.', 'error')
                return render_template('verify_otp.html', email=email, otp_verified=False)

            # OTP is correct — unlock password step
            session[f'otp_verified_{email}'] = True
            return render_template('verify_otp.html', email=email, otp_verified=True)

        # ── Step 2: Reset the password (only if OTP was verified) ──
        elif step == '2' and otp_verified:
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            user = User.query.filter_by(email=email).first()

            if not user:
                flash('User not found.', 'error')
                return redirect(url_for('login'))

            if new_password != confirm_password:
                flash('Passwords do not match.', 'error')
                return render_template('verify_otp.html', email=email, otp_verified=True)

            if len(new_password) < 6:
                flash('Password must be at least 6 characters.', 'error')
                return render_template('verify_otp.html', email=email, otp_verified=True)

            # Reset password and log in
            user.set_password(new_password)
            user.otp_code = None
            user.otp_expiry = None
            db.session.commit()

            # Clean up session
            session.pop(f'otp_verified_{email}', None)

            login_user(user)
            # No flash — redirect straight to dashboard without any persistent message
            return redirect(url_for('dashboard'))

        # Fallback — unauthorized access to step 2
        return redirect(url_for('forgot_password'))

    return render_template('verify_otp.html', email=email, otp_verified=otp_verified)


# ==================== OTP JSON API (For Postman Testing) ====================

@app.route('/api/send-otp', methods=['POST'])
def api_send_otp():
    """API Endpoint to send OTP"""
    data = request.get_json()
    if not data or 'phone' not in data:
        return jsonify({'message': 'Phone number required'}), 400
        
    phone = data['phone']
    user = User.query.filter_by(phone=phone).first()
    
    # Optional: You can choose to create a user if not exists for testing, 
    # but for security, usually we only send to registered users.
    # For this demo matching the JS example, we'll assume the user exists or just send it.
    
    # Generate 4-digit OTP
    import random
    otp = str(random.randint(1000, 9999))
    
    # If user exists, save to DB
    if user:
        user.otp_code = otp
        user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
        db.session.commit()
    else:
        # If user doesn't exist, we can't save it to the User model. 
        # In a real app we might return 404 or creating a temp store.
        # For now, let's return error if user not found to be safe.
        return jsonify({'message': 'User with this phone number not found'}), 404
    
    # Send SMS via Twilio
    settings = SystemSettings.query.first()
    account_sid = settings.twilio_account_sid if settings and settings.twilio_account_sid else os.environ.get('TWILIO_ACCOUNT_SID')
    auth_token = settings.twilio_auth_token if settings and settings.twilio_auth_token else os.environ.get('TWILIO_AUTH_TOKEN')
    twilio_phone = settings.twilio_phone_number if settings and settings.twilio_phone_number else os.environ.get('TWILIO_PHONE_NUMBER')

    if account_sid and auth_token and twilio_phone:
        try:
            client = Client(account_sid, auth_token)
            message = client.messages.create(
                body=f"Your CryptoTracker OTP is: {otp}. Valid for 10 minutes.",
                from_=twilio_phone,
                to=phone
            )
            return jsonify({'message': 'OTP sent successfully'})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        # Simulation
        print(f"==========================================")
        print(f" [API OTP SIMULATION] OTP for {phone}: {otp} ")
        print(f"==========================================")
        return jsonify({'message': 'OTP sent successfully (Simulated - Check Server Console)'})


@app.route('/api/verify-otp', methods=['POST'])
def api_verify_otp():
    """API Endpoint to verify OTP"""
    data = request.get_json()
    if not data or 'phone' not in data or 'otp' not in data:
        return jsonify({'message': 'Phone and OTP required'}), 400
        
    phone = data['phone']
    otp_input = data['otp']
    
    user = User.query.filter_by(phone=phone).first()
    
    if not user:
         return jsonify({'message': 'User not found'}), 404
         
    if user.otp_code == otp_input:
        # Check expiry
        if user.otp_expiry and user.otp_expiry < datetime.utcnow():
             return jsonify({'message': 'OTP expired'}), 400
             
        # Clear OTP after successful verify
        user.otp_code = None
        user.otp_expiry = None
        db.session.commit()
        
        return jsonify({'message': 'OTP verified successfully'})
    else:
        return jsonify({'message': 'Invalid OTP'}), 400


@app.route('/price-trend')
# @login_required <-- Removed for Guest Access
def price_trend():
    context = get_common_context()
    return render_template('price_trend.html', **context)


@app.route('/volatility')
# @login_required <-- Removed for Guest Access
def volatility():
    context = get_common_context()
    return render_template('volatility.html', **context)


@app.route('/forecasting')
@login_required
def forecasting():
    context = get_common_context()
    return render_template('forecasting.html', **context)


@app.route('/model/arima')
@login_required
def model_arima():
    context = get_common_context()
    return render_template('model_arima.html', **context)


@app.route('/model/lstm')
@login_required
def model_lstm():
    context = get_common_context()
    return render_template('model_lstm.html', **context)


@app.route('/model/prophet')
@login_required
def model_prophet():
    context = get_common_context()
    return render_template('model_prophet.html', **context)

@app.route('/sentiment')
# @login_required <-- Removed for Guest Access
def sentiment():
    context = get_common_context()
    return render_template('sentiment.html', **context)


@app.route('/correlation')
# @login_required <-- Removed for Guest Access
def correlation():
    context = get_common_context()
    return render_template('correlation.html', **context)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/admin')
@login_required
def admin_panel():
    if not current_user.is_admin:
        flash('Access denied. Admin rights required.')
        return redirect(url_for('dashboard'))
        
    cryptos = Crypto.query.all()
    # Ensure unique symbols and sort them
    symbols = sorted(list(set([c.symbol for c in cryptos])))
    
    users = User.query.all()  # Fetch all users
    
    # Fetch System Settings
    settings = SystemSettings.query.first()
    if not settings:
         # Fallback default if not yet created in DB
        settings = SystemSettings(refresh_rate=60, default_model='ARIMA')

    return render_template('admin.html', cryptos=cryptos, users=users, settings=settings)





@app.route('/admin/add', methods=['POST'])
@login_required
def add_crypto():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    symbol = request.form.get('symbol')
    name = request.form.get('name')
    
    if not symbol:
        flash('Symbol is required', 'error')
        return redirect(url_for('admin_panel'))
        
    # Check if exists
    if Crypto.query.filter_by(symbol=symbol).first():
        flash(f'{symbol} already exists', 'error')
    else:
        new_crypto = Crypto(symbol=symbol, name=name)
        db.session.add(new_crypto)
        db.session.commit()
        flash(f'Added {symbol}', 'success')
        
    return redirect(url_for('admin_panel'))

@app.route('/admin/data/clean', methods=['POST'])
@login_required
def clean_data():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    import glob
    from config import DATA_DIR
    
    try:
        # Get all CSV files in data directory
        files = glob.glob(os.path.join(DATA_DIR, '*.csv'))
        
        # Group by symbol
        # Filename format: SYMBOL_YYYYMMDD_HHMMSS.csv
        # Example: ADA_USD_20260218_150517.csv
        file_groups = {}
        
        for file_path in files:
            filename = os.path.basename(file_path)
            # Find the last underscore to separate timestamp from symbol
            # This is tricky because symbol can have underscores if we replaced hyphens
            # Strategy: Split by '_' and take parts until the date part
            parts = filename.split('_')
            
            # Simple heuristic: The last two parts are date and time+extension
            # e.g. ['ADA', 'USD', '20260218', '150517.csv']
            if len(parts) >= 3:
                # Reconstruct symbol
                symbol_parts = parts[:-2]
                symbol = "_".join(symbol_parts)
                
                if symbol not in file_groups:
                    file_groups[symbol] = []
                file_groups[symbol].append(file_path)
        
        deleted_count = 0
        preserved_count = 0
        
        for symbol, paths in file_groups.items():
            # Sort by filename (which includes timestamp) descending
            # Since timestamp format YYYYMMDD_HHMMSS sorts correctly lexically
            paths.sort(reverse=True)
            
            # Keep the first one (latest), delete the rest
            if len(paths) > 1:
                for old_file in paths[1:]:
                    try:
                        os.remove(old_file)
                        deleted_count += 1
                        print(f"Deleted old data file: {old_file}")
                    except Exception as e:
                        print(f"Error deleting {old_file}: {e}")
            
            if paths:
               preserved_count += 1

        return jsonify({
            'success': True, 
            'message': f'Cleanup complete! Deleted {deleted_count} duplicate files. Preserved {preserved_count} active datasets.'
        })
        
    except Exception as e:
        print(f"Data cleanup error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/admin/delete/crypto/bulk', methods=['POST'])
@login_required
def delete_crypto_bulk():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.get_json()
    ids = data.get('ids', [])
    deleted = 0
    for cid in ids:
        crypto = Crypto.query.get(int(cid))
        if crypto:
            db.session.delete(crypto)
            deleted += 1
    db.session.commit()
    return jsonify({'deleted': deleted, 'message': f'Deleted {deleted} asset(s)'})

@app.route('/admin/delete/<int:id>', methods=['POST'])
@login_required
def delete_crypto(id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    crypto = Crypto.query.get(id)
    if crypto:
        db.session.delete(crypto)
        db.session.commit()
        flash(f'Deleted {crypto.symbol}', 'success')
    else:
        flash('Cryptocurrency not found', 'error')
        
    return redirect(url_for('admin_panel'))


@app.route('/admin/delete_user/<int:id>', methods=['POST'])
@login_required
def delete_user(id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    user = User.query.get(id)
    if user:
        if user.id == current_user.id:
            flash('Cannot delete your own account.', 'error')
        else:
            db.session.delete(user)
            db.session.commit()
            flash(f'Deleted user {user.username}', 'success')
    else:
        flash('User not found', 'error')
        
    return redirect(url_for('admin_panel'))


@app.route('/admin/toggle_admin/<int:id>', methods=['POST'])
@login_required
def toggle_admin(id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    user = User.query.get(id)
    if user:
        if user.id == current_user.id:
            flash('Cannot change your own admin status.', 'error')
        else:
            user.is_admin = not user.is_admin
            db.session.commit()
            status = "Admin" if user.is_admin else "User"
            flash(f'Updated {user.username} to {status}', 'success')
    else:
        flash('User not found', 'error')
        
    return redirect(url_for('admin_panel'))


    return redirect(url_for('admin_panel'))


@app.route('/admin/add_user', methods=['POST'])
@login_required
def add_user():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    username = request.form.get('username')
    password = request.form.get('password')
    email = request.form.get('email') or None
    phone = request.form.get('phone') or None
    is_admin = request.form.get('is_admin') == 'on'
    
    if not username or not password:
        flash('Username and password are required', 'error')
        return redirect(url_for('admin_panel'))
        
    if User.query.filter_by(username=username).first():
        flash('Username already exists', 'error')
        return redirect(url_for('admin_panel'))
        
    try:
        new_user = User(username=username, email=email, phone=phone, is_admin=is_admin)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        flash(f'User {username} created successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating user: {str(e)}', 'error')
        
    return redirect(url_for('admin_panel'))


@app.route('/admin/edit_user/<int:id>', methods=['POST'])
@login_required
def edit_user(id):
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    user = User.query.get(id)
    if not user:
        flash('User not found', 'error')
        return redirect(url_for('admin_panel'))
        
    username = request.form.get('username')
    email = request.form.get('email') or None
    phone = request.form.get('phone') or None
    is_admin = request.form.get('is_admin') == 'on'
    password = request.form.get('password')
    
    # Validation
    if not username:
        flash('Username is required', 'error')
        return redirect(url_for('admin_panel'))
        
    # Check if username/email taken by others
    existing_user = User.query.filter(User.username == username, User.id != id).first()
    if existing_user:
        flash('Username already taken', 'error')
        return redirect(url_for('admin_panel'))
        
    try:
        user.username = username
        user.email = email
        user.phone = phone
        
        # Self-admin check: Prevent removing own admin status
        if user.id == current_user.id:
            if not is_admin:
                flash('Cannot remove your own admin status.', 'error')
                # Force true
                is_admin = True
        
        user.is_admin = is_admin
        
        if password:
            user.set_password(password)
            
        db.session.commit()
        flash(f'User {username} updated successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating user: {str(e)}', 'error')
        
    return redirect(url_for('admin_panel'))


@app.route('/admin/import_csv', methods=['POST'])
@login_required
def import_csv():

    # Helper to clean headers
    def clean_header(header):
        return header.strip().replace('\ufeff', '')

    if not current_user.is_admin:
        flash('Unauthorized action.', 'error')
        return redirect(request.referrer or url_for('dashboard'))

    if 'file' not in request.files:
        flash('No file part', 'error')
        return redirect(request.referrer or url_for('admin_panel'))
        
    file = request.files['file']
    if file.filename == '':
        flash('No selected file', 'error')
        return redirect(request.referrer or url_for('admin_panel'))

    if file and file.filename.endswith('.csv'):
        try:
            # properly handle UTF-8-SIG to strip BOM if present
            stream = io.StringIO(file.stream.read().decode("utf-8-sig"), newline=None)
            csv_input = csv.DictReader(stream)
            
            # Normalize headers (strip whitespace, handle lower/upper)
            if csv_input.fieldnames:
                csv_input.fieldnames = [clean_header(h) for h in csv_input.fieldnames]
            
            added_count = 0
            for row in csv_input:
                # Case-insensitive column lookup
                row_lower = {k.lower().strip(): v for k, v in row.items() if k}
                symbol = row_lower.get('symbol')
                name = row_lower.get('name')
                
                if symbol:
                    symbol = symbol.strip().upper()
                    if not Crypto.query.filter_by(symbol=symbol).first():
                        new_crypto = Crypto(symbol=symbol, name=name)
                        db.session.add(new_crypto)
                        added_count += 1
            
            db.session.commit()
            if added_count > 0:
                flash(f'Successfully imported {added_count} cryptocurrencies.', 'success')
            else:
                flash('No new cryptocurrencies found to import.', 'info')
                
        except UnicodeDecodeError:
            flash('Invalid file encoding. Please ensure the CSV is UTF-8 encoded.', 'error')
        except Exception as e:
            flash(f'Error processing CSV: {str(e)}', 'error')
            
    return redirect(request.referrer or url_for('admin_panel'))

@app.route('/admin/export_csv')
@login_required
def export_csv():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    cryptos = Crypto.query.all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write Header
    writer.writerow(['Symbol', 'Name', 'ID'])
    
    # Write Data
    for c in cryptos:
        writer.writerow([c.symbol, c.name, c.id])
        
    response = Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=cryptocurrencies.csv"}
    )
    
    return response


@app.route('/api/system_stats')
@login_required
def system_stats():
    """API to get system health stats"""
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    cpu_percent = psutil.cpu_percent(interval=None)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    return jsonify({
        'cpu': cpu_percent,
        'memory_percent': memory.percent,
        'memory_used': round(memory.used / (1024**3), 2), # GB
        'memory_total': round(memory.total / (1024**3), 2), # GB
        'disk_percent': disk.percent
    })


@app.route('/admin/backup_db')
@login_required
def backup_db():
    """Download database backup"""
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    db_path = os.path.join(app.root_path, 'instance', 'crypto.db')
    if not os.path.exists(db_path):
        # Fallback for older flask-sqlalchemy versions or different config
        db_path = os.path.join(app.root_path, 'crypto.db')
        
    if os.path.exists(db_path):
        return send_file(db_path, as_attachment=True, download_name='backup_crypto.db')
    else:
        # Try to find where it is
        flash('Database file not found.', 'error')
        return redirect(url_for('admin_panel'))


@app.route('/admin/app_logs')
@login_required
def app_logs():
    """Get last 100 lines of logs"""
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
        
    log_file = 'app.log' # Assuming logging is set up to file
    if not os.path.exists(log_file):
        return jsonify({'logs': ['No log file found.']})
        
    try:
        with open(log_file, 'r') as f:
            lines = f.readlines()
            return jsonify({'logs': lines[-100:]}) # Last 100 lines
    except Exception as e:
        return jsonify({'logs': [f'Error reading logs: {str(e)}']})


@app.route('/admin/settings/update', methods=['POST'])
@login_required
def update_settings():
    """Update System Settings"""
    if not current_user.is_admin:
        flash('Unauthorized action.', 'error')
        return redirect(url_for('dashboard'))
        
    settings = SystemSettings.query.first()
    if not settings:
        settings = SystemSettings()
        db.session.add(settings)
        
    try:
        # Data Source
        if request.form.get('coingecko_api_key') is not None:
             settings.coingecko_api_key = request.form.get('coingecko_api_key')
        
        if request.form.get('news_api_key') is not None:
             settings.news_api_key = request.form.get('news_api_key')

        # Twilio Config
        if request.form.get('twilio_account_sid') is not None:
             settings.twilio_account_sid = request.form.get('twilio_account_sid')
        if request.form.get('twilio_auth_token') is not None:
             settings.twilio_auth_token = request.form.get('twilio_auth_token')
        if request.form.get('twilio_phone_number') is not None:
             settings.twilio_phone_number = request.form.get('twilio_phone_number')

        # Model Config
        if request.form.get('default_model'):
            settings.default_model = request.form.get('default_model')
            
        # Toggles
        # Checkboxes only send value if checked. We need to handle 'unchecked' case if the form was submitted.
        # Strategy: If a hidden field 'settings_form' is present, we assume all checkboxes absent = False
        
        if request.form.get('form_type') == 'global_config':
            settings.maintenance_mode = request.form.get('maintenance_mode') == 'on'
            settings.enable_2fa = request.form.get('enable_2fa') == 'on'
            
        db.session.commit()
        flash('Settings updated successfully.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating settings: {str(e)}', 'error')
        
    return redirect(url_for('admin_panel'))

# API Routes remain mostly the same



@app.route('/api/realtime/<symbol>')
def get_realtime(symbol):
    """API endpoint for real-time data"""
    collector = CryptoDataCollector(symbol)
    data = collector.get_realtime_data()
    return jsonify(data)


@app.route('/api/historical/<symbol>')
def get_historical(symbol):
    """API endpoint for historical data with chart"""
    period = request.args.get('period', '1y')
    interval = request.args.get('interval', '1d')
    chart_type = request.args.get('chart_type', 'candlestick')
    
    # Smart Interval Selection: Use granular data for short periods
    # If user asks for 1d or 5d with a 1d interval, they get almost no points.
    # Force smaller intervals for better charts.
    if period == '1d' and interval == '1d':
        interval = '15m'
    elif period == '5d' and interval == '1d':
        interval = '60m'

    collector = CryptoDataCollector(symbol)
    df = collector.get_historical_data(period=period, interval=interval)
    
    if df.empty:
        # Try fallback for short periods if they failed
        if period in ['1d', '5d']:
             print(f"Fallback fetch for {symbol} ({period}/{interval} failed)")
             df = collector.get_historical_data(period=period, interval='30m')
             
        if df.empty:
            return jsonify({"error": f"No data available for {symbol} in the selected period ({period})."}), 404
    
    # Create chart
    if chart_type == 'candlestick':
        chart_json = create_candlestick_chart(df, symbol)
    else:
        chart_json = create_line_chart(df, symbol)
    
    # Calculate statistics
    stats = collector.calculate_statistics(df)
    
    return jsonify({
        "chart": chart_json,
        "stats": stats,
        "data_count": len(df)
    })


@app.route('/api/download/<symbol>')
def download_data(symbol):
    """Download historical data as CSV - streams directly to browser"""
    period = request.args.get('period', '1y')
    interval = request.args.get('interval', '1d')

    collector = CryptoDataCollector(symbol)
    df = collector.get_historical_data(period=period, interval=interval)

    if df.empty:
        return jsonify({"error": "No data available"}), 404

    # Build CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow(['Date', 'Open', 'High', 'Low', 'Close', 'Volume'])

    # Write rows
    for idx, row in df.iterrows():
        date_str = idx.strftime('%Y-%m-%d') if hasattr(idx, 'strftime') else str(idx)
        writer.writerow([
            date_str,
            round(row.get('Open', 0), 4),
            round(row.get('High', 0), 4),
            round(row.get('Low', 0), 4),
            round(row.get('Close', 0), 4),
            int(row.get('Volume', 0))
        ])

    output.seek(0)
    filename = f"{symbol}_{period}.csv"

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename="{filename}"',
            'Content-Type': 'text/csv; charset=utf-8'
        }
    )


@app.route('/api/download-all')
def download_all_data():
    """Download historical data for ALL tracked cryptocurrencies as a single CSV"""
    period = request.args.get('period', '1y')
    interval = request.args.get('interval', '1d')

    # Get all tracked symbols from DB
    cryptos = Crypto.query.all()
    symbols = sorted(list(set([c.symbol for c in cryptos])))

    if not symbols:
        return jsonify({"error": "No cryptocurrencies tracked"}), 404

    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow(['Symbol', 'Date', 'Open', 'High', 'Low', 'Close', 'Volume'])

    for symbol in symbols:
        try:
            collector = CryptoDataCollector(symbol)
            df = collector.get_historical_data(period=period, interval=interval)
            if df.empty:
                continue
            for idx, row in df.iterrows():
                date_str = idx.strftime('%Y-%m-%d') if hasattr(idx, 'strftime') else str(idx)
                writer.writerow([
                    symbol,
                    date_str,
                    round(row.get('Open', 0), 4),
                    round(row.get('High', 0), 4),
                    round(row.get('Low', 0), 4),
                    round(row.get('Close', 0), 4),
                    int(row.get('Volume', 0))
                ])
        except Exception as e:
            # Skip symbols that fail, continue with others
            print(f"Skipping {symbol}: {e}")
            continue

    output.seek(0)
    filename = f"all_crypto_{period}.csv"

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename="{filename}"',
            'Content-Type': 'text/csv; charset=utf-8'
        }
    )


@app.route('/api/predict/<symbol>')
def predict_price(symbol):
    """Prediction endpoint with simulated AI models (ARIMA, LSTM, Prophet)"""
    try:
        model_name = request.args.get('model', 'ARIMA')
        collector = CryptoDataCollector(symbol)
        # Get enough data for calculation
        df = collector.get_historical_data(period='1mo', interval='1d')
        
        if df.empty or len(df) < 5:
            return jsonify({"error": "Not enough data for prediction"})
            
        last_price = df['Close'].iloc[-1]
        
        # Calculate recent trend (last 5 days) for base direction
        recent_change = (df['Close'].iloc[-1] - df['Close'].iloc[-5]) / 5
        
        predictions = []
        import datetime
        import random
        import math
        
        last_date = df['Datetime'].iloc[-1]
        if isinstance(last_date, str):
            last_date = datetime.datetime.strptime(last_date, '%Y-%m-%d %H:%M:%S')
            
        current_price = last_price

        # Calculate volatility for scaling noise
        price_std = df['Close'].std()
        price_range = df['Close'].max() - df['Close'].min()

        # Calculate short and long trend
        short_trend = (df['Close'].iloc[-1] - df['Close'].iloc[-3]) / 3   # 3-day trend
        long_trend  = (df['Close'].iloc[-1] - df['Close'].iloc[-10]) / 10  # 10-day trend

        predictions = []

        if model_name == 'ARIMA':
            # ARIMA: Conservative linear extrapolation that dampens toward mean
            # Uses the short trend but decays it over time (mean-reverting)
            mean_price = df['Close'].mean()
            for i in range(1, 8):
                next_date = last_date + datetime.timedelta(days=i)
                # Trend decays by 15% each day (mean-reverting)
                decay = (0.85 ** i)
                trend_component = short_trend * decay
                # Small, tight noise (ARIMA is conservative)
                noise = random.gauss(0, price_std * 0.003)
                # Slight pull toward mean
                mean_pull = (mean_price - current_price) * 0.02
                current_price = current_price + trend_component + noise + mean_pull
                predictions.append({
                    'date': next_date.strftime('%Y-%m-%d'),
                    'price': round(max(current_price, 0.0001), 4)
                })

        elif model_name == 'LSTM':
            # LSTM: Aggressive momentum-based with large oscillations
            # Simulates a neural net that over-amplifies patterns
            momentum = short_trend * 2.5  # Amplified momentum
            for i in range(1, 8):
                next_date = last_date + datetime.timedelta(days=i)
                # Momentum decays slowly, large noise
                momentum = momentum * 0.88
                # Large oscillation pattern (neural net over-fitting simulation)
                oscillation = math.sin(i * 1.2) * price_std * 0.08
                # Larger noise than ARIMA
                noise = random.gauss(0, price_std * 0.012)
                current_price = current_price + momentum + oscillation + noise
                predictions.append({
                    'date': next_date.strftime('%Y-%m-%d'),
                    'price': round(max(current_price, 0.0001), 4)
                })

        else:  # Prophet
            # Prophet: Seasonal decomposition with weekly cycle + trend
            # Strong weekly seasonality (weekends dip, mid-week peak)
            weekly_pattern = [0.004, 0.007, 0.010, 0.006, 0.002, -0.012, -0.015]
            for i in range(1, 8):
                next_date = last_date + datetime.timedelta(days=i)
                day_of_week = next_date.weekday()  # 0=Mon, 6=Sun
                # Strong seasonal component
                seasonal = current_price * weekly_pattern[day_of_week]
                # Long-term trend component
                trend = long_trend * 0.6
                # Medium noise
                noise = random.gauss(0, price_std * 0.005)
                current_price = current_price + trend + seasonal + noise
                predictions.append({
                    'date': next_date.strftime('%Y-%m-%d'),
                    'price': round(max(current_price, 0.0001), 4)
                })

        return jsonify({
            "symbol": symbol,
            "model": model_name,
            "predictions": predictions
        })
    except Exception as e:
        return jsonify({"error": str(e)})



@app.route('/api/volatility/<symbol>')
def get_volatility(symbol):
    """API endpoint for detailed volatility data"""
    period = request.args.get('period', '1y')
    window = int(request.args.get('window', 30))
    
    collector = CryptoDataCollector(symbol)
    data = collector.get_volatility_data(period=period, window=window)
    return jsonify(data)


@app.route('/api/correlation')
def get_correlation():
    """API endpoint for correlation matrix"""
    period = request.args.get('period', '1y')
    
    # Get all symbols from DB
    cryptos = Crypto.query.all()
    symbols = [c.symbol for c in cryptos]
    if not symbols:
        symbols = CRYPTO_SYMBOLS
        
    data = calculate_correlation_matrix(symbols, period=period)
    return jsonify(data)


@app.route('/api/sentiment/<symbol>')
def get_sentiment(symbol):
    """API endpoint for sentiment analysis data"""
    # In a real app, this would fetch from NewsAPI or social media APIs
    # Here we simulate dynamic data based on the symbol and time
    
    import random
    import math
    from datetime import datetime
    
    # Deterministic randomness based on minute to keep it stable for a minute
    seed = int(datetime.now().timestamp() / 60)
    random.seed(seed + sum(ord(c) for c in symbol))
    
    # Simulate Fear & Greed (0-100)
    # Bitcoin usually drives the market sentiment
    base_fgi = 65 
    fgi_value = int(base_fgi + random.randint(-15, 15))
    fgi_value = max(0, min(100, fgi_value))
    
    # Simulate Social Volume (Last 7 days)
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    today_idx = datetime.now().weekday()
    # Rotate days so today is last
    rotated_days = days[today_idx+1:] + days[:today_idx+1]
    
    social_volume = []
    for _ in range(7):
        vol = random.randint(800, 3000)
        social_volume.append(vol)
        
    # Simulate Sources
    sources = [
        {"name": "X (Twitter)", "score": "Bullish", "value": random.randint(55, 85), "trend": f"Trending #{symbol}"},
        {"name": "Reddit", "score": "Neutral", "value": random.randint(40, 60), "trend": "Mixed Discussions"},
        {"name": "News Outlets", "score": "Positive", "value": random.randint(60, 90), "trend": "ETF/Regulatory News"}
    ]
    
    return jsonify({
        "symbol": symbol,
        "fgi": {
            "value": fgi_value,
            "label": "Extreme Greed" if fgi_value > 75 else "Greed" if fgi_value > 55 else "Neutral" if fgi_value > 45 else "Fear" if fgi_value > 25 else "Extreme Fear"
        },
        "social": {
            "labels": rotated_days,
            "data": social_volume
        },
        "sources": sources
    })


# Register enhanced admin routes
try:
    from admin_routes import register_enhanced_admin_routes
    register_enhanced_admin_routes(app)
except ImportError:
    print("⚠️  admin_routes.py not found - enhanced admin features disabled")

if __name__ == '__main__':
    # Determine if we should init the DB
    should_init = False
    
    if len(sys.argv) > 1 and sys.argv[1] == 'init-db':
        should_init = True
    else:
        # Flask-SQLAlchemy 3.0+ creates DB in 'instance' folder by default
        instance_db_path = os.path.join(app.instance_path, 'crypto.db')
        root_db_path = 'crypto.db'
        
        if not os.path.exists(instance_db_path) and not os.path.exists(root_db_path):
            print("\n[?] Database not found, initializing fresh database...")
            should_init = True

    if should_init:
        init_db()
            
    print("\n" + "*" + "=" * 58 + "*")
    print("      CRYPTOCURRENCY DATA DASHBOARD IS STARTING       ")
    print("=" * 60)
    print(f"\n[!] ACCESS THE DASHBOARD AT:")
    print(f"   >> http://localhost:{FLASK_PORT}")
    print(f"   >> http://127.0.0.1:{FLASK_PORT}")
    print("\n[i] NOTE: Keep this terminal window open while using the app.")
    print("=" * 60 + "\n")
    
    try:
        app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
    except OSError as e:
        if e.errno == 98 or e.errno == 10048: # Address already in use
            print(f"\n❌ ERROR: Port {FLASK_PORT} is already in use.")
            print(f"   Please close any other instances of the app or change the FLASK_PORT in config.py.")
        else:
            print(f"\n❌ CRITICAL ERROR: {e}")
