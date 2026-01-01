"""Human-in-the-loop approval system for dangerous operations."""

from dataclasses import dataclass
from typing import Optional, Callable, List
from enum import Enum
from core_types import PlanStep, ToolName


class RiskLevel(Enum):
    """Risk level for operations."""
    SAFE = "safe"  # No approval needed
    LOW = "low"  # Log but don't require approval
    MEDIUM = "medium"  # Recommend approval
    HIGH = "high"  # Require approval
    CRITICAL = "critical"  # Require approval with confirmation


@dataclass
class ApprovalRequest:
    """Request for human approval."""
    step: PlanStep
    risk_level: RiskLevel
    reason: str
    recommendations: List[str]
    auto_approve: bool = False


class ApprovalResult(Enum):
    """Result of approval request."""
    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"
    SKIPPED = "skipped"


@dataclass
class ApprovalResponse:
    """Response to approval request."""
    result: ApprovalResult
    modified_step: Optional[PlanStep] = None
    skip_future: bool = False  # Skip similar approvals in this session


class RiskAnalyzer:
    """Analyze risk level of operations."""

    # Dangerous commands/patterns
    DANGEROUS_COMMANDS = {
        'rm -rf': RiskLevel.CRITICAL,
        'dd if=': RiskLevel.CRITICAL,
        'mkfs': RiskLevel.CRITICAL,
        'format': RiskLevel.CRITICAL,
        '> /dev/': RiskLevel.CRITICAL,
        'sudo': RiskLevel.HIGH,
        'rm ': RiskLevel.HIGH,
        'del ': RiskLevel.HIGH,
        'DROP TABLE': RiskLevel.CRITICAL,
        'DROP DATABASE': RiskLevel.CRITICAL,
        'TRUNCATE': RiskLevel.HIGH,
        'chmod 777': RiskLevel.HIGH,
        'chmod -R': RiskLevel.MEDIUM,
    }

    # Network operations
    NETWORK_COMMANDS = {
        'curl': RiskLevel.MEDIUM,
        'wget': RiskLevel.MEDIUM,
        'nc ': RiskLevel.HIGH,
        'telnet': RiskLevel.HIGH,
    }

    # File operations on important files
    SENSITIVE_PATTERNS = [
        '/etc/',
        '/var/',
        '/usr/',
        'config',
        'password',
        'secret',
        'token',
        'key',
        '.env',
    ]

    @staticmethod
    def analyze_step(step: PlanStep) -> ApprovalRequest:
        """Analyze a step for risk.

        Args:
            step: Plan step to analyze

        Returns:
            ApprovalRequest with risk assessment
        """
        risk_level = RiskLevel.SAFE
        reasons = []
        recommendations = []

        # Analyze based on tool
        if step.tool == ToolName.BASH:
            command = step.arguments.get('command', '')
            risk, reason, rec = RiskAnalyzer._analyze_bash_command(command)
            if risk.value > risk_level.value:
                risk_level = risk
            if reason:
                reasons.append(reason)
            recommendations.extend(rec)

        elif step.tool == ToolName.WRITE_FILE:
            path = step.arguments.get('path', '')
            content = step.arguments.get('content', '')
            risk, reason, rec = RiskAnalyzer._analyze_file_write(path, content)
            if risk.value > risk_level.value:
                risk_level = risk
            if reason:
                reasons.append(reason)
            recommendations.extend(rec)

        elif step.tool == ToolName.WEB_SEARCH:
            # Web searches are generally safe
            risk_level = RiskLevel.LOW
            reasons.append("External web request")

        reason_text = "; ".join(reasons) if reasons else "Operation appears safe"

        return ApprovalRequest(
            step=step,
            risk_level=risk_level,
            reason=reason_text,
            recommendations=recommendations
        )

    @staticmethod
    def _analyze_bash_command(command: str) -> tuple:
        """Analyze bash command risk.

        Returns:
            (risk_level, reason, recommendations)
        """
        command_lower = command.lower()
        reasons = []
        recommendations = []
        risk_level = RiskLevel.SAFE

        # Check dangerous commands
        for pattern, risk in RiskAnalyzer.DANGEROUS_COMMANDS.items():
            if pattern.lower() in command_lower:
                risk_level = risk
                reasons.append(f"Contains dangerous command: {pattern}")
                recommendations.append(f"Review command carefully before executing")
                if risk == RiskLevel.CRITICAL:
                    recommendations.append("⚠️  This operation is IRREVERSIBLE")

        # Check network commands
        for pattern, risk in RiskAnalyzer.NETWORK_COMMANDS.items():
            if pattern.lower() in command_lower:
                if risk.value > risk_level.value:
                    risk_level = risk
                reasons.append(f"Network operation: {pattern}")
                recommendations.append("Verify destination is trusted")

        # Check for sensitive file paths
        for pattern in RiskAnalyzer.SENSITIVE_PATTERNS:
            if pattern in command_lower:
                if risk_level.value < RiskLevel.MEDIUM.value:
                    risk_level = RiskLevel.MEDIUM
                reasons.append(f"Accesses sensitive path: {pattern}")
                recommendations.append("Verify file path is correct")

        # Check for wildcards with dangerous commands
        if '*' in command and any(cmd in command_lower for cmd in ['rm', 'del', 'delete']):
            risk_level = RiskLevel.HIGH
            reasons.append("Wildcard deletion")
            recommendations.append("⚠️  Wildcard may match unintended files")

        reason = "; ".join(reasons) if reasons else None
        return risk_level, reason, recommendations

    @staticmethod
    def _analyze_file_write(path: str, content: str) -> tuple:
        """Analyze file write risk.

        Returns:
            (risk_level, reason, recommendations)
        """
        reasons = []
        recommendations = []
        risk_level = RiskLevel.SAFE

        # Check if overwriting existing important file
        for pattern in RiskAnalyzer.SENSITIVE_PATTERNS:
            if pattern in path.lower():
                risk_level = RiskLevel.MEDIUM
                reasons.append(f"Writing to sensitive location: {pattern}")
                recommendations.append("Verify you want to modify this file")

        # Check content for sensitive data
        content_lower = content.lower()
        sensitive_keywords = ['password', 'secret', 'token', 'api_key', 'private_key']
        for keyword in sensitive_keywords:
            if keyword in content_lower:
                if risk_level.value < RiskLevel.MEDIUM.value:
                    risk_level = RiskLevel.MEDIUM
                reasons.append(f"Content contains: {keyword}")
                recommendations.append("⚠️  Ensure sensitive data is properly secured")

        reason = "; ".join(reasons) if reasons else None
        return risk_level, reason, recommendations


class ApprovalManager:
    """Manage human-in-the-loop approvals."""

    def __init__(self,
                 auto_approve_safe: bool = True,
                 auto_approve_low: bool = True,
                 require_approval_medium: bool = True,
                 require_approval_high: bool = True,
                 require_approval_critical: bool = True):
        """Initialize approval manager.

        Args:
            auto_approve_safe: Auto-approve safe operations
            auto_approve_low: Auto-approve low-risk operations
            require_approval_medium: Require approval for medium risk
            require_approval_high: Require approval for high risk
            require_approval_critical: Require approval for critical risk
        """
        self.auto_approve_safe = auto_approve_safe
        self.auto_approve_low = auto_approve_low
        self.require_approval_medium = require_approval_medium
        self.require_approval_high = require_approval_high
        self.require_approval_critical = require_approval_critical

        self.skip_patterns = set()  # Patterns to skip in this session
        self.approval_callback: Optional[Callable] = None

    def set_approval_callback(self, callback: Callable):
        """Set callback for requesting approval.

        Args:
            callback: Function(ApprovalRequest) -> ApprovalResponse
        """
        self.approval_callback = callback

    async def request_approval(self, step: PlanStep) -> ApprovalResponse:
        """Request approval for a step.

        Args:
            step: Plan step to approve

        Returns:
            ApprovalResponse
        """
        # Analyze risk
        request = RiskAnalyzer.analyze_step(step)

        # Check if auto-approve based on risk level
        if request.risk_level == RiskLevel.SAFE and self.auto_approve_safe:
            return ApprovalResponse(result=ApprovalResult.APPROVED)

        if request.risk_level == RiskLevel.LOW and self.auto_approve_low:
            return ApprovalResponse(result=ApprovalResult.APPROVED)

        # Check skip patterns
        step_signature = f"{step.tool.value}:{step.arguments.get('command', step.arguments.get('path', ''))}"
        if step_signature in self.skip_patterns:
            return ApprovalResponse(result=ApprovalResult.APPROVED)

        # Require approval for medium/high/critical
        needs_approval = (
                (request.risk_level == RiskLevel.MEDIUM and self.require_approval_medium) or
                (request.risk_level == RiskLevel.HIGH and self.require_approval_high) or
                (request.risk_level == RiskLevel.CRITICAL and self.require_approval_critical)
        )

        if not needs_approval:
            return ApprovalResponse(result=ApprovalResult.APPROVED)

        # Request human approval
        if self.approval_callback:
            response = await self.approval_callback(request)

            # Handle skip future
            if response.skip_future:
                self.skip_patterns.add(step_signature)

            return response
        else:
            # No callback - auto-approve (for non-interactive mode)
            return ApprovalResponse(result=ApprovalResult.APPROVED)

    def get_approval_summary(self) -> str:
        """Get summary of approval settings.

        Returns:
            Formatted summary string
        """
        return f"""Approval Settings:
  Auto-approve SAFE: {self.auto_approve_safe}
  Auto-approve LOW: {self.auto_approve_low}
  Require approval MEDIUM: {self.require_approval_medium}
  Require approval HIGH: {self.require_approval_high}
  Require approval CRITICAL: {self.require_approval_critical}
  Skip patterns: {len(self.skip_patterns)}
"""