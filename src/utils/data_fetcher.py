"""Data Fetcher - from data.ipynb"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta


class DataFetcher:
    """Fetch market data and company information"""

    @staticmethod
    def fetch_stock_data(ticker, start_date, end_date):
        """Fetch historical stock data"""
        try:
            df = yf.download(ticker, start=start_date, end=end_date, progress=False)
            return df
        except Exception as e:
            print(f"Error fetching {ticker}: {e}")
            return pd.DataFrame()

    @staticmethod
    def get_stock_info(symbol):
        """Get company info from Yahoo Finance"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return {
                'success': True,
                'symbol': symbol,
                'current_price': info.get("currentPrice"),
                'market_cap': info.get("marketCap"),
                'pe_ratio': info.get("trailingPE"),
                'dividend_yield': info.get("dividendYield"),
                'revenue': info.get("totalRevenue"),
                'net_income': info.get("netIncomeToCommon"),
                'debt': info.get("totalDebt"),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def get_market_indices():
        """Fetch Indian market indices"""
        indices = {
            '^NSEI': 'Nifty 50',
            '^BSESN': 'BSE Sensex',
            '^NSEBANK': 'Nifty Bank',
            '^CNXIT': 'Nifty IT',
        }
        data = []
        for code, name in indices.items():
            try:
                ticker = yf.Ticker(code)
                price = ticker.fast_info['last_price']
                data.append({'Index': name, 'Code': code, 'Price': price})
            except Exception as e:
                print(f"Error fetching {name}: {e}")
        return pd.DataFrame(data)

    @staticmethod
    def get_news(ticker):
        """Fetch latest news for stock"""
        try:
            ticker_obj = yf.Ticker(ticker)
            news = ticker_obj.news[:5]  # Last 5 news items
            return {
                'success': True,
                'news': news
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
