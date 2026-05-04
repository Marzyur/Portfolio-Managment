"""
Quantica Portfolio Database Module
Handles all reads from the local SQLite quantica_wealth.db.
add
This is separate from audit_db.py (Azure SQL) which handles the audit trail.
"""
import sqlite3
import pandas as pd
import os
import logging

logger = logging.getLogger(__name__)

def _find_db() -> str:
    """Find DB by searching upward from cwd."""
    candidates = [
        os.path.join(os.getcwd(), 'database', 'quantica_wealth.db'),
        os.path.join(os.getcwd(), '..', 'database', 'quantica_wealth.db'),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'database', 'quantica_wealth.db'),
    ]
    for path in candidates:
        resolved = os.path.normpath(path)
        if os.path.exists(resolved):
            return resolved
    return candidates[0]  # Let get_connection() raise a clear error

DB_PATH = _find_db()


def get_connection():
    """Return a SQLite connection to quantica_wealth.db."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"quantica_wealth.db not found at: {DB_PATH}")
    return sqlite3.connect(DB_PATH)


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
        logger.info(f"✓ Loaded {len(df)} holdings from SQLite for {df['Client_ID'].nunique()} clients")
        return df

    except Exception as e:
        logger.warning(f"SQLite load failed ({e}), falling back to CSV")
        return _csv_fallback()


def _csv_fallback() -> pd.DataFrame:
    """Fallback to CSV if SQLite is unavailable."""
    csv_path = os.path.join(_PROJECT_ROOT, 'resources', 'quantica_multi_client_data.csv')
    if os.path.exists(csv_path):
        logger.info("Using CSV fallback")
        return pd.read_csv(csv_path)
    raise FileNotFoundError("Neither SQLite DB nor CSV fallback found.")


def load_clients() -> pd.DataFrame:
    """Returns CLIENT table."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM CLIENT", conn)
    conn.close()
    return df


def load_portfolio_valuations() -> pd.DataFrame:
    """Returns latest PORTFOLIO_VALUATION per portfolio with client name."""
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
    """Returns all IPS constraints with client and portfolio context."""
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
    """Returns open compliance breaches with client context."""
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
    """Returns IPS target allocations per client."""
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