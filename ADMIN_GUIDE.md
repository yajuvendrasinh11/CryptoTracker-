"""
Quick Start Guide for Enhanced Admin Panel
============================================

## Step 1: Run Database Migration

First, you need to update the database schema with all the new tables:

```bash
python migrate_db.py
```

This will create:
- User roles and activity tracking
- Data source management tables
- Model performance metrics
- API error logging
- Backup schedules
- System logs

## Step 2: Start the Application

```bash
python app.py
```

## Step 3: Login as Admin

- Username: `admin`
- Password: `admin123`

## Step 4: Explore New Features

### 🔐 User Management Tab
- **User Roles**: Assign roles (User, Analyst, Researcher, Trader, Admin)
- **Block/Unblock**: Control user access
- **Activity Monitoring**: View user actions and login history
- **Approval Queue**: Approve pending user registrations

### 📊 Data & Models Tab
- **Data Sources**: Manage API connections (CoinGecko, Binance, Yahoo Finance)
- **Model Performance**: Compare ARIMA, LSTM, Prophet accuracy metrics
- **Model Controls**: Enable/disable models, trigger retraining
- **Preprocessing**: Configure missing value handling, outlier detection, normalization

### 🖥️ System Health Tab
- **Real-time Monitoring**: CPU, RAM, Disk usage
- **System Logs**: Filter by level (INFO, WARNING, ERROR, CRITICAL)
- **API Errors**: Monitor data source failures
- **Alerts**: View critical system alerts

### ⚙️ Settings Tab
- **API Keys**: Configure CoinGecko, Binance, News API keys
- **Model Settings**: Select default model, preprocessing strategies
- **Security**: Enable 2FA, maintenance mode
- **Backup Schedule**: Configure automatic database backups

## New API Endpoints

### User Management
- `POST /admin/user/block/<id>` - Block/unblock user
- `POST /admin/user/approve/<id>` - Approve pending user
- `POST /admin/user/role/<id>` - Change user role
- `GET /admin/user/activity/<id>` - View user activity

### Data Sources
- `GET /admin/data-source/list` - List all data sources
- `POST /admin/data-source/add` - Add new data source
- `POST /admin/data-source/toggle/<id>` - Enable/disable source
- `GET /admin/data-source/errors` - View API errors

### Model Management
- `GET /admin/model/performance` - Get model metrics
- `GET /admin/model/config` - List model configurations
- `POST /admin/model/toggle/<name>` - Enable/disable model
- `POST /admin/model/retrain` - Trigger model retraining

### System Monitoring
- `GET /admin/system/logs` - Get system logs (with filtering)
- `GET /admin/system/alerts` - Get critical alerts

### Backup Management
- `POST /admin/backup/schedule` - Configure backup schedule
- `GET /admin/backup/status` - Get backup status

## Database Schema Changes

### Enhanced User Model
```python
role = 'user'  # user, analyst, researcher, trader, admin
is_blocked = False
is_approved = True
last_activity = datetime.utcnow()
created_at = datetime.utcnow()
```

### New Models
- **UserActivity**: Track all user actions
- **DataSource**: Manage external APIs
- **APIError**: Log API failures
- **ModelPerformance**: Track model accuracy
- **ModelConfig**: Store hyperparameters
- **BackupSchedule**: Automated backups
- **SystemLog**: System-wide logging

## Next Steps

1. **Run Migration**: `python migrate_db.py`
2. **Test Features**: Login and explore each tab
3. **Configure APIs**: Add your API keys in Settings
4. **Set Up Backups**: Configure backup schedule
5. **Monitor System**: Check system health and logs

## Troubleshooting

**Migration fails?**
- Backup your current database first
- Check for conflicting column names
- Review error messages

**Routes not working?**
- Ensure `admin_routes.py` is in the same directory as `app.py`
- Check console for import errors
- Restart the Flask application

**UI not showing new features?**
- Clear browser cache
- Check browser console for JavaScript errors
- Ensure you're logged in as admin

## Security Notes

⚠️ **Important**: Change the default admin password immediately!
⚠️ **Production**: Update the SECRET_KEY in app.py
⚠️ **API Keys**: Never commit API keys to version control
