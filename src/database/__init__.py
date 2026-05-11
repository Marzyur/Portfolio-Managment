"""
Quantica Database Module
Provides Azure SQL database access (newquantica and quantica_audit)
"""

from .audit_db import AuditDatabase
from .portfolio_db import (
    load_portfolio_flat,
    load_portfolio_valuations,
    load_clients,
    load_ips_constraints,
    load_compliance_breaches,
    load_ips_allocations,
    get_connection
)

__all__ = [
    'AuditDatabase',
    'load_portfolio_flat',
    'load_portfolio_valuations',
    'load_clients',
    'load_ips_constraints',
    'load_compliance_breaches',
    'load_ips_allocations',
    'get_connection'
]
