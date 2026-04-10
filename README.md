# 🚀 CryptoTracker: Premium Market Intelligence & AI Forecasting

![CryptoTracker Logo](https://img.shields.io/badge/Crypto-Tracker-00f5a0?style=for-the-badge&logo=bitcoin&logoColor=white)
![Version](https://img.shields.io/badge/Version-2.0.0-blue?style=for-the-badge)
![UI](https://img.shields.io/badge/UI-Astra%20Glass%20Design-purple?style=for-the-badge)

**CryptoTracker** is a high-performance, professional-grade cryptocurrency analytics dashboard. It combines real-time market data, advanced historical trend analysis, and AI-driven forecasting to provide actionable insights for traders and investors.

---

## ✨ Key Features

### 📊 Professional Market Dashboard
- **Glassmorphism UI**: A premium, dark-themed aesthetic with vibrant green and blue accents.
- **Dynamic Charting**: High-fidelity Candlestick and Line charts powered by Plotly, supporting multiple timeframes (1D, 1M, 1Y, etc.).
- **Smart Period Sync**: All dashboard metrics—including Market Insights, Historical Highs/Lows, and Price Change percentages—synchronize instantly with your selected time period.
- **Indraday Granularity**: Intelligent fallback logic automatically switches to 15-minute or 1-hour intervals for short-term views.

### 🧠 AI Forecasting & Analytics
- **Multi-Model Intelligence**: Integrated with **ARIMA**, **LSTM**, and **Prophet** models for price prediction.
- **7-Day Forecasts**: Direct chart overlays showing predicted price movements for the upcoming week.
- **Volatility Risk Analysis**: Real-time volatility calculations and risk scoring to help navigate market swings.

### 🛡️ Admin Command Center
- **System Monitoring**: Real-time gauges for CPU, RAM, and Disk usage (using OS-agnostic implementations).
- **AI Model Registry**: Centralized panel to manage, enable/disable, and monitor the performance of forecasting models.
- **Data Source Management**: Real-time status tracking for API providers like Yahoo Finance, CoinGecko, and Binance.

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.x, Flask |
| **Frontend** | Vanilla JavaScript (ES6+), HTML5, CSS3 (Custom Design System) |
| **Database** | SQLite3 (Persistent storage with migrations) |
| **Data Engine** | Pandas, yfinance, NumPy |
| **Visualization** | Plotly.js |
| **Security** | Flask-Login, Werkzeug Security (Encryption), Twilio (Optional OTP) |

---

## 🚀 Quick Start

### 1. Prerequisites
Ensure you have Python 3.8+ installed.

### 2. Installation
```bash
# Clone the repository
git clone https://github.com/your-repo/crypto-tracker.git
cd crypto_data_collector

# Install dependencies
pip install -r requirements.txt
```

### 3. Database Setup
Initialize the database with seed data (AI models, data sources, etc.):
```bash
python app.py init-db
```

### 4. Launch
```bash
python app.py
```
Visit `http://127.0.0.1:5000` in your browser.

---

## 🎨 Design Philosophy: Astra Glass
The UI follows the **Astra Glass** design system, focusing on:
- **Depth**: Using subtle blurs and layer transparency.
- **Vibrancy**: High-contrast accent colors (`#00f5a0` for growth, `#ef4444` for decline).
- **Interactivity**: Smooth hover effects and pulsing loading indicators for immediate user feedback.

---

## 📁 Project Structure
- `/templates`: Premium HTML5 templates with glassmorphism styling.
- `/static`: Custom CSS and core interaction logic.
- `data_collector.py`: The brain of the data retrieval and statistical engine.
- `app.py`: Main Flask entry point and API route handlers.
- `admin_routes.py`: Logic for the Admin Command Center.

---

## 📄 License
Released under the MIT License. Built with ❤️ for the crypto community.

---

*“Precise data. Powerful models. Premium experience.”*
