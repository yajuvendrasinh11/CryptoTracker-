"""
Enhanced Admin Routes for Comprehensive Admin Panel
This module contains all new admin functionality routes
"""

from flask import jsonify, request, flash, redirect, url_for
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime, timedelta
import json

from models import (db, User, UserActivity, DataSource, APIError, 
                   ModelPerformance, ModelConfig, BackupSchedule, SystemLog, Crypto)

def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash('Access denied. Admin rights required.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def log_user_activity(action, details=None):
    """Helper to log user activity"""
    try:
        activity = UserActivity(
            user_id=current_user.id,
            action=action,
            details=details,
            ip_address=request.remote_addr
        )
        db.session.add(activity)
        db.session.commit()
    except:
        pass  # Don't fail if logging fails

# ==================== USER MANAGEMENT ROUTES ====================

def setup_user_management_routes(app):
    """Setup enhanced user management routes"""
    
    @app.route('/admin/user/block/<int:id>', methods=['POST'])
    @admin_required
    def block_user(id):
        """Block or unblock a user"""
        user = User.query.get(id)
        if not user:
            flash('User not found', 'error')
            return redirect(url_for('admin_panel'))
        
        if user.id == current_user.id:
            flash('Cannot block yourself', 'error')
            return redirect(url_for('admin_panel'))
        
        user.is_blocked = not user.is_blocked
        status = "blocked" if user.is_blocked else "unblocked"
        
        log_user_activity(f'User {status}', f'User {user.username} was {status}')
        
        db.session.commit()
        flash(f'User {user.username} has been {status}', 'success')
        return redirect(url_for('admin_panel'))
    
    @app.route('/admin/user/approve/<int:id>', methods=['POST'])
    @admin_required
    def approve_user(id):
        """Approve a pending user"""
        user = User.query.get(id)
        if not user:
            flash('User not found', 'error')
            return redirect(url_for('admin_panel'))
        
        user.is_approved = True
        log_user_activity('User approved', f'User {user.username} was approved')
        
        db.session.commit()
        flash(f'User {user.username} has been approved', 'success')
        return redirect(url_for('admin_panel'))
    
    @app.route('/admin/user/role/<int:id>', methods=['POST'])
    @admin_required
    def change_user_role(id):
        """Change user role"""
        user = User.query.get(id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        role = request.form.get('role')
        if role not in ['user', 'analyst', 'researcher', 'trader', 'admin']:
            return jsonify({'error': 'Invalid role'}), 400
        
        user.role = role
        if role == 'admin':
            user.is_admin = True
        
        log_user_activity('Role changed', f'User {user.username} role changed to {role}')
        
        db.session.commit()
        flash(f'User {user.username} role changed to {role}', 'success')
        return redirect(url_for('admin_panel'))
    
    @app.route('/admin/user/activity/<int:id>')
    @admin_required
    def user_activity(id):
        """Get user activity log"""
        user = User.query.get(id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        activities = UserActivity.query.filter_by(user_id=id).order_by(
            UserActivity.timestamp.desc()
        ).limit(50).all()
        
        return jsonify({
            'user': user.username,
            'activities': [{
                'action': a.action,
                'details': a.details,
                'timestamp': a.timestamp.isoformat(),
                'ip_address': a.ip_address
            } for a in activities]
        })

# ==================== DATA SOURCE MANAGEMENT ROUTES ====================

def setup_data_source_routes(app):
    """Setup data source management routes"""
    
    @app.route('/admin/data-source/list')
    @admin_required
    def list_data_sources():
        """List all data sources"""
        sources = DataSource.query.all()
        return jsonify({
            'sources': [{
                'id': s.id,
                'name': s.name,
                'api_type': s.api_type,
                'is_active': s.is_active,
                'last_update': s.last_update.isoformat() if s.last_update else None,
                'update_frequency': s.update_frequency
            } for s in sources]
        })
    
    @app.route('/admin/data-source/add', methods=['POST'])
    @admin_required
    def add_data_source():
        """Add new data source"""
        name = request.form.get('name')
        api_type = request.form.get('api_type')
        api_key = request.form.get('api_key')
        api_secret = request.form.get('api_secret')
        update_frequency = int(request.form.get('update_frequency', 3600))
        
        if not name or not api_type:
            flash('Name and API type are required', 'error')
            return redirect(url_for('admin_panel'))
        
        source = DataSource(
            name=name,
            api_type=api_type,
            api_key=api_key,
            api_secret=api_secret,
            update_frequency=update_frequency
        )
        
        db.session.add(source)
        log_user_activity('Data source added', f'Added {name} ({api_type})')
        db.session.commit()
        
        flash(f'Data source {name} added successfully', 'success')
        return redirect(url_for('admin_panel'))
    
    @app.route('/admin/data-source/toggle/<int:id>', methods=['POST'])
    @admin_required
    def toggle_data_source(id):
        """Enable/disable data source"""
        source = DataSource.query.get(id)
        if not source:
            flash('Data source not found', 'error')
            return redirect(url_for('admin_panel'))
        
        source.is_active = not source.is_active
        status = "enabled" if source.is_active else "disabled"
        
        log_user_activity('Data source toggled', f'{source.name} {status}')
        db.session.commit()
        
        flash(f'Data source {source.name} {status}', 'success')
        return redirect(url_for('admin_panel'))
    
    @app.route('/admin/data-source/errors')
    @admin_required
    def data_source_errors():
        """Get recent API errors"""
        errors = APIError.query.order_by(APIError.timestamp.desc()).limit(100).all()
        return jsonify({
            'errors': [{
                'id': e.id,
                'source': e.data_source.name if e.data_source else 'Unknown',
                'error_type': e.error_type,
                'message': e.error_message,
                'endpoint': e.endpoint,
                'timestamp': e.timestamp.isoformat()
            } for e in errors]
        })

# ==================== MODEL MANAGEMENT ROUTES ====================

def setup_model_management_routes(app):
    """Setup model management routes"""
    
    @app.route('/admin/model/performance')
    @admin_required
    def model_performance():
        """Get model performance metrics"""
        # Get latest performance for each model
        models = ['ARIMA', 'LSTM', 'Prophet']
        performance_data = []
        
        for model_name in models:
            latest = ModelPerformance.query.filter_by(model_name=model_name).order_by(
                ModelPerformance.timestamp.desc()
            ).first()
            
            if latest:
                performance_data.append({
                    'model': model_name,
                    'symbol': latest.symbol,
                    'rmse': latest.rmse,
                    'mae': latest.mae,
                    'mape': latest.mape,
                    'r2_score': latest.r2_score,
                    'training_time': latest.training_time,
                    'timestamp': latest.timestamp.isoformat()
                })
        
        return jsonify({'performance': performance_data})
    
    @app.route('/admin/model/list')
    @admin_required
    def api_model_config_list():
        """Get all model configurations"""
        configs = ModelConfig.query.all()
        return jsonify({
            'models': [{
                'name': c.model_name,
                'model_type': c.model_type or 'ARIMA',
                'is_enabled': c.is_enabled,
                'status': 'Active' if c.is_enabled else 'Disabled',
                'hyperparameters': json.loads(c.hyperparameters) if c.hyperparameters else {},
                'last_trained': c.last_trained.isoformat() if c.last_trained else None,
                'version': c.version
            } for c in configs]
        })
    
    @app.route('/admin/model/add', methods=['POST'])
    @admin_required
    def add_model():
        """Add a new model configuration"""
        model_name = request.form.get('model_name')
        model_type = request.form.get('model_type') # e.g. ARIMA, LSTM
        hyperparameters = request.form.get('hyperparameters', '{}')
        
        if not model_name or not model_type:
            flash('Model Name and Type are required', 'error')
            return redirect(url_for('admin_panel'))
            
        # Check if model with same name exists
        existing = ModelConfig.query.filter_by(model_name=model_name).first()
        if existing:
            flash(f'Model "{model_name}" already exists', 'error')
            return redirect(url_for('admin_panel'))

        try:
            # Validate JSON
            json.loads(hyperparameters)
        except ValueError:
            flash('Invalid JSON for hyperparameters', 'error')
            return redirect(url_for('admin_panel'))

        new_model = ModelConfig(
            model_name=model_name,
            is_enabled=True,
            hyperparameters=hyperparameters,
            version=1
        )
        
        db.session.add(new_model)
        log_user_activity('Model added', f'Added {model_name} ({model_type})')
        db.session.commit()
        
        flash(f'Model {model_name} added successfully', 'success')
        return redirect(url_for('admin_panel'))

    @app.route('/admin/model/toggle/<string:model_name>', methods=['POST'])
    @admin_required
    def toggle_model(model_name):
        """Enable/disable a model"""
        config = ModelConfig.query.filter_by(model_name=model_name).first()
        if not config:
            flash('Model not found', 'error')
            return redirect(url_for('admin_panel'))
        
        config.is_enabled = not config.is_enabled
        status = "enabled" if config.is_enabled else "disabled"
        
        log_user_activity('Model toggled', f'{model_name} {status}')
        db.session.commit()
        
        flash(f'Model {model_name} {status}', 'success')
        return redirect(url_for('admin_panel'))
    
    @app.route('/admin/model/retrain', methods=['POST'])
    @admin_required
    def retrain_model():
        """Trigger model retraining (placeholder)"""
        model_name = request.form.get('model_name')
        symbol = request.form.get('symbol')
        
        # This would trigger actual retraining in production
        # For now, just log the action
        log_user_activity('Model retrain requested', f'{model_name} for {symbol}')
        
        flash(f'Retraining {model_name} for {symbol} has been queued', 'info')
        return redirect(url_for('admin_panel'))

# ==================== SYSTEM MONITORING ROUTES ====================

def setup_system_monitoring_routes(app):
    """Setup system monitoring routes"""
    
    @app.route('/admin/system/logs')
    @admin_required
    def api_system_logs():
        """Get system logs with filtering"""
        level = request.args.get('level')
        category = request.args.get('category')
        limit = int(request.args.get('limit', 100))
        
        query = SystemLog.query
        
        if level:
            query = query.filter_by(level=level)
        if category:
            query = query.filter_by(category=category)
        
        logs = query.order_by(SystemLog.timestamp.desc()).limit(limit).all()
        
        # Format logs as a single string for the frontend log box
        log_text = "\n".join([
            f"[{log.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] [{log.level}] [{log.category}] {log.message}"
            for log in logs
        ])
        
        return jsonify({
            'logs': log_text if log_text else "No system logs available.",
            'list': [{
                'id': log.id,
                'level': log.level,
                'category': log.category,
                'message': log.message,
                'details': log.details,
                'timestamp': log.timestamp.isoformat()
            } for log in logs]
        })

    @app.route('/admin/system/stats')
    @admin_required
    def api_system_stats():
        """Get real-time system performance metrics"""
        import psutil
        import shutil
        import os
        try:
            # Using a small interval to get a real reading even on first request
            cpu = psutil.cpu_percent(interval=0.1)
            ram = psutil.virtual_memory().percent
            
            # Using shutil for disk usage as it's more reliable on Windows in this environment
            total, used, free = shutil.disk_usage(os.getcwd())
            disk = (used / total) * 100
            
            return jsonify({
                'cpu_percent': cpu,
                'ram_percent': ram,
                'disk_percent': round(disk, 1),
                'timestamp': datetime.utcnow().isoformat()
            })
        except Exception as e:
            return jsonify({
                'error': str(e),
                'cpu_percent': 0,
                'ram_percent': 0,
                'disk_percent': 0
            })
    
    @app.route('/admin/system/alerts')
    @admin_required
    def system_alerts():
        """Get system alerts (errors and warnings)"""
        recent_errors = SystemLog.query.filter(
            SystemLog.level.in_(['ERROR', 'CRITICAL'])
        ).order_by(SystemLog.timestamp.desc()).limit(20).all()
        
        return jsonify({
            'alerts': [{
                'level': log.level,
                'category': log.category,
                'message': log.message,
                'timestamp': log.timestamp.isoformat()
            } for log in recent_errors]
        })

# ==================== BACKUP MANAGEMENT ROUTES ====================

def setup_backup_routes(app):
    """Setup backup management routes"""
    
    @app.route('/admin/backup/schedule', methods=['POST'])
    @admin_required
    def configure_backup_schedule():
        """Configure backup schedule"""
        frequency = request.form.get('frequency', 'daily')
        retention_days = int(request.form.get('retention_days', 30))
        
        schedule = BackupSchedule.query.first()
        if not schedule:
            schedule = BackupSchedule()
            db.session.add(schedule)
        
        schedule.frequency = frequency
        schedule.retention_days = retention_days
        schedule.is_active = True
        
        # Calculate next backup time
        if frequency == 'daily':
            schedule.next_backup = datetime.utcnow() + timedelta(days=1)
        elif frequency == 'weekly':
            schedule.next_backup = datetime.utcnow() + timedelta(weeks=1)
        elif frequency == 'monthly':
            schedule.next_backup = datetime.utcnow() + timedelta(days=30)
        
        log_user_activity('Backup schedule configured', f'{frequency}, {retention_days} days retention')
        db.session.commit()
        
        flash(f'Backup schedule set to {frequency} with {retention_days} days retention', 'success')
        return redirect(url_for('admin_panel'))
    
    @app.route('/admin/backup/status')
    @admin_required
    def backup_status():
        """Get backup status"""
        schedule = BackupSchedule.query.first()
        if not schedule:
            return jsonify({'status': 'No schedule configured'})
        
        return jsonify({
            'frequency': schedule.frequency,
            'last_backup': schedule.last_backup.isoformat() if schedule.last_backup else None,
            'next_backup': schedule.next_backup.isoformat() if schedule.next_backup else None,
            'is_active': schedule.is_active,
            'retention_days': schedule.retention_days
        })

# Main function to register all routes
def register_enhanced_admin_routes(app):
    """Register all enhanced admin routes"""
    setup_user_management_routes(app)
    setup_data_source_routes(app)
    setup_model_management_routes(app)
    setup_system_monitoring_routes(app)
    setup_backup_routes(app)
    print("Enhanced admin routes registered successfully")
