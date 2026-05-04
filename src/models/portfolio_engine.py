"""Portfolio Valuation Engine - from portfolio.ipynb"""
import pandas as pd
import yfinance as yf
import requests
import urllib3
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class PortfolioValuationEngine:
    """Fetch and calculate portfolio valuations"""

    def __init__(self, client_config):
        """
        Args:
            client_config: List of client dictionaries with holdings
        """
        self.clients = client_config

    def get_market_price(self, symbol):
        """Fetch price for Stocks, ETFs, and Bonds using yfinance"""
        try:
            ticker = yf.Ticker(symbol)
            price = ticker.fast_info['last_price']
            if price is None or price == 0:
                hist = yf.download(symbol, period="1d", progress=False)
                return hist['Close'].iloc[-1] if not hist.empty else 0
            return price
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            return 0

    def get_mf_nav(self, scheme_code):
        """Fetch NAV for mutual fund from mfapi.in"""
        url = f"https://api.mfapi.in/mf/{scheme_code}"
        try:
            response = requests.get(url, verify=False, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get("data"):
                    return float(data["data"][0]["nav"])
            return 0
        except Exception as e:
            print(f"Error fetching MF {scheme_code}: {e}")
            return 0

    def calculate_portfolio(self):
        """Calculate valuations for all client portfolios"""
        all_data = []

        for client in self.clients:
            print(f"Processing: {client['name']}...")
            for asset in client['holdings']:
                # Get price based on asset type
                if asset['type'] in ['equity', 'etf', 'bond']:
                    current_price = self.get_market_price(asset['symbol'])
                elif asset['type'] == 'mf':
                    current_price = self.get_mf_nav(asset['symbol'])
                else:
                    current_price = 0

                market_value = current_price * asset['units']

                all_data.append({
                    "Client_ID": client['id'],
                    "Client_Name": client['name'],
                    "Profile": client['profile'],
                    "Asset_Name": asset.get('name', asset['symbol']),
                    "Ticker": asset['symbol'],
                    "Asset_Type": asset['type'].upper(),
                    "Units": asset['units'],
                    "Price_NAV": round(current_price, 2),
                    "Market_Value": round(market_value, 2),
                    "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

        return pd.DataFrame(all_data)

    def load_from_csv(self, csv_path):
        """Load portfolio data from CSV file"""
        return pd.read_csv(csv_path)
