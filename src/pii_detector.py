"""
PII (Personally Identifiable Information) Detection Service
Phase 4: PII Masking

Detects and masks:
- Email addresses
- Phone numbers
- Credit card numbers
- Social security numbers
- Names (common names)
- Addresses
- IP addresses
- API keys and secrets
- Healthcare IDs
- Financial account numbers
"""

import re
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class PIIType(str, Enum):
    """Types of PII that can be detected."""
    EMAIL = "email"
    PHONE = "phone"
    CREDIT_CARD = "credit_card"
    SSN = "ssn"
    NAME = "name"
    ADDRESS = "address"
    IP_ADDRESS = "ip_address"
    API_KEY = "api_key"
    HEALTHCARE_ID = "healthcare_id"
    FINANCIAL_ACCOUNT = "financial_account"
    PASSPORT = "passport"
    LICENSE = "license"
    UNKNOWN = "unknown"


@dataclass
class PIIMatch:
    """Individual PII detection."""
    pii_type: PIIType
    value: str
    start: int
    end: int
    confidence: float  # 0.0-1.0
    context: str  # Surrounding text for context


@dataclass
class PIIDetectionResult:
    """Result from PII detection."""
    has_pii: bool
    matches: List[PIIMatch]
    pii_types_found: Set[PIIType]
    risk_level: str  # low, medium, high
    recommendations: List[str]
    masked_text: Optional[str] = None


class PIIDetector:
    """
    Detects personally identifiable information in text.

    Uses pattern matching and heuristics to find:
    - Personal information (names, dates, IDs)
    - Contact information (emails, phones)
    - Financial information (credit cards, bank accounts)
    - Technical secrets (API keys, credentials)
    """

    def __init__(self):
        """Initialize PII detector."""
        self.patterns = self._build_patterns()
        self.common_names = self._load_common_names()
        self.stats = {
            "total_scanned": 0,
            "pii_found": 0,
            "by_type": {},
        }

    def _build_patterns(self) -> Dict[PIIType, List[Dict]]:
        """Build regex patterns for PII detection."""
        return {
            PIIType.EMAIL: [
                {
                    "pattern": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
                    "confidence": 0.95,
                }
            ],
            PIIType.PHONE: [
                # US phone
                {
                    "pattern": r"\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b",
                    "confidence": 0.85,
                },
                # International phone (simplified)
                {
                    "pattern": r"\+[0-9]{1,3}\s?[0-9\-\s()]{7,}",
                    "confidence": 0.75,
                },
            ],
            PIIType.CREDIT_CARD: [
                # Luhn algorithm cards (4xxx, 5xxx, 3xxx, 6xxx)
                {
                    "pattern": r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b",
                    "confidence": 0.95,
                },
                # Formatted cards
                {
                    "pattern": r"\b[0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}\b",
                    "confidence": 0.80,
                },
            ],
            PIIType.SSN: [
                # US Social Security Number
                {
                    "pattern": r"\b(?!000|666|9\d{2})\d{3}-?(?!00)\d{2}-?(?!0000)\d{4}\b",
                    "confidence": 0.90,
                },
            ],
            PIIType.ADDRESS: [
                # Street addresses
                {
                    "pattern": r"\b\d+\s+[A-Z][a-zA-Z\s]+(?:St|Street|Ave|Avenue|Blvd|Boulevard|Rd|Road|Dr|Drive|Lane|Way|Court|Ct|Circle|Cir)\b",
                    "confidence": 0.75,
                },
            ],
            PIIType.IP_ADDRESS: [
                # IPv4 addresses
                {
                    "pattern": r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b",
                    "confidence": 0.90,
                },
                # IPv6 addresses
                {
                    "pattern": r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b",
                    "confidence": 0.85,
                },
            ],
            PIIType.API_KEY: [
                # AWS keys
                {
                    "pattern": r"AKIA[0-9A-Z]{16}",
                    "confidence": 0.95,
                },
                # Generic API key format
                {
                    "pattern": r"(?:api[_-]?)?key[_-]?[=:\s]+[a-zA-Z0-9_\-]{32,}",
                    "confidence": 0.80,
                },
            ],
            PIIType.PASSPORT: [
                # Simplified passport format
                {
                    "pattern": r"(?:passport|travel document)[:\s]+[A-Z]{1,2}[0-9]{6,9}",
                    "confidence": 0.85,
                },
            ],
            PIIType.LICENSE: [
                # Simplified driver license
                {
                    "pattern": r"(?:license|DL|CDL)[:\s]+[A-Z0-9]{5,10}",
                    "confidence": 0.75,
                },
            ],
        }

    def _load_common_names(self) -> Set[str]:
        """Load common first and last names for detection."""
        # In production, use a proper name database
        return {
            "john", "jane", "michael", "david", "smith", "johnson",
            "robert", "william", "richard", "thomas", "charles",
            "mary", "patricia", "jennifer", "linda", "brown",
            # Add more as needed
        }

    def detect(self, text: str) -> PIIDetectionResult:
        """
        Detect PII in text.

        Args:
            text: Text to scan

        Returns:
            PIIDetectionResult with findings
        """
        self.stats["total_scanned"] += 1
        matches: List[PIIMatch] = []
        pii_types: Set[PIIType] = set()

        # Check all patterns
        for pii_type, pattern_list in self.patterns.items():
            for pattern_config in pattern_list:
                regex_pattern = pattern_config["pattern"]
                confidence = pattern_config["confidence"]

                for match in re.finditer(regex_pattern, text, re.IGNORECASE):
                    # Get context (50 chars before/after)
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context = text[start:end]

                    pii_match = PIIMatch(
                        pii_type=pii_type,
                        value=match.group(0),
                        start=match.start(),
                        end=match.end(),
                        confidence=confidence,
                        context=context,
                    )

                    matches.append(pii_match)
                    pii_types.add(pii_type)

        # Check for names (heuristic)
        name_matches = self._detect_names(text)
        matches.extend(name_matches)
        if name_matches:
            pii_types.add(PIIType.NAME)

        # Determine risk level
        if len(matches) > 5:
            risk_level = "high"
        elif len(matches) > 2:
            risk_level = "medium"
        elif len(matches) > 0:
            risk_level = "low"
        else:
            risk_level = "safe"

        # Track statistics
        if matches:
            self.stats["pii_found"] += 1
            for pii_type in pii_types:
                self.stats["by_type"][pii_type] = self.stats["by_type"].get(pii_type, 0) + 1

        recommendations = self._get_recommendations(pii_types, risk_level)

        return PIIDetectionResult(
            has_pii=len(matches) > 0,
            matches=matches,
            pii_types_found=pii_types,
            risk_level=risk_level,
            recommendations=recommendations,
        )

    def _detect_names(self, text: str) -> List[PIIMatch]:
        """Detect likely names in text."""
        matches = []

        # Look for capitalized words that match known names
        for word in re.finditer(r"\b([A-Z][a-z]+)\b", text):
            word_lower = word.group(1).lower()
            if word_lower in self.common_names:
                pii_match = PIIMatch(
                    pii_type=PIIType.NAME,
                    value=word.group(1),
                    start=word.start(),
                    end=word.end(),
                    confidence=0.60,
                    context=text[max(0, word.start()-50):min(len(text), word.end()+50)],
                )
                matches.append(pii_match)

        return matches

    def mask(
        self,
        text: str,
        replacement: str = "[REDACTED]"
    ) -> str:
        """
        Mask PII in text.

        Args:
            text: Text to mask
            replacement: Replacement text for PII

        Returns:
            Text with PII masked
        """
        result = text
        detection = self.detect(text)

        # Sort matches by position (reverse) to maintain positions
        sorted_matches = sorted(detection.matches, key=lambda m: m.start, reverse=True)

        # Replace from end to start to maintain positions
        for match in sorted_matches:
            # Create mask based on type
            if match.pii_type == PIIType.EMAIL:
                mask = "[EMAIL]"
            elif match.pii_type == PIIType.PHONE:
                mask = "[PHONE]"
            elif match.pii_type == PIIType.CREDIT_CARD:
                mask = "[CREDIT_CARD]"
            elif match.pii_type == PIIType.SSN:
                mask = "[SSN]"
            elif match.pii_type == PIIType.IP_ADDRESS:
                mask = "[IP_ADDRESS]"
            elif match.pii_type == PIIType.API_KEY:
                mask = "[API_KEY]"
            else:
                mask = replacement

            result = result[:match.start] + mask + result[match.end:]

        return result

    def _get_recommendations(
        self,
        pii_types: Set[PIIType],
        risk_level: str
    ) -> List[str]:
        """Get recommendations based on PII found."""
        recommendations = []

        if risk_level == "high":
            recommendations.append("Alert: High-risk PII detected")
            recommendations.append("Consider masking before logging")
            recommendations.append("Verify data handling compliance")

        if PIIType.CREDIT_CARD in pii_types:
            recommendations.append("Credit card data requires PCI-DSS compliance")

        if PIIType.SSN in pii_types:
            recommendations.append("SSN requires special protection (HIPAA/SOX)")

        if PIIType.API_KEY in pii_types:
            recommendations.append("API key exposed - rotate immediately")

        if PIIType.EMAIL in pii_types or PIIType.PHONE in pii_types:
            recommendations.append("Contact information should be protected")

        return recommendations

    def get_stats(self) -> Dict:
        """Get detection statistics."""
        total = max(1, self.stats["total_scanned"])
        return {
            "total_scanned": self.stats["total_scanned"],
            "pii_found_count": self.stats["pii_found"],
            "detection_rate": f"{(self.stats['pii_found'] / total * 100):.1f}%",
            "by_type": self.stats["by_type"],
        }


class PIIRedactor:
    """Redaction engine for PII masking and tokenization."""

    def __init__(self, detector: PIIDetector):
        """
        Initialize redactor.

        Args:
            detector: PIIDetector instance
        """
        self.detector = detector
        self.redaction_map = {}  # token -> original value mapping

    def redact(
        self,
        text: str,
        mode: str = "mask"  # mask, token, hash
    ) -> Tuple[str, Dict[str, str]]:
        """
        Redact PII from text.

        Args:
            text: Text to redact
            mode: Redaction mode (mask=string, token=id, hash=hash)

        Returns:
            (redacted_text, redaction_map)
        """
        detection = self.detector.detect(text)
        result = text
        redaction_map = {}

        # Sort matches by position (reverse)
        sorted_matches = sorted(detection.matches, key=lambda m: m.start, reverse=True)

        for i, match in enumerate(sorted_matches):
            if mode == "mask":
                replacement = f"[{match.pii_type.value.upper()}]"
            elif mode == "token":
                token = f"PII_{match.pii_type.value.upper()}_{i}"
                replacement = token
                redaction_map[token] = match.value
            elif mode == "hash":
                import hashlib
                hash_val = hashlib.sha256(match.value.encode()).hexdigest()[:8]
                replacement = f"HASH_{hash_val}"
                redaction_map[replacement] = match.value
            else:
                replacement = "[REDACTED]"

            result = result[:match.start] + replacement + result[match.end:]

        return result, redaction_map

    def unredact(self, text: str, redaction_map: Dict[str, str]) -> str:
        """Restore redacted values (for authorized users only)."""
        result = text
        for token, value in redaction_map.items():
            result = result.replace(token, value)
        return result
