-- Quantica Bidirectional Approval Workflow Tables
-- Database schema for storing approval decisions and client submissions
--1
-- ==================== APPROVAL DECISIONS TABLE ====================
CREATE TABLE IF NOT EXISTS approval_decisions (
    id INT PRIMARY KEY IDENTITY(1,1),
    proposal_id NVARCHAR(100) NOT NULL,
    scenario_id INT,
    client_id NVARCHAR(50) NOT NULL,
    initiator NVARCHAR(100),  -- Who created the proposal (RM, SYSTEM, or CLIENT_NAME)
    reviewer NVARCHAR(100),   -- Who reviewed it (RM, CLIENT, or SYSTEM)
    decision_status NVARCHAR(50) NOT NULL,  -- RM_APPROVED, RM_REJECTED, RM_MODIFICATION_REQUESTED, 
                                             -- CLIENT_ACCEPTED, CLIENT_REJECTED, CLIENT_MODIFICATION_SUGGESTED,
                                             -- RM_ACCEPTED_CLIENT_SUGGESTION, RM_REJECTED_CLIENT_SUGGESTION, FINALIZED
    comments NVARCHAR(MAX),
    decision_type NVARCHAR(50),  -- RM_DECISION, CLIENT_DECISION, RM_RESPONSE_TO_CLIENT
    timestamp_created DATETIME DEFAULT GETDATE(),
    timestamp_modified DATETIME DEFAULT GETDATE(),
    
    INDEX idx_proposal_id (proposal_id),
    INDEX idx_client_id (client_id),
    INDEX idx_decision_status (decision_status),
    INDEX idx_timestamp (timestamp_created DESC)
);

-- ==================== CLIENT SUBMISSIONS TABLE ====================
CREATE TABLE IF NOT EXISTS client_submissions (
    id INT PRIMARY KEY IDENTITY(1,1),
    submission_id NVARCHAR(100) NOT NULL UNIQUE,
    client_id NVARCHAR(50) NOT NULL,
    client_name NVARCHAR(100) NOT NULL,
    suggestion_data NVARCHAR(MAX),  -- JSON: {asset_type, suggested_allocation, rationale, risk_tolerance}
    submission_status NVARCHAR(50) DEFAULT 'CLIENT_SUBMITTED',  -- CLIENT_SUBMITTED, RM_ACCEPTED_CLIENT_SUGGESTION, 
                                                                 -- RM_REJECTED_CLIENT_SUGGESTION, SCENARIO_GENERATED, AWAITING_CLIENT_APPROVAL
    timestamp_created DATETIME DEFAULT GETDATE(),
    timestamp_modified DATETIME DEFAULT GETDATE(),
    rm_response NVARCHAR(MAX),  -- JSON response from RM if rejected
    
    INDEX idx_client_id (client_id),
    INDEX idx_submission_status (submission_status),
    INDEX idx_timestamp (timestamp_created DESC)
);

-- ==================== APPROVAL WORKFLOW AUDIT TABLE ====================
CREATE TABLE IF NOT EXISTS approval_workflow_audit (
    id INT PRIMARY KEY IDENTITY(1,1),
    proposal_id NVARCHAR(100),
    submission_id NVARCHAR(100),
    client_id NVARCHAR(50),
    action_type NVARCHAR(100) NOT NULL,  -- RM_APPROVE, RM_REJECT, RM_MODIFY, CLIENT_ACCEPT, 
                                         -- CLIENT_REJECT, CLIENT_SUBMIT, RM_RESPONSE, FINALIZE
    actor_type NVARCHAR(20),  -- RM, CLIENT, SYSTEM
    actor_name NVARCHAR(100),
    action_details NVARCHAR(MAX),  -- JSON with full details
    timestamp_action DATETIME DEFAULT GETDATE(),
    
    INDEX idx_proposal_id (proposal_id),
    INDEX idx_client_id (client_id),
    INDEX idx_action_type (action_type),
    INDEX idx_timestamp (timestamp_action DESC)
);

-- ==================== CLIENT PROPOSAL TRACKING TABLE ====================
CREATE TABLE IF NOT EXISTS client_proposal_tracking (
    id INT PRIMARY KEY IDENTITY(1,1),
    proposal_id NVARCHAR(100) NOT NULL UNIQUE,
    scenario_id INT,
    client_id NVARCHAR(50) NOT NULL,
    rm_name NVARCHAR(100),
    sent_to_client_date DATETIME,
    last_viewed_date DATETIME,
    client_response_status NVARCHAR(50),  -- AWAITING_REVIEW, ACCEPTED, REJECTED, MODIFICATION_REQUESTED
    client_response_date DATETIME,
    finalized_date DATETIME,
    is_active BIT DEFAULT 1,
    
    INDEX idx_client_id (client_id),
    INDEX idx_proposal_id (proposal_id),
    INDEX idx_sent_date (sent_to_client_date DESC)
);

-- ==================== VIEWS FOR DASHBOARD ====================

-- View: Pending RM Reviews
CREATE OR ALTER VIEW v_pending_rm_reviews AS
SELECT 
    proposal_id,
    scenario_id,
    client_id,
    decision_status,
    timestamp_created,
    comments
FROM approval_decisions
WHERE decision_status IN ('RM_APPROVED', 'RM_MODIFICATION_REQUESTED')
ORDER BY timestamp_created DESC;

-- View: Pending Client Reviews
CREATE OR ALTER VIEW v_pending_client_reviews AS
SELECT 
    proposal_id,
    client_id,
    decision_status,
    initiator,
    timestamp_created,
    comments
FROM approval_decisions
WHERE decision_status IN ('RM_APPROVED', 'RM_MODIFICATION_REQUESTED')
ORDER BY timestamp_created DESC;

-- View: Pending RM Client Submissions
CREATE OR ALTER VIEW v_pending_rm_client_submissions AS
SELECT 
    submission_id,
    client_id,
    client_name,
    suggestion_data,
    submission_status,
    timestamp_created
FROM client_submissions
WHERE submission_status = 'CLIENT_SUBMITTED'
ORDER BY timestamp_created DESC;

-- View: Complete Approval Workflow
CREATE OR ALTER VIEW v_approval_workflow AS
SELECT 
    proposal_id,
    client_id,
    decision_status,
    actor_name,
    action_type,
    timestamp_action,
    action_details
FROM approval_workflow_audit
ORDER BY proposal_id, timestamp_action ASC;

-- ==================== STORED PROCEDURES ====================

-- Procedure: Get complete proposal workflow
CREATE OR ALTER PROCEDURE sp_get_proposal_workflow
    @proposal_id NVARCHAR(100)
AS
BEGIN
    SELECT 
        id,
        proposal_id,
        client_id,
        decision_status,
        initiator,
        reviewer,
        comments,
        decision_type,
        timestamp_created
    FROM approval_decisions
    WHERE proposal_id = @proposal_id
    ORDER BY timestamp_created ASC;
END;

-- Procedure: Get client pending proposals
CREATE OR ALTER PROCEDURE sp_get_client_pending_proposals
    @client_id NVARCHAR(50)
AS
BEGIN
    SELECT 
        proposal_id,
        scenario_id,
        initiator,
        decision_status,
        comments,
        timestamp_created
    FROM approval_decisions
    WHERE client_id = @client_id 
    AND decision_type = 'RM_DECISION'
    AND decision_status IN ('RM_APPROVED', 'RM_MODIFICATION_REQUESTED')
    ORDER BY timestamp_created DESC;
END;

-- Procedure: Finalize approval decision
CREATE OR ALTER PROCEDURE sp_finalize_approval
    @proposal_id NVARCHAR(100),
    @rm_name NVARCHAR(100)
AS
BEGIN
    UPDATE approval_decisions
    SET decision_status = 'FINALIZED',
        reviewer = @rm_name,
        timestamp_modified = GETDATE()
    WHERE proposal_id = @proposal_id;
END;
