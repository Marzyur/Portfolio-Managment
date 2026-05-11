"""
Quantica Audit Database Module
Handles all interactions with Azure SQL for compliance audit trail
Uses pymssql instead of pyodbc (no ODBC driver required)
"""
import pymssql
import json
from datetime import datetime
import os

class AuditDatabase:
    """Azure SQL database handler for Quantica audit trail"""
    
    def __init__(self, server=None, database=None, username=None, password=None):
        """
        Initialize database connection
        
        Args:
            server: SQL server name (e.g., quantica-sql-9308.database.windows.net)
            database: Database name (e.g., quantica_audit)
            username: SQL admin user
            password: SQL admin password
        """
        self.server = server or os.getenv("SQL_SERVER", "quantica-sql-9308.database.windows.net")
        self.database = database or os.getenv("SQL_DATABASE", "quantica_audit")
        self.username = username or os.getenv("SQL_USERNAME", "sqladmin")
        self.password = password or os.getenv("SQL_PASSWORD", "Quantica@2026!Pass")
        self.connection_string = None
        self.connection = None
    
    def connect(self):
        """Establish connection to Azure SQL"""
        try:
            # Using pymssql for direct connection (no ODBC driver needed)
            self.connection = pymssql.connect(
                server=self.server,
                user=self.username,
                password=self.password,
                database=self.database,
                timeout=30,
                tds_version='7.2'
            )
            print(f"✓ Connected to Azure SQL: {self.server}/{self.database}")
            return True
        except pymssql.Error as e:
            print(f"✗ Database connection failed: {e}")
            return False
        except Exception as e:
            print(f"✗ Unexpected error: {e}")
            return False
    
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("✓ Disconnected from database")
    
    def log_breach(self, breach_data):
        """Log detected portfolio breach to database"""
        try:
            cursor = self.connection.cursor()
            query = """
                INSERT INTO portfolio_breaches 
                (client_id, client_name, profile, asset_type, current_allocation, 
                 benchmark_allocation, drift_pct, severity)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                breach_data['client_id'],
                breach_data['client_name'],
                breach_data['profile'],
                breach_data['asset_type'],
                breach_data['current_allocation'],
                breach_data['benchmark_allocation'],
                breach_data['drift_pct'],
                breach_data['severity']
            ))
            self.connection.commit()
            print(f"✓ Breach logged for {breach_data['client_name']}")
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging breach: {e}")
            return None
    
    def log_scenario(self, scenario_data, breach_id):
        """Log generated rebalancing scenario"""
        try:
            cursor = self.connection.cursor()
            trades_json = json.dumps(scenario_data.get('trades', []))
            
            query = """
                INSERT INTO rebalancing_scenarios 
                (breach_id, client_id, scenario_type, turnover_pct, 
                 estimated_tax_impact, trades_json)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                breach_id,
                scenario_data.get('client_id'),
                scenario_data['scenario_type'],
                scenario_data['total_turnover'],
                scenario_data['estimated_tax_impact'],
                trades_json
            ))
            self.connection.commit()
            print(f"✓ Scenario {scenario_data['scenario_type']} logged")
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging scenario: {e}")
            return None
    
    def log_compliance_check(self, scenario_id, flags):
        """Log compliance check results"""
        try:
            cursor = self.connection.cursor()
            for flag in flags:
                query = """
                    INSERT INTO compliance_checks 
                    (scenario_id, check_type, severity, message, passed)
                    VALUES (%s, %s, %s, %s, %s)
                """
                cursor.execute(query, (
                    scenario_id,
                    flag.get('rule', 'UNKNOWN'),
                    flag.get('severity', 'INFO'),
                    flag.get('message', ''),
                    0 if flag.get('severity') == 'WARNING' else 1
                ))
            self.connection.commit()
            print(f"✓ Compliance checks logged for scenario {scenario_id}")
        except Exception as e:
            print(f"✗ Error logging compliance checks: {e}")
    
    def log_rm_approval(self, scenario_id, breach_id, client_id, approval_data):
        """Log RM approval decision"""
        try:
            cursor = self.connection.cursor()
            query = """
                INSERT INTO rm_approvals 
                (scenario_id, breach_id, client_id, rm_name, approval_status, 
                 approval_comments)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                scenario_id,
                breach_id,
                client_id,
                approval_data.get('rm_name', 'Unknown RM'),
                approval_data.get('status', 'APPROVED'),
                approval_data.get('comments', '')
            ))
            self.connection.commit()
            print(f"✓ Approval decision logged: {approval_data['status']}")
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging approval: {e}")
            return None
    
    def log_client_communication(self, client_id, breach_id, scenario_id, comm_data):
        """Log draft client communication"""
        try:
            cursor = self.connection.cursor()
            query = """
                INSERT INTO client_communications 
                (client_id, breach_id, scenario_id, subject, body, status, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                client_id,
                breach_id,
                scenario_id,
                comm_data.get('subject', ''),
                comm_data.get('body', ''),
                comm_data.get('status', 'DRAFT'),
                comm_data.get('created_by', 'System')
            ))
            self.connection.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging communication: {e}")
            return None
    
    def log_action(self, action_type, entity_type, entity_id, user_info, description):
        """Log general audit action"""
        try:
            cursor = self.connection.cursor()
            query = """
                INSERT INTO audit_log 
                (action_type, entity_type, entity_id, user_id, user_name, description)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                action_type,
                entity_type,
                entity_id,
                user_info.get('user_id', 'SYSTEM'),
                user_info.get('user_name', 'System'),
                description
            ))
            self.connection.commit()
        except Exception as e:
            print(f"✗ Error logging action: {e}")
    
    # ==================== APPROVAL DECISION STORAGE ====================
    
    def log_approval_decision(self, decision_data):
        """
        Log approval decision (RM approve/reject/modify scenarios)
        
        Args:
            decision_data: {
                'proposal_id': 'SYS-0-C001',
                'scenario_id': 0,
                'client_id': 'C001',
                'rm_name': 'Jane Smith',
                'status': 'RM_APPROVED',
                'comments': 'Suitable for your profile',
                'timestamp': '2026-04-28T...'
            }
        """
        try:
            cursor = self.connection.cursor()
            query = """
                INSERT INTO approval_decisions 
                (proposal_id, scenario_id, client_id, initiator, reviewer, 
                 decision_status, comments, decision_type, timestamp_created)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                decision_data.get('proposal_id'),
                decision_data.get('scenario_id'),
                decision_data.get('client_id'),
                'SYSTEM',
                decision_data.get('rm_name', 'Unknown'),
                decision_data.get('status'),
                decision_data.get('comments', ''),
                'RM_DECISION',
                decision_data.get('timestamp', datetime.now().isoformat())
            ))
            self.connection.commit()
            print(f"✓ Approval decision logged: {decision_data['status']}")
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging approval decision: {e}")
            return None
    
    def log_client_response(self, response_data):
        """
        Log client response to proposal (accept/reject/modify)
        
        Args:
            response_data: {
                'proposal_id': 'SYS-0-C001',
                'client_id': 'C001',
                'client_name': 'John Doe',
                'action': 'CLIENT_ACCEPTED',
                'comments': 'I like this approach',
                'timestamp': '2026-04-28T...'
            }
        """
        try:
            cursor = self.connection.cursor()
            query = """
                INSERT INTO approval_decisions 
                (proposal_id, client_id, initiator, reviewer, decision_status, 
                 comments, decision_type, timestamp_created)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                response_data.get('proposal_id'),
                response_data.get('client_id'),
                response_data.get('client_name', 'Unknown'),
                'SYSTEM',
                response_data.get('action'),
                response_data.get('comments', ''),
                'CLIENT_DECISION',
                response_data.get('timestamp', datetime.now().isoformat())
            ))
            self.connection.commit()
            print(f"✓ Client response logged: {response_data['action']}")
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging client response: {e}")
            return None
    
    def log_client_submission(self, submission_data):
        """
        Log client-submitted suggestion
        
        Args:
            submission_data: {
                'submission_id': 'CLI-C001-12345',
                'client_id': 'C001',
                'client_name': 'John Doe',
                'suggestion_data': {...},
                'status': 'CLIENT_SUBMITTED',
                'timestamp': '2026-04-28T...'
            }
        """
        try:
            cursor = self.connection.cursor()
            suggestion_json = json.dumps(submission_data.get('suggestion_data', {}))
            
            query = """
                INSERT INTO client_submissions 
                (submission_id, client_id, client_name, suggestion_data, 
                 submission_status, timestamp_created)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                submission_data.get('submission_id'),
                submission_data.get('client_id'),
                submission_data.get('client_name', 'Unknown'),
                suggestion_json,
                submission_data.get('status', 'CLIENT_SUBMITTED'),
                submission_data.get('timestamp', datetime.now().isoformat())
            ))
            self.connection.commit()
            print(f"✓ Client submission logged: {submission_data.get('submission_id')}")
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging client submission: {e}")
            return None
    
    def log_rm_response_to_client(self, response_data):
        """
        Log RM response to client submission
        
        Args:
            response_data: {
                'submission_id': 'CLI-C001-12345',
                'client_id': 'C001',
                'rm_name': 'Jane Smith',
                'action': 'RM_ACCEPTED_CLIENT_SUGGESTION',
                'comments': 'Great thinking!',
                'timestamp': '2026-04-28T...'
            }
        """
        try:
            cursor = self.connection.cursor()
            query = """
                INSERT INTO approval_decisions 
                (proposal_id, client_id, initiator, reviewer, decision_status, 
                 comments, decision_type, timestamp_created)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                response_data.get('submission_id'),
                response_data.get('client_id'),
                'SYSTEM',
                response_data.get('rm_name', 'Unknown'),
                response_data.get('action'),
                response_data.get('comments', ''),
                'RM_RESPONSE_TO_CLIENT',
                response_data.get('timestamp', datetime.now().isoformat())
            ))
            self.connection.commit()
            print(f"✓ RM response logged: {response_data['action']}")
            return cursor.lastrowid
        except Exception as e:
            print(f"✗ Error logging RM response: {e}")
            return None
    
    def get_approval_workflow(self, proposal_id):
        """Get complete approval workflow for a proposal"""
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT * FROM approval_decisions 
                WHERE proposal_id = %s 
                ORDER BY timestamp_created ASC
            """
            cursor.execute(query, (proposal_id,))
            columns = [column[0] for column in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            return results
        except Exception as e:
            print(f"✗ Error fetching workflow: {e}")
            return []
    
    def get_client_pending_proposals(self, client_id):
        """Get pending proposals for a client"""
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT * FROM approval_decisions 
                WHERE client_id = %s AND decision_type = 'RM_DECISION' 
                AND decision_status IN ('RM_APPROVED', 'RM_MODIFICATION_REQUESTED')
                ORDER BY timestamp_created DESC
            """
            cursor.execute(query, (client_id,))
            columns = [column[0] for column in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            return results
        except Exception as e:
            print(f"✗ Error fetching pending proposals: {e}")
            return []
    
    def get_rm_pending_client_submissions(self):
        """Get all client submissions awaiting RM review"""
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT * FROM client_submissions 
                WHERE submission_status = 'CLIENT_SUBMITTED'
                ORDER BY timestamp_created DESC
            """
            cursor.execute(query)
            columns = [column[0] for column in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            return results
        except Exception as e:
            print(f"✗ Error fetching client submissions: {e}")
            return []
    
    def get_client_approval_history(self, client_id, limit=10):
        """Retrieve approval history for a client"""
        try:
            cursor = self.connection.cursor()
            # Note: pymssql uses LIMIT instead of TOP
            query = f"""
                SELECT 
                    ra.approval_id, ra.scenario_id, ra.breach_id,
                    rs.scenario_type, pb.asset_type, pb.drift_pct,
                    ra.approval_status, ra.rm_name, ra.approved_at, ra.approval_comments
                FROM rm_approvals ra
                JOIN rebalancing_scenarios rs ON ra.scenario_id = rs.scenario_id
                JOIN portfolio_breaches pb ON ra.breach_id = pb.breach_id
                WHERE ra.client_id = %s
                ORDER BY ra.approved_at DESC
                LIMIT {limit}
            """
            cursor.execute(query, (client_id,))
            rows = cursor.fetchall()
            
            history = []
            for row in rows:
                history.append({
                    'approval_id': row[0],
                    'scenario_id': row[1],
                    'breach_id': row[2],
                    'scenario_type': row[3],
                    'asset_type': row[4],
                    'drift_pct': row[5],
                    'status': row[6],
                    'rm_name': row[7],
                    'approved_at': str(row[8]),
                    'comments': row[9]
                })
            
            return history
        except Exception as e:
            print(f"✗ Error retrieving approval history: {e}")
            return []
    
    def get_pending_approvals(self):
        """Get all pending RM approvals"""
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT 
                    ra.approval_id, ra.client_id, pb.client_name, 
                    rs.scenario_type, ra.scenario_id, ra.breach_id
                FROM rm_approvals ra
                JOIN portfolio_breaches pb ON ra.breach_id = pb.breach_id
                JOIN rebalancing_scenarios rs ON ra.scenario_id = rs.scenario_id
                WHERE ra.approval_status = 'PENDING'
                ORDER BY ra.approved_at DESC
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            
            pending = []
            for row in rows:
                pending.append({
                    'approval_id': row[0],
                    'client_id': row[1],
                    'client_name': row[2],
                    'scenario_type': row[3],
                    'scenario_id': row[4],
                    'breach_id': row[5]
                })
            
            return pending
        except Exception as e:
            print(f"✗ Error retrieving pending approvals: {e}")
            return []
