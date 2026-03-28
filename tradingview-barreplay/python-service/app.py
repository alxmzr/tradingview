from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.utils import PlotlyJSONEncoder
import logging
from data_loader import DataLoader

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

class QuoteDataService:
    def __init__(self):
        self.data = {}
        self.current_symbol = None
        
    def generate_sample_data(self, symbol="BTC/USD", periods=1000, interval="1min"):
        """Generate sample OHLCV data"""
        logger.info(f"Generating sample data for {symbol}")
        
        # Generate timestamps
        end_time = datetime.now()
        if interval == "1min":
            freq = "1min"
            delta = timedelta(minutes=1)
        elif interval == "5min":
            freq = "5min"
            delta = timedelta(minutes=5)
        elif interval == "1h":
            freq = "1H"
            delta = timedelta(hours=1)
        else:
            freq = "1min"
            delta = timedelta(minutes=1)
            
        timestamps = [end_time - (periods - i) * delta for i in range(periods)]
        
        # Generate price data with realistic volatility
        base_price = 50000
        prices = []
        current_price = base_price
        
        for i in range(periods):
            # Random walk with some trend
            change = np.random.normal(0, 0.002) * current_price  # 0.2% volatility
            current_price += change
            
            # Ensure price doesn't go negative
            if current_price < 0:
                current_price = base_price
                
            # Generate OHLC
            open_price = current_price
            close_price = current_price + np.random.normal(0, 50)
            high_price = max(open_price, close_price) + abs(np.random.normal(0, 100))
            low_price = min(open_price, close_price) - abs(np.random.normal(0, 100))
            volume = np.random.randint(100, 10000)
            
            prices.append({
                'timestamp': timestamps[i],
                'open': round(open_price, 2),
                'high': round(high_price, 2),
                'low': round(low_price, 2),
                'close': round(close_price, 2),
                'volume': volume
            })
        
        df = pd.DataFrame(prices)
        df['symbol'] = symbol
        df['interval'] = interval
        
        self.data[symbol] = df
        self.current_symbol = symbol
        
        logger.info(f"Generated {len(df)} bars for {symbol}")
        return df
    
    def load_csv_data(self, file_path, symbol=None):
        """Load OHLCV data from CSV file"""
        try:
            logger.info(f"Loading CSV data from {file_path}")
            
            # Try different CSV formats
            df = pd.read_csv(file_path)
            
            # Standardize column names
            column_mapping = {
                'timestamp': ['timestamp', 'time', 'date', 'datetime'],
                'open': ['open', 'Open'],
                'high': ['high', 'High'],
                'low': ['low', 'Low'],
                'close': ['close', 'Close'],
                'volume': ['volume', 'Volume', 'vol']
            }
            
            # Find and rename columns
            for target_col, possible_names in column_mapping.items():
                for col in possible_names:
                    if col in df.columns:
                        df = df.rename(columns={col: target_col})
                        break
            
            # Convert timestamp to datetime
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            elif 'date' in df.columns:
                df['timestamp'] = pd.to_datetime(df['date'])
                df = df.drop('date', axis=1)
            
            # Set symbol if not provided
            if symbol is None:
                symbol = os.path.basename(file_path).replace('.csv', '')
            
            df['symbol'] = symbol
            df['interval'] = '1min'  # Default interval
            
            self.data[symbol] = df
            self.current_symbol = symbol
            
            logger.info(f"Loaded {len(df)} bars from CSV for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading CSV data: {e}")
            raise Exception(f"Failed to load CSV data: {e}")
    
    def get_data(self, symbol=None, limit=None):
        """Get data for a symbol"""
        if symbol is None:
            symbol = self.current_symbol
            
        if symbol not in self.data:
            raise Exception(f"No data available for symbol: {symbol}")
        
        df = self.data[symbol].copy()
        
        if limit:
            df = df.tail(limit)
        
        return df
    
    def get_symbols(self):
        """Get list of available symbols"""
        return list(self.data.keys())
    
    def add_data_point(self, symbol, timestamp, open_price, high, low, close, volume):
        """Add a new data point"""
        if symbol not in self.data:
            self.data[symbol] = pd.DataFrame(columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume', 'symbol', 'interval'
            ])
        
        new_row = {
            'timestamp': pd.to_datetime(timestamp),
            'open': open_price,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume,
            'symbol': symbol,
            'interval': '1min'
        }
        
        self.data[symbol] = pd.concat([self.data[symbol], pd.DataFrame([new_row])], ignore_index=True)
        self.current_symbol = symbol

# Initialize services
data_loader = DataLoader()
quote_service = QuoteDataService()

@app.route('/')
def index():
    return send_from_directory('../', 'index.html')

@app.route('/api/symbols')
def get_symbols():
    """Get list of available symbols"""
    try:
        symbols = quote_service.get_symbols()
        return jsonify({'symbols': symbols, 'current': quote_service.current_symbol})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/data/<symbol>')
def get_symbol_data(symbol):
    """Get OHLCV data for a symbol"""
    try:
        limit = request.args.get('limit', type=int)
        df = quote_service.get_data(symbol, limit)
        
        # Convert to list of dictionaries
        data = []
        for _, row in df.iterrows():
            data.append({
                'timestamp': row['timestamp'].isoformat(),
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
                'volume': int(row['volume'])
            })
        
        return jsonify({
            'symbol': symbol,
            'data': data,
            'count': len(data)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate', methods=['POST'])
def generate_data():
    """Generate sample data"""
    try:
        data = request.get_json()
        symbol = data.get('symbol', 'BTC/USD')
        periods = data.get('periods', 1000)
        interval = data.get('interval', '1min')
        
        df = quote_service.generate_sample_data(symbol, periods, interval)
        
        return jsonify({
            'message': f'Generated {len(df)} bars for {symbol}',
            'symbol': symbol,
            'count': len(df)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload', methods=['POST'])
def upload_csv():
    """Upload CSV file with OHLCV data"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        symbol = request.form.get('symbol')
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Save file temporarily
        temp_path = f"temp_{file.filename}"
        file.save(temp_path)
        
        # Load data
        df = quote_service.load_csv_data(temp_path, symbol)
        
        # Clean up temp file
        os.remove(temp_path)
        
        return jsonify({
            'message': f'Loaded {len(df)} bars from CSV',
            'symbol': df['symbol'].iloc[0],
            'count': len(df)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/chart/<symbol>')
def get_chart_data(symbol):
    """Get chart data in Plotly format"""
    try:
        limit = request.args.get('limit', 500, type=int)
        df = quote_service.get_data(symbol, limit)
        
        # Create candlestick chart
        fig = go.Figure(data=[go.Candlestick(
            x=df['timestamp'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name=symbol
        )])
        
        fig.update_layout(
            title=f'{symbol} Price Chart',
            yaxis_title='Price',
            xaxis_title='Time',
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        
        chart_json = json.dumps(fig, cls=PlotlyJSONEncoder)
        return chart_json
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats/<symbol>')
def get_stats(symbol):
    """Get basic statistics for a symbol"""
    try:
        df = quote_service.get_data(symbol)
        
        stats = {
            'symbol': symbol,
            'count': len(df),
            'date_range': {
                'start': df['timestamp'].min().isoformat(),
                'end': df['timestamp'].max().isoformat()
            },
            'price_stats': {
                'min': float(df['low'].min()),
                'max': float(df['high'].max()),
                'avg_close': float(df['close'].mean()),
                'current': float(df['close'].iloc[-1])
            },
            'volume_stats': {
                'total': int(df['volume'].sum()),
                'avg': float(df['volume'].mean()),
                'max': int(df['volume'].max())
            }
        }
        
        return jsonify(stats)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/add_point', methods=['POST'])
def add_data_point():
    """Add a new data point"""
    try:
        data = request.get_json()
        symbol = data['symbol']
        timestamp = data['timestamp']
        open_price = data['open']
        high = data['high']
        low = data['low']
        close = data['close']
        volume = data['volume']
        
        quote_service.add_data_point(symbol, timestamp, open_price, high, low, close, volume)
        
        return jsonify({
            'message': f'Added data point for {symbol}',
            'symbol': symbol
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/load_tvdatafeed', methods=['POST'])
def load_tvdatafeed():
    """Load data from TradingView using TVDataFeed"""
    try:
        data = request.get_json()
        symbol = data.get('symbol', 'BTCUSDT')
        exchange = data.get('exchange', 'BINANCE')
        interval = data.get('interval', '1m')
        lookback_days = data.get('lookback_days', 30)
        
        df = data_loader.load_tvdatafeed(symbol, exchange, interval, lookback_days)
        
        # Store in quote service
        quote_service.data[symbol] = df
        quote_service.current_symbol = symbol
        
        return jsonify({
            'message': f'Loaded {len(df)} bars from TradingView for {symbol}',
            'symbol': symbol,
            'count': len(df),
            'interval': interval
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/load_binance', methods=['POST'])
def load_binance():
    """Load cryptocurrency data from Binance"""
    try:
        data = request.get_json()
        symbol = data.get('symbol', 'BTC/USDT')
        interval = data.get('interval', '1m')
        limit = data.get('limit', 1000)
        
        df = data_loader.load_binance_data(symbol, interval, limit)
        
        # Store in quote service
        quote_service.data[symbol] = df
        quote_service.current_symbol = symbol
        
        return jsonify({
            'message': f'Loaded {len(df)} bars from Binance for {symbol}',
            'symbol': symbol,
            'count': len(df),
            'interval': interval
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/load_yahoo', methods=['POST'])
def load_yahoo():
    """Load stock data from Yahoo Finance"""
    try:
        data = request.get_json()
        symbol = data.get('symbol', 'AAPL')
        period = data.get('period', '1y')
        interval = data.get('interval', '1d')
        
        df = data_loader.load_yahoo_data(symbol, period, interval)
        
        # Store in quote service
        quote_service.data[symbol] = df
        quote_service.current_symbol = symbol
        
        return jsonify({
            'message': f'Loaded {len(df)} bars from Yahoo Finance for {symbol}',
            'symbol': symbol,
            'count': len(df),
            'interval': interval
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/indicators/<symbol>')
def get_indicators(symbol):
    """Get technical indicators for a symbol"""
    try:
        df = quote_service.get_data(symbol)
        df_with_indicators = data_loader.generate_technical_indicators(df)
        
        # Convert to list of dictionaries
        data = []
        for _, row in df_with_indicators.iterrows():
            data.append({
                'timestamp': row['timestamp'].isoformat(),
                'open': float(row['open']),
                'high': float(row['high']),
                'low': float(row['low']),
                'close': float(row['close']),
                'volume': int(row['volume']),
                'ma_20': float(row['ma_20']) if not pd.isna(row['ma_20']) else None,
                'ma_50': float(row['ma_50']) if not pd.isna(row['ma_50']) else None,
                'ma_200': float(row['ma_200']) if not pd.isna(row['ma_200']) else None,
                'rsi': float(row['rsi']) if not pd.isna(row['rsi']) else None,
                'macd': float(row['macd']) if not pd.isna(row['macd']) else None,
                'macd_signal': float(row['macd_signal']) if not pd.isna(row['macd_signal']) else None,
                'bb_middle': float(row['bb_middle']) if not pd.isna(row['bb_middle']) else None,
                'bb_upper': float(row['bb_upper']) if not pd.isna(row['bb_upper']) else None,
                'bb_lower': float(row['bb_lower']) if not pd.isna(row['bb_lower']) else None
            })
        
        return jsonify({
            'symbol': symbol,
            'data': data,
            'count': len(data)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Generate some sample data on startup
    quote_service.generate_sample_data("BTC/USD", 1000, "1min")
    quote_service.generate_sample_data("ETH/USD", 800, "1min")
    quote_service.generate_sample_data("AAPL", 500, "1min")
    
    logger.info("Starting Quote Data Service...")
    app.run(debug=True, host='0.0.0.0', port=5000)