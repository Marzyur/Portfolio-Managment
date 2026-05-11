"""
Quantica Portfolio Database Module
Handles all reads from Azure SQL newquantica database.

This is separate from audit_db.py (Azure SQL quantica_audit) which handles the audit trail.
"""
import pymssql
import pandas as pd
import os
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables from .env
load_dotenv()

def get_connection():
    """Return a pymssql connection to Azure SQL newquantica database."""
    server = os.getenv('SQL_SERVER', 'quantica-sql-9308.database.windows.net')
    user = os.getenv('SQL_USERNAME', 'sqladmin')
    password = os.getenv('SQL_PASSWORD', 'Quantica@2026!Pass')
    database = 'newquantica'
    
    conn = pymssql.connect(
        server=server,
        user=user,
        password=password,
        database=database,
        timeout=30,
        tds_version='7.2'
    )
    return conn


def load_portfolio_flat() -> pd.DataFrame:
    """
    Returns portfolio holdings as a flat DataFrame matching the CSV schema:
    Client_ID, Client_Name, Profile, Asset_Name, Ticker, Asset_Type,
    Units, Price_NAV, Market_Value, Timestamp

    This is the primary replacement for pd.read_csv('resources/quantica_multi_client_data.csv').
    Falls back to CSV if DB is unavailable.
    """
    try:
        conn = get_connection()
        query = """
            SELECT
                c.Client_ID,
                c.Legal_Full_Name        AS Client_Name,
                c.Risk_Profile           AS Profile,
                i.Instrument_Name        AS Asset_Name,
                i.Ticker,
                i.Instrument_Type        AS Asset_Type,
                h.Units,
                mp.Price                 AS Price_NAV,
                h.Market_Value,
                h.Valuation_Date         AS Timestamp
            FROM HOLDING h
            JOIN PORTFOLIO  p  ON h.Portfolio_ID  = p.Portfolio_ID
            JOIN CLIENT     c  ON p.Client_ID      = c.Client_ID
            JOIN INSTRUMENT i  ON h.Instrument_ID  = i.Instrument_ID
            LEFT JOIN MARKET_PRICE mp
                ON  i.Instrument_ID = mp.Instrument_ID
                AND mp.Price_Date   = h.Valuation_Date
            ORDER BY c.Client_ID, i.Instrument_Type
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        logger.info(f"✓ Loaded {len(df)} holdings from Azure SQL for {df['Client_ID'].nunique()} clients")
        return df

    except Exception as e:
        logger.warning(f"Azure SQL load failed ({e}), falling back to CSV")
        return _csv_fallback()


def _csv_fallback() -> pd.DataFrame:
    """Fallback to CSV if Azure SQL is unavailable."""
    # Try multiple paths
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    csv_paths = [
        os.path.join(project_root, 'resources', 'quantica_multi_client_data.csv'),
        os.path.join(os.getcwd(), 'resources', 'quantica_multi_client_data.csv'),
    ]
    for csv_path in csv_paths:
        if os.path.exists(csv_path):
            logger.info(f"Using CSV fallback from {csv_path}")
            return pd.read_csv(csv_path)
    raise FileNotFoundError("Neither Azure SQL DB nor CSV fallback found.")


def load_clients() -> pd.DataFrame:
    """Returns CLIENT table from Azure SQL."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM CLIENT", conn)
    conn.close()
    return df


def load_portfolio_valuations() -> pd.DataFrame:
    """Returns latest PORTFOLIO_VALUATION per portfolio with client name from Azure SQL."""
    conn = get_connection()
    query = """
        SELECT
            c.Client_ID,
            c.Legal_Full_Name   AS Client_Name,
            c.Risk_Profile      AS Profile,
            pv.Total_Market_Value,
            pv.Cash_Value,
            pv.Valuation_Date
        FROM PORTFOLIO_VALUATION pv
        JOIN PORTFOLIO p ON pv.Portfolio_ID = p.Portfolio_ID
        JOIN CLIENT    c ON p.Client_ID     = c.Client_ID
        ORDER BY pv.Valuation_Date DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def load_ips_constraints() -> pd.DataFrame:
    """Returns all IPS constraints with client and portfolio context from Azure SQL."""
    conn = get_connection()
    query = """
        SELECT
            c.Client_ID,
            c.Legal_Full_Name   AS Client_Name,
            ic.Constraint_ID,
            ic.Constraint_Type,
            ic.Constraint_Dimension,
            ic.Constraint_Limit,
            ips.Risk_Objective
        FROM IPS_CONSTRAINT ic
        JOIN IPS       ips ON ic.IPS_ID      = ips.IPS_ID
        JOIN PORTFOLIO p   ON ips.Portfolio_ID = p.Portfolio_ID
        JOIN CLIENT    c   ON p.Client_ID     = c.Client_ID
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def load_compliance_breaches() -> pd.DataFrame:
    """Returns open compliance breaches with client context from Azure SQL."""
    conn = get_connection()
    query = """
        SELECT
            c.Client_ID,
            c.Legal_Full_Name   AS Client_Name,
            cb.Breach_ID,
            cb.Valuation_Date,
            ic.Constraint_Type,
            ic.Constraint_Dimension,
            cb.Actual_Value,
            cb.Allowed_Limit,
            cb.Severity,
            cb.Status
        FROM COMPLIANCE_BREACH cb
        JOIN IPS_CONSTRAINT ic ON cb.Constraint_ID = ic.Constraint_ID
        JOIN PORTFOLIO       p  ON cb.Portfolio_ID  = p.Portfolio_ID
        JOIN CLIENT          c  ON p.Client_ID      = c.Client_ID
        WHERE cb.Status = 'Open'
        ORDER BY cb.Severity DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def load_ips_allocations() -> pd.DataFrame:
    """Returns IPS target allocations per client from Azure SQL."""
    conn = get_connection()
    query = """
        SELECT
            c.Client_ID,
            c.Legal_Full_Name   AS Client_Name,
            ia.Asset_Class,
            ia.Target_Pct,
            ia.Min_Pct,
            ia.Max_Pct
        FROM IPS_ASSET_ALLOCATION ia
        JOIN IPS       ips ON ia.IPS_ID       = ips.IPS_ID
        JOIN PORTFOLIO p   ON ips.Portfolio_ID = p.Portfolio_ID
        JOIN CLIENT    c   ON p.Client_ID      = c.Client_ID
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df