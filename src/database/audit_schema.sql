-- Quantica Audit Trail Schema
-- SQL Server / Azure SQL compatible

-- Table 1: Portfolio Breaches Log
CREATE TABLE IF NOT EXISTS portfolio_breaches (
    breach_id INT IDENTITY(1,1) PRIMARY KEY,
    client_id VARCHAR(50) NOT NULL,
    client_name VARCHAR(255) NOT NULL,
    profile VARCHAR(100) NOT NULL,
    asset_type VARCHAR(50) NOT NULL,
    current_allocation DECIMAL(5,2) NOT NULL,
    benchmark_allocation DECIMAL(5,2) NOT NULL,
    drift_pct DECIMAL(5,2) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    detected_at DATETIME DEFAULT GETDATE(),
    INDEX idx_client_id (client_id),
    INDEX idx_detected_at (detected_at)
);

-- Table 2: Rebalancing Scenarios
CREATE TABLE IF NOT EXISTS rebalancing_scenarios (
    scenario_id INT IDENTITY(1,1) PRIMARY KEY,
    breach_id INT NOT NULL,
    client_id VARCHAR(50) NOT NULL,
    scenario_type VARCHAR(50) NOT NULL,
    turnover_pct DECIMAL(5,2) NOT NULL,
    estimated_tax_impact DECIMAL(12,2) NOT NULL,
    trades_json NVARCHAR(MAX) NOT NULL,
    created_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (breach_id) REFERENCES portfolio_breaches(breach_id),
    INDEX idx_breach_id (breach_id)
);

-- Table 3: Compliance Checks
CREATE TABLE IF NOT EXISTS compliance_checks (
    check_id INT IDENTITY(1,1) PRIMARY KEY,
    scenario_id INT NOT NULL,
    check_type VARCHAR(100) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    message NVARCHAR(500) NOT NULL,
    passed BIT DEFAULT 1,
    checked_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (scenario_id) REFERENCES rebalancing_scenarios(scenario_id),
    INDEX idx_scenario_id (scenario_id)
);

-- Table 4: RM Approvals (Main Audit Trail)
CREATE TABLE IF NOT EXISTS rm_approvals (
    approval_id INT IDENTITY(1,1) PRIMARY KEY,
    scenario_id INT NOT NULL,
    breach_id INT NOT NULL,
    client_id VARCHAR(50) NOT NULL,
    rm_name VARCHAR(255) NOT NULL,
    approval_status VARCHAR(50) NOT NULL,  -- APPROVED, REJECTED, MODIFICATION_REQUESTED
    approval_comments NVARCHAR(1000),
    approved_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (scenario_id) REFERENCES rebalancing_scenarios(scenario_id),
    FOREIGN KEY (breach_id) REFERENCES portfolio_breaches(breach_id),
    INDEX idx_client_id (client_id),
    INDEX idx_approved_at (approved_at),
    INDEX idx_status (approval_status)
);

-- Table 5: Draft Client Communications
CREATE TABLE IF NOT EXISTS client_communications (
    comm_id INT IDENTITY(1,1) PRIMARY KEY,
    client_id VARCHAR(50) NOT NULL,
    breach_id INT NOT NULL,
    scenario_id INT NOT NULL,
    subject VARCHAR(255) NOT NULL,
    body NVARCHAR(MAX) NOT NULL,
    status VARCHAR(50) DEFAULT 'DRAFT',  -- DRAFT, REVIEWED, SENT
    created_by VARCHAR(255),
    created_at DATETIME DEFAULT GETDATE(),
    sent_at DATETIME,
    FOREIGN KEY (breach_id) REFERENCES portfolio_breaches(breach_id),
    FOREIGN KEY (scenario_id) REFERENCES rebalancing_scenarios(scenario_id),
    INDEX idx_client_id (client_id),
    INDEX idx_status (status)
);

-- Table 6: Audit Log (all actions)
CREATE TABLE IF NOT EXISTS audit_log (
    log_id INT IDENTITY(1,1) PRIMARY KEY,
    action_type VARCHAR(100) NOT NULL,  -- BREACH_DETECTED, SCENARIO_GENERATED, COMPLIANCE_CHECK, APPROVAL, REJECTION, MODIFICATION
    entity_type VARCHAR(100),
    entity_id INT,
    user_id VARCHAR(255),
    user_name VARCHAR(255),
    description NVARCHAR(500),
    action_timestamp DATETIME DEFAULT GETDATE(),
    INDEX idx_action_type (action_type),
    INDEX idx_timestamp (action_timestamp)
);
