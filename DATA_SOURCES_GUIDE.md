# Admin Guide: Data & Models

The **Data Sources** tab is the control center for all external data ingestion in CryptoTracker. This is where you configure *where* data comes from and *what* data is collected.

## 1. API Connectors
This section manages the connections to external cryptocurrency data providers.

- **Purpose**: To authenticate and enable data fetching from services like CoinGecko, Binance, or NewsAPI.
- **Actions**:
    - **Add Connection**: Click the `+ Add Connection` button to configure a new provider. You'll need the API Name, Type, and API Key/Secret (if required).
    - **Toggle Status**: Use the **Enable/Disable** button to start or stop data collection from a specific source without deleting the configuration.
    - **Status Indicators**:
        - 🟢 **Active**: The collector will attempt to fetch data from this source.
        - ⚪ **Inactive**: No data will be fetched from this source.

## 2. Recent API Errors
This log provides real-time feedback on the health of your data connections.

- **What does it show?**
    - Failed HTTP requests (e.g., 404 Not Found, 500 Server Error).
    - Rate limit warnings (e.g., "429 Too Many Requests").
    - Authentication failures (e.g., "Invalid API Key").
- **How to use**:
    - Check this log if charts are empty or data seems stale.
    - Click **Refresh Log** to load the latest 100 error events.
    - **Note**: If the log says "No recent errors," it means the system is healthy!

## 3. AI Model Management
This section allows you to configure and monitor the AI models used for price prediction and trend analysis.

- **Purpose**: To manage the machine learning models that power the platform's predictive features.
- **Actions**:
    - **Add Model**: Click the `+ Register Model` button to open the configuration modal (as seen in your screenshot).
        - **Model Name**: Give your model a unique identifier (e.g., `BTC-Transformer-V1`).
        - **Architecture**: Select the algorithm type:
            - **ARIMA**: Best for statistical time-series forecasting.
            - **LSTM**: Deep learning model for complex pattern recognition.
            - **Prophet**: Facebook's model, good for seasoning and holidays.
            - **Transformer**: State-of-the-art attention mechanism for long-range dependencies.
            - **XGBoost**: Gradient boosting for structured data.
        - **Hyperparameters**: Enter a valid JSON object to configure training specific options like epochs, batch size, etc.
    - **Model Configuration**:
        - **Enable/Disable**: Use the toggle button to activate or deactivate specific models without deleting them.
        - **Versioning**: Track model iterations.
    - **Model Performance**:
        - View real-time metrics like **RMSE** (Root Mean Square Error) and **MAE** (Mean Absolute Error) to gauge accuracy.
        - **Retrain**: Trigger a retraining session for a specific model with the latest data.
