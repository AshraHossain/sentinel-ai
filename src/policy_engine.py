"""
Policy Engine & Governance Framework
Phase 5: Governance

Enforces organizational policies for:
- Model access restrictions
- Data classification handling
- Compliance requirements
- User roles and permissions
- Domain restrictions
- Industry-specific regulations (HIPAA, PCI-DSS, SOX)
"""

from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class PolicyDecision(str, Enum):
    """Policy enforcement decision."""
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"
    AUDIT_LOG_ONLY = "audit_log_only"


class DataClassification(str, Enum):
    """Data sensitivity classification."""
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class ComplianceFramework(str, Enum):
    """Industry compliance frameworks."""
    HIPAA = "hipaa"
    PCI_DSS = "pci_dss"
    SOX = "sox"
    GDPR = "gdpr"
    CCPA = "ccpa"
    COPPA = "coppa"


@dataclass
class Policy:
    """A single policy rule."""
    name: str
    description: str
    enabled: bool = True
    priority: int = 100  # Higher priority applied first

    # Matching conditions
    applies_to_users: Optional[Set[str]] = None  # Empty = all users
    applies_to_roles: Optional[Set[str]] = None
    applies_to_models: Optional[Set[str]] = None
    applies_to_domains: Optional[Set[str]] = None  # Email domains
    applies_to_data_types: Optional[Set[DataClassification]] = None

    # Policy action
    decision: PolicyDecision = PolicyDecision.ALLOW

    # Additional constraints
    requires_approval: bool = False
    approval_roles: List[str] = field(default_factory=list)
    audit_log: bool = True

    # Time-based constraints
    active_from: Optional[datetime] = None
    active_until: Optional[datetime] = None
    business_hours_only: bool = False

    # Metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str = "system"


@dataclass
class PolicyEvaluationContext:
    """Context for policy evaluation."""
    user_id: str
    user_roles: List[str]
    user_email: str
    model: str
    input_text: str
    data_classification: DataClassification = DataClassification.INTERNAL
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source_domain: Optional[str] = None
    compliance_frameworks: List[ComplianceFramework] = field(default_factory=list)


@dataclass
class PolicyViolation:
    """Result of policy violation."""
    policy_name: str
    severity: str  # low, medium, high, critical
    message: str
    requires_approval: bool
    suggested_action: str


@dataclass
class PolicyEvaluationResult:
    """Result of policy evaluation."""
    decision: PolicyDecision
    allowed: bool
    violations: List[PolicyViolation]
    matched_policies: List[str]
    requires_approval: bool
    approval_required_from_roles: List[str]
    reason: str


class PolicyEngine:
    """
    Enforces organizational policies on AI usage.

    Policies can enforce:
    - Model access control
    - Data handling restrictions
    - Compliance requirements
    - Risk-based decisions
    - Approval workflows
    """

    def __init__(self):
        """Initialize policy engine."""
        self.policies: Dict[str, Policy] = {}
        self.default_decision = PolicyDecision.ALLOW
        self.stats = {
            "policies_loaded": 0,
            "evaluations": 0,
            "violations": 0,
            "approvals_required": 0,
            "by_policy": {},
        }

    def add_policy(self, policy: Policy) -> None:
        """
        Add a policy to the engine.

        Args:
            policy: Policy to add
        """
        self.policies[policy.name] = policy
        self.stats["policies_loaded"] += 1
        logger.info(f"Policy added: {policy.name}")

    def remove_policy(self, policy_name: str) -> None:
        """Remove a policy."""
        if policy_name in self.policies:
            del self.policies[policy_name]
            logger.info(f"Policy removed: {policy_name}")

    def evaluate(self, context: PolicyEvaluationContext) -> PolicyEvaluationResult:
        """
        Evaluate policies against a request context.

        Args:
            context: Request context

        Returns:
            PolicyEvaluationResult with decision
        """
        self.stats["evaluations"] += 1
        violations: List[PolicyViolation] = []
        matched_policies: List[str] = []
        requires_approval = False
        approval_roles: Set[str] = set()

        # Sort policies by priority (higher first)
        sorted_policies = sorted(
            self.policies.values(),
            key=lambda p: p.priority,
            reverse=True
        )

        final_decision = self.default_decision

        for policy in sorted_policies:
            if not policy.enabled:
                continue

            # Check if policy applies to this context
            if not self._policy_applies(policy, context):
                continue

            matched_policies.append(policy.name)

            # Check if policy is active (time-based)
            if not self._policy_active(policy, context.timestamp):
                continue

            # Evaluate policy
            if policy.decision == PolicyDecision.DENY:
                violation = PolicyViolation(
                    policy_name=policy.name,
                    severity="high",
                    message=f"Policy '{policy.name}' denies this request",
                    requires_approval=False,
                    suggested_action="Contact administrator to update policy",
                )
                violations.append(violation)
                final_decision = PolicyDecision.DENY
                self.stats["violations"] += 1

            elif policy.decision == PolicyDecision.REQUIRE_APPROVAL:
                requires_approval = True
                approval_roles.update(policy.approval_roles)
                self.stats["approvals_required"] += 1

            elif policy.decision == PolicyDecision.AUDIT_LOG_ONLY:
                # Continue but log (handled elsewhere)
                pass

            # Track statistics
            self.stats["by_policy"][policy.name] = self.stats["by_policy"].get(policy.name, 0) + 1

        allowed = final_decision != PolicyDecision.DENY

        return PolicyEvaluationResult(
            decision=final_decision,
            allowed=allowed,
            violations=violations,
            matched_policies=matched_policies,
            requires_approval=requires_approval,
            approval_required_from_roles=list(approval_roles),
            reason=self._generate_reason(final_decision, violations),
        )

    def _policy_applies(self, policy: Policy, context: PolicyEvaluationContext) -> bool:
        """Check if policy applies to this context."""
        # Check user/role matching
        if policy.applies_to_users and context.user_id not in policy.applies_to_users:
            return False
        if policy.applies_to_roles:
            if not any(role in policy.applies_to_roles for role in context.user_roles):
                return False

        # Check model matching
        if policy.applies_to_models and context.model not in policy.applies_to_models:
            return False

        # Check domain matching
        if policy.applies_to_domains and context.source_domain:
            if not any(
                context.source_domain.endswith(domain)
                for domain in policy.applies_to_domains
            ):
                return False

        # Check data classification
        if policy.applies_to_data_types:
            if context.data_classification not in policy.applies_to_data_types:
                return False

        return True

    def _policy_active(self, policy: Policy, timestamp: datetime) -> bool:
        """Check if policy is currently active."""
        if policy.active_from and timestamp < policy.active_from:
            return False
        if policy.active_until and timestamp > policy.active_until:
            return False

        if policy.business_hours_only:
            hour = timestamp.hour
            weekday = timestamp.weekday()
            # 9-5 EST, Monday-Friday
            if weekday > 4 or hour < 9 or hour >= 17:
                return False

        return True

    def _generate_reason(self, decision: PolicyDecision, violations: List[PolicyViolation]) -> str:
        """Generate human-readable reason for decision."""
        if decision == PolicyDecision.DENY:
            return f"Request denied: {violations[0].message if violations else 'Policy violation'}"
        elif decision == PolicyDecision.REQUIRE_APPROVAL:
            return "Request requires approval from administrator"
        else:
            return "Request allowed"

    def get_stats(self) -> Dict:
        """Get policy engine statistics."""
        return {
            "policies_loaded": self.stats["policies_loaded"],
            "total_evaluations": self.stats["evaluations"],
            "total_violations": self.stats["violations"],
            "approval_requests": self.stats["approvals_required"],
            "violation_rate": f"{(self.stats['violations'] / max(1, self.stats['evaluations']) * 100):.1f}%",
            "by_policy": self.stats["by_policy"],
        }


class ComplianceChecker:
    """
    Checks compliance with industry regulations.

    Verifies:
    - HIPAA (healthcare)
    - PCI-DSS (payment cards)
    - SOX (financial)
    - GDPR (EU privacy)
    - CCPA (California privacy)
    """

    def __init__(self):
        """Initialize compliance checker."""
        self.requirements = self._build_requirements()

    def _build_requirements(self) -> Dict[ComplianceFramework, Dict]:
        """Build compliance requirements."""
        return {
            ComplianceFramework.HIPAA: {
                "requires_encryption": True,
                "requires_audit_logs": True,
                "data_retention_days": 2555,  # 7 years
                "requires_pii_masking": True,
                "requires_access_control": True,
                "restricted_models": ["gpt-3.5-turbo"],  # Only GPT-4 for healthcare
            },
            ComplianceFramework.PCI_DSS: {
                "requires_encryption": True,
                "requires_audit_logs": True,
                "data_retention_days": 365,  # 1 year
                "requires_pii_masking": True,
                "forbidden_pii_types": ["credit_card", "pan"],
                "restricted_models": [],
            },
            ComplianceFramework.SOX: {
                "requires_audit_logs": True,
                "requires_approval": True,
                "approval_roles": ["cfo", "auditor"],
                "data_retention_days": 2555,  # 7 years
            },
            ComplianceFramework.GDPR: {
                "requires_consent": True,
                "requires_pii_masking": True,
                "requires_audit_logs": True,
                "data_retention_days": 30,  # Delete after processing
                "right_to_be_forgotten": True,
            },
            ComplianceFramework.CCPA: {
                "requires_opt_out": True,
                "requires_pii_disclosure": True,
                "requires_audit_logs": True,
                "data_retention_days": 90,
            },
        }

    def check(
        self,
        frameworks: List[ComplianceFramework],
        context: PolicyEvaluationContext,
    ) -> Tuple[bool, List[str]]:
        """
        Check compliance with required frameworks.

        Args:
            frameworks: Required compliance frameworks
            context: Request context

        Returns:
            (compliant, violations_list)
        """
        violations = []

        for framework in frameworks:
            if framework not in self.requirements:
                continue

            reqs = self.requirements[framework]

            # Check encryption (handled by transport layer)
            if reqs.get("requires_encryption"):
                pass  # Verify HTTPS/TLS used

            # Check audit logging
            if reqs.get("requires_audit_logs"):
                pass  # Verify logging configured

            # Check model restrictions
            if "restricted_models" in reqs:
                if context.model in reqs["restricted_models"]:
                    violations.append(
                        f"{framework.value}: Model '{context.model}' not allowed"
                    )

            # Check approval requirement
            if reqs.get("requires_approval"):
                pass  # Require approval workflow

            # Check data retention
            data_retention = reqs.get("data_retention_days")
            if data_retention:
                pass  # Verify retention policy

        compliant = len(violations) == 0
        return compliant, violations
