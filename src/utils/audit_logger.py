"""
Audit Logger Utility - Centralized logging for compliance and audit trail
Captures all critical actions with source data and proof
"""
import logging
import json
from datetime import datetime
from pathlib import Path
from enum import Enum


class AuditAction(Enum):
    """Enumeration of audit-worthy actions"""
    ALLOCATION_CALCULATION = "ALLOCATION_CALCULATION"
    DRIFT_CALCULATION = "DRIFT_CALCULATION"
    BREACH_DETECTION = "BREACH_DETECTION"
    SCENARIO_GENERATION = "SCENARIO_GENERATION"
    COMPLIANCE_CHECK = "COMPLIANCE_CHECK"
    REBALANCING_APPROVAL = "REBALANCING_APPROVAL"
    REBALANCING_REJECTION = "REBALANCING_REJECTION"
    REBALANCING_MODIFICATION = "REBALANCING_MODIFICATION"
    LLM_COMMENTARY = "LLM_COMMENTARY"
    PORTFOLIO_VALUATION = "PORTFOLIO_VALUATION"


class AuditLogger:
    """Centralized audit logging with proof of calculations"""
    
    def __init__(self, log_name="quantica_audit", output_dir="outputs"):
        """Initialize audit logger"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Configure logging
        self.logger = logging.getLogger(log_name)
        self.logger.setLevel(logging.DEBUG)
        
        # File handler (detailed logs)
        log_file = self.output_dir / f"{log_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - [%(levelname)s] - %(name)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # In-memory audit trail for database sync
        self.audit_entries = []
    
    def log_action(self, action: AuditAction, details: dict, severity="INFO"):
        """
        Log an audit action with full details and source data
        
        Args:
            action: AuditAction enum
            details: Dictionary with action-specific data including:
                     - source_data: Raw data used for calculation
                     - calculation: Formula or logic used
                     - result: Result of the action
                     - user: User performing the action (if applicable)
            severity: Log level (DEBUG, INFO, WARNING, ERROR)
        """
        entry = {
            'timestamp': datetime.now().isoformat(),
            'action': action.value,
            'severity': severity,
            'details': details
        }
        
        self.audit_entries.append(entry)
        
        # Log to file/console
        message = f"{action.value}: {json.dumps(details, indent=2)}"
        
        if severity == "DEBUG":
            self.logger.debug(message)
        elif severity == "INFO":
            self.logger.info(message)
        elif severity == "WARNING":
            self.logger.warning(message)
        elif severity == "ERROR":
            self.logger.error(message)
    
    def log_calculation_proof(self, action: AuditAction, calculation_data: dict):
        """
        Log proof of calculation with source data and formula
        
        Args:
            action: AuditAction enum
            calculation_data: Dict with:
                - formula: Mathematical formula used
                - inputs: Input values and their sources
                - output: Result
                - timestamp: When calculated
        """
        self.log_action(
            action,
            {
                'calculation_type': 'PROOF_OF_CALCULATION',
                **calculation_data
            },
            severity="INFO"
        )
    
    def save_audit_trail(self, filename_prefix="audit_trail"):
        """Save in-memory audit trail to JSON file"""
        try:
            filename = self.output_dir / f"{filename_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            with open(filename, 'w') as f:
                json.dump({
                    'export_timestamp': datetime.now().isoformat(),
                    'total_entries': len(self.audit_entries),
                    'entries': self.audit_entries
                }, f, indent=2)
            
            self.logger.info(f"✓ Audit trail saved to {filename}")
            return str(filename)
        except Exception as e:
            self.logger.error(f"✗ Failed to save audit trail: {e}")
            return None
    
    def get_audit_trail(self, action_filter: AuditAction = None):
        """
        Retrieve audit trail entries
        
        Args:
            action_filter: Filter by specific action (optional)
        
        Returns:
            List of audit entries
        """
        if action_filter:
            return [e for e in self.audit_entries if e['action'] == action_filter.value]
        return self.audit_entries
    
    def clear_audit_trail(self):
        """Clear in-memory audit trail (after saving)"""
        self.audit_entries = []
        self.logger.info("✓ In-memory audit trail cleared")


# Global audit logger instance
_audit_logger = None

def get_audit_logger(log_name="quantica_audit"):
    """Get or create global audit logger instance"""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger(log_name)
    return _audit_logger
