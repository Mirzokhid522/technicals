import yfinance as yf
import pandas as pd

PAIRS = [
    "AUDCAD", "AUDUSD", "EURCAD", "EURUSD", "GBPCAD", 
    "AUDCHF", "EURGBP", "USDCAD", "GBPUSD", "EURCHF", 
    "GBPCHF", "EURAUD", "USDCHF", "GBPAUD", "CADCHF", 
    "AUDJPY", "EURJPY", "CHFJPY", "GBPJPY", "USDJPY",
    "CADJPY"
]

def test_calculations():
    ticker_symbols = [f"{symbol}=X" for symbol in PAIRS]
    results = []
    
    print("Fetching batch data from yfinance...")
    data = yf.download(ticker_symbols, period="1y", interval="1d", group_by="ticker", progress=False)
    
    for symbol in PAIRS:
        ticker_symbol = f"{symbol}=X"
        try:
            df_pair = data[ticker_symbol]
            if df_pair.empty or 'Close' not in df_pair.columns:
                print(f"[{symbol}] Skipping: Empty data or missing 'Close' column.")
                continue
                
            close_prices = df_pair['Close'].dropna()
            if len(close_prices) < 200:
                print(f"[{symbol}] Skipping: Not enough data points ({len(close_prices)}/200).")
                continue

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
                "score": round(score, 4),
                "price": round(current_price, 4)
            })
            print(f"SUCCESS: {symbol} -> Price: {current_price:.4f} | Bias: {bias} | Score: {score}")
            
        except Exception as e:
            print(f"ERROR processing pair {symbol}: {e}")
            
    results = sorted(results, key=lambda x: x['score'], reverse=True)
    print("\n--- Final Sorted Results ---")
    for r in results:
        print(f"{r['symbol']}: {r['bias']} (Score: {r['score']})")

if __name__ == '__main__':
    test_calculations()