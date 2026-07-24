import os
import time
from flask import Flask, render_template
import yfinance as yf
import pandas as pd
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

app = Flask(__name__)

# List of 21 target forex pairs
PAIRS = [
    "AUDCAD", "AUDUSD", "EURCAD", "EURUSD", "GBPCAD", 
    "AUDCHF", "EURGBP", "USDCAD", "GBPUSD", "EURCHF", 
    "GBPCHF", "EURAUD", "USDCHF", "GBPAUD", "CADCHF", 
    "AUDJPY", "EURJPY", "CHFJPY", "GBPJPY", "USDJPY",
    "CADJPY"
]

# In-memory cache structure
cache = {
    "timestamp": 0,
    "data": []
}

CACHE_DURATION = 300  # 300 seconds = 5 minutes

def get_market_data():
    ticker_symbols = [f"{symbol}=X" for symbol in PAIRS]
    results = []
    
    try:
        # Batch download all pairs at once to maximize performance
        data = yf.download(ticker_symbols, period="1y", interval="1d", group_by="ticker", progress=False)
        
        for symbol in PAIRS:
            ticker_symbol = f"{symbol}=X"
            try:
                # Extract individual pair data from batch download
                if len(PAIRS) == 1:
                    df_pair = data
                else:
                    df_pair = data[ticker_symbol]
                    
                if df_pair.empty or 'Close' not in df_pair.columns:
                    continue
                    
                close_prices = df_pair['Close'].dropna()
                if len(close_prices) < 200:
                    continue  # Ensure enough data points for MA calculation

                df = pd.DataFrame({'Close': close_prices})
                df['MA_20'] = df['Close'].rolling(window=20).mean()
                df['MA_50'] = df['Close'].rolling(window=50).mean()
                df['MA_100'] = df['Close'].rolling(window=100).mean()
                df['MA_200'] = df['Close'].rolling(window=200).mean()
                
                current_price = float(df['Close'].iloc[-1])
                ma20 = float(df['MA_20'].iloc[-1])
                ma50 = float(df['MA_50'].iloc[-1])
                ma200 = float(df['MA_200'].iloc[-1])
                
                # Scoring Logic
                score = 0
                if current_price > ma20: score += 1
                else: score -= 1
                if current_price > ma50: score += 2
                else: score -= 2
                if current_price > ma200: score += 3
                else: score -= 3
                
                # Trend Stack Alignment
                if ma20 > ma50 and ma50 > ma200:
                    score += 3
                elif ma20 < ma50 and ma50 < ma200:
                    score -= 3
                    
                bias = "Bullish" if score > 0 else "Bearish" if score < 0 else "Neutral"
                
                results.append({
                    "symbol": symbol,
                    "bias": bias,
                    "score": round(score, 4)
                })
            except Exception as e:
                print(f"Error processing pair {symbol}: {e}")
                
        # Sort by score descending
        results = sorted(results, key=lambda x: x['score'], reverse=True)
        return results

    except Exception as e:
        print(f"Error downloading batch market data: {e}")
        return []

@app.route('/')
def index():
    global cache
    current_time = time.time()
    
    # Refresh cache if empty or older than 5 minutes (300 seconds)
    if not cache["data"] or (current_time - cache["timestamp"] > CACHE_DURATION):
        fresh_data = get_market_data()
        if fresh_data:
            cache["data"] = fresh_data
            cache["timestamp"] = current_time
            
    return render_template('index.html', results=cache["data"])

if __name__ == '__main__':
    app.run(debug=True, port=5000)