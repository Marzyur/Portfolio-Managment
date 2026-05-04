"""
Quantica Configuration v1
"""
import os

# Portfolio Settings
DRIFT_THRESHOLD = 0.05  # 5% drift tolerance
REBALANCING_SCENARIOS = 3
LOOKBACK_DAYS = 90

# Data Sources
YAHOO_FINANCE_ENABLED = True
MRI_API_URL = "https://api.mfapi.in"

# Compliance & IPS
BENCHMARK_WEIGHTS = {
    "Moderate-High (Tech-Heavy + Core Index)": {"equity": 0.70, "debt": 0.20, "mf": 0.10},
    "Conservative (Debt, Gold & G-Secs)": {"equity": 0.30, "debt": 0.50, "mf": 0.20},
    "Aggressive (Growth & Global Tech)": {"equity": 0.85, "debt": 0.10, "mf": 0.05},
    "Balanced (Bluechip & Dividend)": {"equity": 0.60, "debt": 0.30, "mf": 0.10},
    "ESG & Green Energy Sector": {"equity": 0.65, "debt": 0.25, "mf": 0.10},
}

# Paths
DATA_DIR = "resources"
OUTPUT_DIR = "outputs"

# Create output dir if not exists
os.makedirs(OUTPUT_DIR, exist_ok=True)
