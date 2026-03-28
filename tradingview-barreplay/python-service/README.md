# TradingView Bar Replay - Python Service

Advanced Python service for loading, processing, and analyzing financial market data with comprehensive data loading capabilities.

## Features

### Data Loading
- **Yahoo Finance Integration**: Load stock and ETF data
- **Cryptocurrency Exchanges**: Binance, Coinbase Pro, Kraken support
- **CSV File Upload**: Import custom OHLCV data
- **Alpha Vantage API**: Premium financial data
- **Financial Modeling Prep**: Alternative data source

### Data Processing
- **Technical Indicators**: Moving averages, RSI, MACD, Bollinger Bands
- **Data Resampling**: Convert between time intervals (1min, 5min, 1h, 1d)
- **Anomaly Detection**: Identify unusual price/volume movements
- **Return Calculations**: Daily, log, cumulative returns and volatility

### API Endpoints
- `/api/symbols` - List available symbols
- `/api/data/<symbol>` - Get OHLCV data
- `/api/generate` - Generate sample data
- `/api/upload` - Upload CSV files
- `/api/chart/<symbol>` - Get Plotly chart data
- `/api/stats/<symbol>` - Get statistics
- `/api/add_point` - Add new data points

## Installation

1. Navigate to the Python service directory:
```bash
cd tradingview-barreplay/python-service
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. For cryptocurrency data, install additional dependencies:
```bash
pip install ccxt yfinance
```

## Usage

### Start the Service
```bash
python app.py
```

The service will start on `http://localhost:5000`

### Generate Sample Data
```bash
curl -X POST http://localhost:5000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"symbol": "BTC/USD", "periods": 1000, "interval": "1min"}'
```

### Upload CSV Data
```bash
curl -X POST http://localhost:5000/api/upload \
  -F "file=@your_data.csv" \
  -F "symbol=AAPL"
```

### Load Yahoo Finance Data
```python
from data_loader import DataLoader

loader = DataLoader()
df = loader.load_yahoo_finance("AAPL", period="1y", interval="1d")
df = loader.generate_technical_indicators(df)
```

### Load Cryptocurrency Data
```python
loader = DataLoader()
df = loader.load_crypto_exchange("BTC/USDT", exchange='binance', limit=1000, timeframe='1m')
```

## Data Format

All data follows this standard format:
```json
{
  "timestamp": "2023-01-01T10:00:00",
  "open": 100.50,
  "high": 101.20,
  "low": 99.80,
  "close": 100.90,
  "volume": 1500,
  "symbol": "AAPL",
  "interval": "1d"
}
```

## Technical Indicators

The service automatically generates these indicators:
- **Moving Averages**: MA20, MA50, MA200
- **RSI**: Relative Strength Index (14-period)
- **MACD**: Moving Average Convergence Divergence
- **Bollinger Bands**: 20-period with 2 standard deviations
- **Volume Indicators**: Volume MA and ratio

## Chart Integration

The service provides Plotly chart data that can be integrated with the frontend:
```javascript
fetch('/api/chart/BTC-USD')
  .then(response => response.json())
  .then(chartData => {
    // Render chart with Plotly
    Plotly.newPlot('chart-container', chartData.data, chartData.layout);
  });
```

## Configuration

### Environment Variables
Create a `.env` file for API keys:
```
ALPHA_VANTAGE_API_KEY=your_api_key
FMP_API_KEY=your_api_key
```

### Supported Time Intervals
- **Cryptocurrency**: 1m, 5m, 15m, 1h, 4h, 1d
- **Stocks**: 1m, 5m, 15m, 30m, 1h, 1d, 1wk, 1mo

## Examples

### Complete Workflow
```python
from data_loader import DataLoader
from app import quote_service

# Load data from multiple sources
loader = DataLoader()

# Load stock data
stock_df = loader.load_yahoo_finance("AAPL", period="6mo", interval="1d")

# Load crypto data
crypto_df = loader.load_crypto_exchange("BTC/USDT", exchange='binance', limit=1000)

# Generate indicators
stock_df = loader.generate_technical_indicators(stock_df)
crypto_df = loader.generate_technical_indicators(crypto_df)

# Add to service
quote_service.data['AAPL'] = stock_df
quote_service.data['BTC/USDT'] = crypto_df
```

### Data Analysis
```python
# Calculate returns and volatility
df = loader.calculate_returns(df)

# Detect anomalies
anomalies = loader.detect_anomalies(df)

# Resample to different timeframe
hourly_df = loader.resample_data(df, '1h')
```

## Frontend Integration

The Python service integrates seamlessly with the JavaScript frontend:

1. **Data Loading**: Upload CSV files through the web interface
2. **Real-time Updates**: Add new data points via API
3. **Chart Display**: Display Plotly charts in the browser
4. **Statistics**: Show comprehensive statistics for each symbol

## Error Handling

The service includes comprehensive error handling:
- Invalid file formats
- Missing API keys
- Network connectivity issues
- Data validation errors
- Exchange rate limits

## Performance

- **Efficient Data Storage**: Uses pandas DataFrames
- **Caching**: In-memory data storage for fast access
- **Streaming**: Supports real-time data updates
- **Scalability**: Can handle multiple symbols and large datasets

## Security

- **CORS Support**: Cross-origin resource sharing enabled
- **Input Validation**: All inputs are validated and sanitized
- **Error Messages**: Detailed error reporting without exposing internals

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.