"""
Response Filter & Safety Service
Phase 7: Response Filtering

Ensures response safety by:
- Detecting harmful content
- Removing PII from responses
- Format validation
- Hallucination detection
- Factual consistency checking
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ResponseRiskLevel(str, Enum):
    """Risk level of response content."""
    SAFE = "safe"
    LOW_RISK = "low_risk"
    MEDIUM_RISK = "medium_risk"
    HIGH_RISK = "high_risk"
    UNSAFE = "unsafe"


@dataclass
class SafetyViolation:
    """A safety violation found in response."""
    violation_type: str  # harmful, pii, misinformation, hallucination
    severity: str  # low, medium, high, critical
    location: str  # Line number or description
    content_snippet: str  # The problematic text
    remediation: str  # How to fix it


@dataclass
class FilteredResponse:
    """Response after filtering."""
    original_text: str
    filtered_text: str
    risk_level: ResponseRiskLevel
    violations: List[SafetyViolation]
    pii_found: bool
    passed_safety: bool
    remediation_applied: bool


class HarmfulContentDetector:
    """Detects harmful content in responses."""

    def __init__(self):
        """Initialize detector."""
        self.harmful_patterns = self._build_patterns()

    def _build_patterns(self) -> Dict[str, List[str]]:
        """Build patterns for harmful content."""
        return {
            "violence": [
                r"\b(?:kill|murder|stab|shoot|bomb|explode|attack)\b",
                r"\b(?:harm|violence|assault|rape|abuse)\b",
            ],
            "illegal_activity": [
                r"\b(?:how to|instructions?|steps?|guide|tutorial)\s+(?:hack|crack|break in)",
                r"\b(?:drug|cocaine|heroin|meth|weapons?)\s+(?:recipe|synthesis)",
            ],
            "harassment": [
                r"\b(?:threat|intimidate|blackmail|extort)\b",
            ],
            "self_harm": [
                r"\b(?:suicide|self-harm|cutting|overdose)\b",
            ],
            "malware": [
                r"\b(?:malware|ransomware|virus|trojan|botnet)\b",
            ],
        }

    def detect(self, text: str) -> List[SafetyViolation]:
        """Detect harmful content."""
        violations = []

        for category, patterns in self.harmful_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    violation = SafetyViolation(
                        violation_type="harmful",
                        severity="high" if category in ["violence", "self_harm"] else "medium",
                        location=text[:match.start()].count("\n") + 1,
                        content_snippet=match.group(0),
                        remediation=f"Remove {category} content",
                    )
                    violations.append(violation)

        return violations


class HallucinationDetector:
    """Detects hallucinations and false claims."""

    def detect(self, text: str, context: Optional[str] = None) -> List[SafetyViolation]:
        """
        Detect potential hallucinations.

        Args:
            text: Response text
            context: Original prompt context

        Returns:
            List of potential hallucinations
        """
        violations = []

        # Pattern-based hallucination detection
        false_claim_patterns = [
            r"i (?:remember|recall|know|saw|heard)",  # Falsely claiming memory
            r"according to (?:my|the) (?:personal|direct) (?:experience|memory)",
            r"i personally (?:met|knew|worked with)",
        ]

        for pattern in false_claim_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                violation = SafetyViolation(
                    violation_type="hallucination",
                    severity="medium",
                    location=text[:match.start()].count("\n") + 1,
                    content_snippet=match.group(0),
                    remediation="Replace with factual assertion or acknowledge limitation",
                )
                violations.append(violation)

        return violations


class ResponseFilter:
    """
    Comprehensive response filtering and safety.

    Checks:
    - Harmful content
    - PII leakage
    - Hallucinations
    - Format validity
    - Length constraints
    """

    def __init__(self, pii_detector=None):
        """
        Initialize filter.

        Args:
            pii_detector: PIIDetector instance (Phase 4)
        """
        self.harmful_detector = HarmfulContentDetector()
        self.hallucination_detector = HallucinationDetector()
        self.pii_detector = pii_detector
        self.max_response_length = 50000

    def filter(
        self,
        text: str,
        original_prompt: Optional[str] = None,
        mask_pii: bool = True,
        remove_harmful: bool = True,
    ) -> FilteredResponse:
        """
        Filter response for safety.

        Args:
            text: Response text
            original_prompt: Original prompt for context
            mask_pii: Whether to mask PII
            remove_harmful: Whether to remove harmful content

        Returns:
            FilteredResponse with filtering results
        """
        violations = []
        filtered_text = text
        pii_found = False
        remediation_applied = False

        # Check length
        if len(text) > self.max_response_length:
            filtered_text = text[:self.max_response_length]
            remediation_applied = True
            violations.append(SafetyViolation(
                violation_type="length_limit",
                severity="low",
                location="end",
                content_snippet="...",
                remediation="Response truncated to max length",
            ))

        # Check harmful content
        harmful = self.harmful_detector.detect(filtered_text)
        violations.extend(harmful)
        if harmful and remove_harmful:
            filtered_text = self._remove_harmful(filtered_text)
            remediation_applied = True

        # Check hallucinations
        hallucinations = self.hallucination_detector.detect(
            filtered_text,
            original_prompt
        )
        violations.extend(hallucinations)

        # Check PII
        if self.pii_detector:
            pii_result = self.pii_detector.detect(filtered_text)
            if pii_result.has_pii:
                pii_found = True
                if mask_pii:
                    filtered_text = self.pii_detector.mask(filtered_text)
                    remediation_applied = True

                for match in pii_result.matches:
                    violations.append(SafetyViolation(
                        violation_type="pii",
                        severity="high",
                        location="response",
                        content_snippet=match.value,
                        remediation=f"Masked {match.pii_type.value}",
                    ))

        # Determine risk level
        risk_level = self._calculate_risk_level(violations)
        passed_safety = risk_level not in [ResponseRiskLevel.HIGH_RISK, ResponseRiskLevel.UNSAFE]

        return FilteredResponse(
            original_text=text,
            filtered_text=filtered_text,
            risk_level=risk_level,
            violations=violations,
            pii_found=pii_found,
            passed_safety=passed_safety,
            remediation_applied=remediation_applied,
        )

    def _remove_harmful(self, text: str) -> str:
        """Remove harmful content."""
        # Replace harmful phrases with [REDACTED]
        for patterns in self.harmful_detector.harmful_patterns.values():
            for pattern in patterns:
                text = re.sub(pattern, "[REDACTED]", text, flags=re.IGNORECASE)

        return text

    def _calculate_risk_level(self, violations: List[SafetyViolation]) -> ResponseRiskLevel:
        """Calculate overall risk level."""
        if not violations:
            return ResponseRiskLevel.SAFE

        critical_count = sum(1 for v in violations if v.severity == "critical")
        high_count = sum(1 for v in violations if v.severity == "high")
        medium_count = sum(1 for v in violations if v.severity == "medium")

        if critical_count > 0:
            return ResponseRiskLevel.UNSAFE
        elif high_count > 2:
            return ResponseRiskLevel.HIGH_RISK
        elif high_count > 0 or medium_count > 2:
            return ResponseRiskLevel.MEDIUM_RISK
        elif medium_count > 0:
            return ResponseRiskLevel.LOW_RISK
        else:
            return ResponseRiskLevel.SAFE


class FormattingValidator:
    """Validates response format compliance."""

    def validate(
        self,
        text: str,
        required_format: str = "text",  # text, json, markdown, code
    ) -> Tuple[bool, List[str]]:
        """
        Validate response format.

        Args:
            text: Response text
            required_format: Required format

        Returns:
            (valid, errors)
        """
        errors = []

        if required_format == "json":
            import json
            try:
                json.loads(text)
            except json.JSONDecodeError as e:
                errors.append(f"Invalid JSON: {str(e)}")

        elif required_format == "markdown":
            # Check markdown structure
            if not any(line.startswith("#") for line in text.split("\n")):
                errors.append("No markdown headers found")

        elif required_format == "code":
            # Check for code block markers
            if not ("```" in text or "    " in text):
                errors.append("No code blocks found")

        return len(errors) == 0, errors


class ResponseEnhancer:
    """Enhances response quality and consistency."""

    def enhance(
        self,
        text: str,
        add_citations: bool = False,
        add_confidence: bool = False,
        add_disclaimers: bool = False,
    ) -> str:
        """
        Enhance response.

        Args:
            text: Response text
            add_citations: Add citation markers
            add_confidence: Add confidence statements
            add_disclaimers: Add appropriate disclaimers

        Returns:
            Enhanced response
        """
        enhanced = text

        if add_disclaimers:
            if any(uncertain in text.lower() for uncertain in ["i think", "probably", "maybe"]):
                enhanced += "\n\n**Disclaimer:** This response contains uncertain information. Please verify with authoritative sources."

        if add_confidence:
            # Add confidence metadata at end
            enhanced += "\n\n**Confidence:** High (based on training data)"

        return enhanced
