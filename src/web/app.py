from fastapi import FastAPI, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
import json
import os
import pandas as pd
import io
import yfinance as yf
from typing import List, Dict, Any
import asyncio

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="src/web/static"), name="static")

# Global cache for ETF data
etf_cache = []

def load_data():
    """Loads ETF data from JSON files and merges them."""
    global etf_cache
    
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    data_file = os.path.join(base_dir, "etf_data.json")
    categories_file = os.path.join(base_dir, "src", "data", "categories.json")

    etf_data = []
    if os.path.exists(data_file):
        with open(data_file, "r", encoding="utf-8") as f:
            etf_data = json.load(f)

    categories = []
    if os.path.exists(categories_file):
        with open(categories_file, "r", encoding="utf-8") as f:
            categories = json.load(f)
    
    # Create a map of ticker -> category info
    category_map = {}
    for cat in categories:
        for item in cat["etfs"]:
            category_map[item["ticker"]] = {
                "category": cat["category"],
                "index_name": item["index_name"]
            }

    # Merge data
    merged_data = []
    # Use category map as base to ensure all categorized ETFs are included even if not scraped yet
    # But usually we want scraped data.
    # Let's iterate through scraped data and add category info.
    # Also include items from category map that might not be in scraped data yet (optional, but good for completeness)
    
    # For this implementation, we prioritize the category list to ensure grouping
    # But we need AUM from scraped data.
    
    etf_data_map = {item["ticker"]: item for item in etf_data if item.get("ticker")}

    processed_tickers = set()

    for cat in categories:
        cat_name = cat["category"]
        for item in cat["etfs"]:
            ticker = item["ticker"]
            processed_tickers.add(ticker)
            
            etf_info = etf_data_map.get(ticker, {})
            
            # Basic info
            entry = {
                "ticker": ticker,
                "name": etf_info.get("name", item["index_name"]), # Fallback to index name if not scraped
                "aum": etf_info.get("aum", "N/A"),
                "currency": etf_info.get("currency", "JPY"),
                "category": cat_name,
                "index_name": item["index_name"]
            }
            merged_data.append(entry)

    # Add remaining scraped ETFs that are not in categories (Optional: put them in "Uncategorized")
    for etf in etf_data:
        if etf.get("ticker") and etf["ticker"] not in processed_tickers:
            etf["category"] = "Uncategorized"
            etf["index_name"] = "-"
            merged_data.append(etf)

    etf_cache = merged_data
    return merged_data

async def fetch_market_data():
    """Fetches market data from yfinance for all tickers."""
    global etf_cache
    if not etf_cache:
        load_data()
    
    tickers = [item["ticker"] + ".T" for item in etf_cache if item.get("ticker")]
    if not tickers:
        return

    try:
        # Fetch data in bulk
        # download returns a pandas DataFrame
        # period="1d" gives today's data. 
        # We need latest price and change. 
        # .info is slow for many tickers. 
        # usage: yf.download(tickers, period="1d")
        
        # yf.download is faster for bulk
        df = yf.download(tickers, period="5d", group_by='ticker', progress=False)
        
        # Structure of df depends on number of tickers.
        # If 1 ticker, columns are Open, High, ...
        # If multiple, MultiIndex (Ticker, PriceType)
        
        for item in etf_cache:
            ticker = item["ticker"]
            symbol = ticker + ".T"
            
            try:
                # Handle single ticker case vs multiple
                if len(tickers) == 1:
                    hist = df
                else:
                    if symbol in df.columns.levels[0]:
                        hist = df[symbol]
                    else:
                        continue
                
                if hist.empty:
                    continue

                # Get latest 2 days to calculate change if needed, or simply use Close
                # Valid rows
                hist = hist.dropna(how='all')
                
                if len(hist) >= 1:
                    last_close = float(hist['Close'].iloc[-1])
                    item['price'] = last_close
                    
                    if len(hist) >= 2:
                        prev_close = float(hist['Close'].iloc[-2])
                        change = last_close - prev_close
                        change_percent = (change / prev_close) * 100
                        item['change'] = change
                        item['change_percent'] = change_percent
                    else:
                        item['change'] = 0
                        item['change_percent'] = 0
            except Exception as e:
                print(f"Error processing data for {symbol}: {e}")
                item['price'] = None
                item['change'] = None
                item['change_percent'] = None

    except Exception as e:
        print(f"Error fetching market data: {e}")

@app.on_event("startup")
async def startup_event():
    load_data()
    # Fetch market data in background on startup
    asyncio.create_task(fetch_market_data())

@app.get("/")
async def read_root():
    return FileResponse('src/web/static/index.html')

@app.get("/api/etfs")
async def get_etfs(background_tasks: BackgroundTasks):
    # Trigger a refresh in background if needed (optional)
    # For now, just return cache
    if not etf_cache:
        load_data()
    return etf_cache

@app.get("/api/etfs/refresh")
async def refresh_etfs():
    """Force refresh of data"""
    load_data()
    await fetch_market_data()
    return {"status": "refreshed", "count": len(etf_cache)}

@app.get("/api/export")
async def export_etfs():
    if not etf_cache:
        load_data()
        
    df = pd.DataFrame(etf_cache)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='ETFs')
    
    output.seek(0)
    
    headers = {
        'Content-Disposition': 'attachment; filename="etf_data.xlsx"'
    }
    
    return StreamingResponse(output, headers=headers, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
