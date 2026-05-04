"""
Agent 4 Enhanced: Approval Engine with Azure AI Projects Orchestration
"""
from datetime import datetime
import logging
import json
from enum import Enum

logger = logging.getLogger(__name__)


class DecisionStatus(Enum):
    """Approval workflow statuses"""
    PENDING = "PENDING"
    RM_APPROVED = "RM_APPROVED"
    RM_REJECTED = "RM_REJECTED"
    RM_MODIFICATION_REQUESTED = "RM_MODIFICATION_REQUESTED"
    CLIENT_SUBMITTED = "CLIENT_SUBMITTED"
    CLIENT_ACCEPTED = "CLIENT_ACCEPTED"
    CLIENT_REJECTED = "CLIENT_REJECTED"
    CLIENT_MODIFICATION_SUGGESTED = "CLIENT_MODIFICATION_SUGGESTED"
    RM_ACCEPTED_CLIENT_SUGGESTION = "RM_ACCEPTED_CLIENT_SUGGESTION"
    RM_REJECTED_CLIENT_SUGGESTION = "RM_REJECTED_CLIENT_SUGGESTION"
    FINALIZED = "FINALIZED"


class OrchestratedApprovalEngine:
    """
    Manages approval workflow with orchestration support.
    Handles RM approvals, client responses, bidirectional workflow.
    """
    
    def __init__(self, audit_db=None):
        self.audit_db = audit_db
        self.decision_history = []
        self.proposals = {}
        self.client_submissions = {}
        self.task_history = []
    
    # ================== RM APPROVAL ACTIONS ==================
    
    def rm_approve_scenario(self, scenario_id, breach_id, client_id, rm_name, comments=""):
        """RM approves scenario"""
        decision = {
            'proposal_id': f"SYS-{scenario_id}-{client_id}",
            'scenario_id': scenario_id,
            'breach_id': breach_id,
            'client_id': client_id,
            'initiator': 'SYSTEM',
            'reviewer': rm_name,
            'status': DecisionStatus.RM_APPROVED.value,
            'comments': comments,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'RM_APPROVAL'
        }
        
        self.decision_history.append(decision)
        self.proposals[decision['proposal_id']] = decision
        # ✅ Save to DB if available
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")

        self._log_task('RM_APPROVAL', rm_name, {'status': 'approved'})
        decision['next_step'] = "CLIENT_REVIEW"
        decision['current_owner'] = "CLIENT"
        

        
        logger.info(f"✓ RM {rm_name} approved scenario {scenario_id}")
        return decision
    
    def get_rm_dashboard(self):
        return {
            "approved": [d for d in self.decision_history if d['status'] == "RM_APPROVED"],
            "pending_client": [d for d in self.decision_history if d.get('next_step') == "CLIENT_REVIEW"],
            "client_submissions": self.get_pending_rm_client_submissions()
        }

    def get_client_dashboard(self, client_id):
        return [
            d for d in self.decision_history
            if d.get('client_id') == client_id
            and d.get('next_step') == "CLIENT_REVIEW"
        ]
    def rm_reject_scenario(self, scenario_id, breach_id, client_id, rm_name, reason=""):
        """RM rejects scenario"""
        decision = {
            'proposal_id': f"SYS-{scenario_id}-{client_id}",
            'scenario_id': scenario_id,
            'breach_id': breach_id,
            'client_id': client_id,
            'initiator': 'SYSTEM',
            'reviewer': rm_name,
            'status': DecisionStatus.RM_REJECTED.value,
            'reason': reason,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'RM_REJECTION'
        }
        
        self.decision_history.append(decision)
        self.proposals[decision['proposal_id']] = decision
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")

        self._log_task('RM_REJECTION', rm_name, {'status': 'rejected'})
        
        logger.info(f"✓ RM {rm_name} rejected scenario {scenario_id}")
        return decision
    
    def rm_modify_scenario(self, scenario_id, breach_id, client_id, rm_name, modifications):
        """RM modifies scenario"""
        decision = {
            'proposal_id': f"SYS-{scenario_id}-{client_id}",
            'scenario_id': scenario_id,
            'breach_id': breach_id,
            'client_id': client_id,
            'initiator': 'SYSTEM',
            'modifier': rm_name,
            'modifications': modifications,
            'status': DecisionStatus.RM_MODIFICATION_REQUESTED.value,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'RM_MODIFICATION',
            'sent_to_client': True
        }
        
        self.decision_history.append(decision)
        self.proposals[decision['proposal_id']] = decision
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")

        self._log_task('RM_MODIFICATION', rm_name, {'status': 'modified'})
        
        logger.info(f"✓ RM {rm_name} modified scenario {scenario_id}")
        return decision
    
    # ================== CLIENT ACTIONS ==================
    
    def client_accept_proposal(self, proposal_id, client_id, client_name, comments=""):
        """Client accepts proposal"""
        decision = {
            'proposal_id': proposal_id,
            'client_id': client_id,
            'client_name': client_name,
            'status': DecisionStatus.CLIENT_ACCEPTED.value,
            'comments': comments,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'CLIENT_ACCEPTANCE'
        }
        
        self.decision_history.append(decision)
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")


        self._log_task('CLIENT_ACCEPTANCE', client_name, {'status': 'accepted'})
        decision['next_step'] = "FINALIZATION"
        decision['current_owner'] = "SYSTEM"
        
        logger.info(f"✓ Client {client_name} accepted proposal")
        return decision
    
    def client_reject_proposal(self, proposal_id, client_id, client_name, reason=""):
        """Client rejects proposal"""
        decision = {
            'proposal_id': proposal_id,
            'client_id': client_id,
            'client_name': client_name,
            'status': DecisionStatus.CLIENT_REJECTED.value,
            'reason': reason,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'CLIENT_REJECTION'
        }
        
        self.decision_history.append(decision)
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")

        self._log_task('CLIENT_REJECTION', client_name, {'status': 'rejected'})
        
        logger.info(f"✓ Client {client_name} rejected proposal")
        return decision
    
    def client_submit_suggestion(self, client_id, client_name, suggestion_data):
        """Client submits own suggestion"""
        submission_id = f"CLI-{client_id}-{datetime.now().timestamp()}"
        
        decision = {
            'submission_id': submission_id,
            'client_id': client_id,
            'client_name': client_name,
            'initiator': 'CLIENT',
            'suggestion_data': suggestion_data,
            'status': DecisionStatus.CLIENT_SUBMITTED.value,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'CLIENT_SUBMISSION',
            'awaiting_rm_review': True
        }
        
        self.decision_history.append(decision)
        self.client_submissions[submission_id] = decision
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")
                
        self._log_task('CLIENT_SUBMISSION', client_name, {'status': 'submitted'})
        
        logger.info(f"✓ Client {client_name} submitted suggestion")
        return decision
    
    # ================== RM RESPONSE TO CLIENT SUBMISSIONS ==================
    
    def rm_accept_client_suggestion(self, submission_id, client_id, rm_name, comments=""):
        """RM accepts client suggestion"""
        decision = {
            'submission_id': submission_id,
            'client_id': client_id,
            'reviewer': rm_name,
            'status': DecisionStatus.RM_ACCEPTED_CLIENT_SUGGESTION.value,
            'comments': comments,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'RM_ACCEPTS_CLIENT'
        }
        
        self.decision_history.append(decision)
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")
        self._log_task('RM_ACCEPTS_CLIENT', rm_name, {'status': 'accepted'})
        
        logger.info(f"✓ RM {rm_name} accepted client suggestion")
        return decision
    
    def rm_reject_client_suggestion(self, submission_id, client_id, rm_name, reason=""):
        """RM rejects client suggestion"""
        decision = {
            'submission_id': submission_id,
            'client_id': client_id,
            'reviewer': rm_name,
            'status': DecisionStatus.RM_REJECTED_CLIENT_SUGGESTION.value,
            'reason': reason,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'RM_REJECTS_CLIENT'
        }
        
        self.decision_history.append(decision)
        if self.audit_db:
            try:
                self.audit_db.save_decision(decision)
            except Exception as e:
                logger.warning(f"DB save failed: {e}")
        self._log_task('RM_REJECTS_CLIENT', rm_name, {'status': 'rejected'})
        
        logger.info(f"✓ RM {rm_name} rejected client suggestion")
        return decision
    
    # ================== UTILITY METHODS ==================
    
    def get_pending_rm_reviews(self):
        """Get pending scenarios awaiting RM review"""
        return [d for d in self.decision_history if d['status'] == DecisionStatus.PENDING.value]
    
    def get_pending_client_reviews(self, client_id):
        """Get pending proposals awaiting client review"""
        return [d for d in self.decision_history 
                if d.get('client_id') == client_id and d['status'] == DecisionStatus.RM_APPROVED.value]
    
    def get_pending_rm_client_submissions(self):
        """Get client submissions awaiting RM review"""
        return [d for d in self.decision_history if d['status'] == DecisionStatus.CLIENT_SUBMITTED.value]
    
    def get_proposal_workflow(self, proposal_id):
        """Get complete workflow for a proposal"""
        return [d for d in self.decision_history if d.get('proposal_id') == proposal_id]
    
    def finalize_decision(self, proposal_id, rm_name, status="FINALIZED"):
        """Finalize and close a decision"""
        decision = {
            'proposal_id': proposal_id,
            'finalized_by': rm_name,
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'action_type': 'FINALIZATION'
        }
        
        self.decision_history.append(decision)
        self._log_task('FINALIZATION', rm_name, {'status': status})
        
        logger.info(f"✓ Proposal {proposal_id} finalized")
        return decision
    
    def _log_task(self, action, user, details):
        """Log workflow task"""
        task = {
            'timestamp': datetime.now().isoformat(),
            'action': action,
            'user': user,
            'details': details
        }
        self.task_history.append(task)
    
    def get_decision_summary(self):
        """Get summary of all decisions"""
        return {
            'total_decisions': len(self.decision_history),
            'approved': len([d for d in self.decision_history if d['status'] == DecisionStatus.RM_APPROVED.value]),
            'rejected': len([d for d in self.decision_history if d['status'] == DecisionStatus.RM_REJECTED.value]),
            'client_accepted': len([d for d in self.decision_history if d['status'] == DecisionStatus.CLIENT_ACCEPTED.value]),
            'client_rejected': len([d for d in self.decision_history if d['status'] == DecisionStatus.CLIENT_REJECTED.value]),
            'decisions': self.decision_history
        }
    
    def export_decision_history(self, filename="approval_workflow.json"):
        """Export decision history to JSON"""
        try:
            with open(filename, 'w') as f:
                json.dump({
                    'exported_at': datetime.now().isoformat(),
                    'total_decisions': len(self.decision_history),
                    'decisions': self.decision_history,
                    'task_history': self.task_history
                }, f, indent=2)
            logger.info(f"✓ Decision history exported to {filename}")
        except Exception as e:
            logger.error(f"Failed to export decision history: {e}")
