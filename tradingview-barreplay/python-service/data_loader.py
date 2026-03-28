import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
import yfinance as yf
import ccxt
from tvDatafeed import TvDatafeed, Interval
import logging

logger = logging.getLogger(__name__)

class DataLoader:
    """Advanced data loading functionality for financial quotes"""
    
    def __init__(self):
        self.supported_exchanges = {
            'binance': ccxt.binance(),
            'coinbase': ccxt.coinbase(),
            'kraken': ccxt.kraken(),
        }
        self.tv = TvDatafeed()
    
    def load_yahoo_finance(self, symbol, period="1y", interval="1d"):
        """Load data from Yahoo Finance"""
        try:
            logger.info(f"Loading Yahoo Finance data for {symbol}")
            
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            # Convert to standard format
            df = pd.DataFrame({
                'timestamp': data.index,
                'open': data['Open'],
                'high': data['High'],
                'low': data['Low'],
                'close': data['Close'],
                'volume': data['Volume']
            })
            
            df['symbol'] = symbol
            df['interval'] = interval
            
            logger.info(f"Loaded {len(df)} bars from Yahoo Finance for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading Yahoo Finance data: {e}")
            raise Exception(f"Failed to load Yahoo Finance data: {e}")
    
    def load_crypto_exchange(self, symbol, exchange='binance', limit=1000, timeframe='1m'):
        """Load cryptocurrency data from exchange"""
        try:
            logger.info(f"Loading {exchange} data for {symbol}")
            
            if exchange not in self.supported_exchanges:
                raise Exception(f"Exchange {exchange} not supported")
            
            exchange_obj = self.supported_exchanges[exchange]
            
            # Fetch OHLCV data
            ohlcv = exchange_obj.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
            
            # Convert to DataFrame
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            df['symbol'] = symbol
            df['interval'] = timeframe
            
            logger.info(f"Loaded {len(df)} bars from {exchange} for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading exchange data: {e}")
            raise Exception(f"Failed to load exchange data: {e}")
    
    def load_alpha_vantage(self, symbol, api_key, function="TIME_SERIES_DAILY"):
        """Load data from Alpha Vantage API"""
        try:
            logger.info(f"Loading Alpha Vantage data for {symbol}")
            
            url = f"https://www.alphavantage.co/query"
            params = {
                'function': function,
                'symbol': symbol,
                'apikey': api_key,
                'outputsize': 'full',
                'datatype': 'json'
            }
            
            response = requests.get(url, params=params)
            data = response.json()
            
            # Parse time series data
            time_series_key = [key for key in data.keys() if 'Time Series' in key][0]
            time_series = data[time_series_key]
            
            # Convert to DataFrame
            records = []
            for timestamp, values in time_series.items():
                records.append({
                    'timestamp': pd.to_datetime(timestamp),
                    'open': float(values['1. open']),
                    'high': float(values['2. high']),
                    'low': float(values['3. low']),
                    'close': float(values['4. close']),
                    'volume': int(values['5. volume'])
                })
            
            df = pd.DataFrame(records)
            df = df.sort_values('timestamp')
            df['symbol'] = symbol
            df['interval'] = '1d'  # Daily data
            
            logger.info(f"Loaded {len(df)} bars from Alpha Vantage for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading Alpha Vantage data: {e}")
            raise Exception(f"Failed to load Alpha Vantage data: {e}")
    
    def load_financial_modeling_prep(self, symbol, api_key):
        """Load data from Financial Modeling Prep API"""
        try:
            logger.info(f"Loading FMP data for {symbol}")
            
            url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{symbol}"
            params = {'apikey': api_key}
            
            response = requests.get(url, params=params)
            data = response.json()
            
            if 'historical' not in data:
                raise Exception("No historical data found")
            
            # Convert to DataFrame
            records = []
            for item in data['historical']:
                records.append({
                    'timestamp': pd.to_datetime(item['date']),
                    'open': float(item['open']),
                    'high': float(item['high']),
                    'low': float(item['low']),
                    'close': float(item['close']),
                    'volume': int(item['volume'])
                })
            
            df = pd.DataFrame(records)
            df = df.sort_values('timestamp')
            df['symbol'] = symbol
            df['interval'] = '1d'
            
            logger.info(f"Loaded {len(df)} bars from FMP for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading FMP data: {e}")
            raise Exception(f"Failed to load FMP data: {e}")
    
    def generate_technical_indicators(self, df):
        """Generate technical indicators"""
        try:
            # Moving Averages
            df['ma_20'] = df['close'].rolling(window=20).mean()
            df['ma_50'] = df['close'].rolling(window=50).mean()
            df['ma_200'] = df['close'].rolling(window=200).mean()
            
            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # MACD
            exp1 = df['close'].ewm(span=12).mean()
            exp2 = df['close'].ewm(span=26).mean()
            df['macd'] = exp1 - exp2
            df['macd_signal'] = df['macd'].ewm(span=9).mean()
            
            # Bollinger Bands
            df['bb_middle'] = df['close'].rolling(window=20).mean()
            bb_std = df['close'].rolling(window=20).std()
            df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
            df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
            
            # Volume indicators
            df['volume_ma'] = df['volume'].rolling(window=20).mean()
            df['volume_ratio'] = df['volume'] / df['volume_ma']
            
            logger.info("Generated technical indicators")
            return df
            
        except Exception as e:
            logger.error(f"Error generating indicators: {e}")
            return df
    
    def resample_data(self, df, new_interval):
        """Resample data to different time intervals"""
        try:
            logger.info(f"Resampling data to {new_interval}")
            
            # Set timestamp as index for resampling
            df_resampled = df.set_index('timestamp').resample(new_interval).agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum'
            }).dropna()
            
            # Reset index and add symbol/interval
            df_resampled = df_resampled.reset_index()
            df_resampled['symbol'] = df['symbol'].iloc[0]
            df_resampled['interval'] = new_interval
            
            logger.info(f"Resampled to {len(df_resampled)} bars")
            return df_resampled
            
        except Exception as e:
            logger.error(f"Error resampling data: {e}")
            raise Exception(f"Failed to resample data: {e}")
    
    def detect_anomalies(self, df, columns=['close', 'volume']):
        """Detect anomalies in price and volume"""
        try:
            anomalies = {}
            
            for col in columns:
                # Z-score method
                z_scores = np.abs((df[col] - df[col].mean()) / df[col].std())
                anomalies[col] = df[z_scores > 3].index.tolist()
            
            logger.info("Detected anomalies in data")
            return anomalies
            
        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")
            return {}
    
    def calculate_returns(self, df):
        """Calculate various return metrics"""
        try:
            df['daily_return'] = df['close'].pct_change()
            df['log_return'] = np.log(df['close'] / df['close'].shift(1))
            df['cumulative_return'] = (1 + df['daily_return']).cumprod() - 1
            
            # Volatility (rolling 30-day)
            df['volatility'] = df['daily_return'].rolling(window=30).std() * np.sqrt(252)
            
            logger.info("Calculated return metrics")
            return df
            
        except Exception as e:
            logger.error(f"Error calculating returns: {e}")
            return df
    
    def load_tvdatafeed(self, symbol, exchange='BINANCE', interval='1m', lookback_days=30):
        """Load data from TradingView using TVDataFeed"""
        try:
            logger.info(f"Loading TradingView data for {symbol} from {exchange}")
            
            # Map interval to TVDataFeed intervals
            interval_map = {
                '1m': Interval.in_1_minute,
                '5m': Interval.in_5_minute,
                '15m': Interval.in_15_minute,
                '30m': Interval.in_30_minute,
                '1h': Interval.in_1_hour,
                '4h': Interval.in_4_hour,
                '1d': Interval.in_daily,
                '1w': Interval.in_weekly
            }
            
            tv_interval = interval_map.get(interval, Interval.in_1_minute)
            
            # Calculate start date
            end_date = datetime.now()
            start_date = end_date - timedelta(days=lookback_days)
            
            # Fetch data
            df = self.tv.get_hist(symbol, exchange, tv_interval, start_date, end_date)
            
            if df is None or df.empty:
                raise Exception("No data received from TradingView")
            
            # Convert to standard format
            df = df.reset_index()
            df = df.rename(columns={
                'datetime': 'timestamp',
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            })
            
            df['symbol'] = symbol
            df['interval'] = interval
            
            logger.info(f"Loaded {len(df)} bars from TradingView for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading TradingView data: {e}")
            raise Exception(f"Failed to load TradingView data: {e}")
    
    def load_binance_data(self, symbol, interval='1m', limit=1000):
        """Load cryptocurrency data from Binance using ccxt"""
        try:
            logger.info(f"Loading Binance data for {symbol}")
            
            exchange = ccxt.binance({
                'enableRateLimit': True,
                'options': {
                    'defaultType': 'spot'
                }
            })
            
            # Fetch OHLCV data
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe=interval, limit=limit)
            
            # Convert to DataFrame
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            df['symbol'] = symbol
            df['interval'] = interval
            
            logger.info(f"Loaded {len(df)} bars from Binance for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading Binance data: {e}")
            raise Exception(f"Failed to load Binance data: {e}")
    
    def load_yahoo_data(self, symbol, period="1y", interval="1d"):
        """Load stock data from Yahoo Finance"""
        try:
            logger.info(f"Loading Yahoo Finance data for {symbol}")
            
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            # Convert to standard format
            df = pd.DataFrame({
                'timestamp': data.index,
                'open': data['Open'],
                'high': data['High'],
                'low': data['Low'],
                'close': data['Close'],
                'volume': data['Volume']
            })
            
            df['symbol'] = symbol
            df['interval'] = interval
            
            logger.info(f"Loaded {len(df)} bars from Yahoo Finance for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading Yahoo Finance data: {e}")
            raise Exception(f"Failed to load Yahoo Finance data: {e}")

# Example usage and testing
if __name__ == "__main__":
    loader = DataLoader()
    
    # Example: Load Yahoo Finance data
    try:
        df = loader.load_yahoo_finance("AAPL", period="6mo", interval="1d")
        df = loader.generate_technical_indicators(df)
        print(f"Loaded {len(df)} bars with indicators")
        print(df[['timestamp', 'close', 'ma_20', 'rsi']].tail())
    except Exception as e:
        print(f"Error: {e}")