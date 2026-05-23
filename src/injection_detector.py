"""
Injection Attack Detection Service
Phase 3: Detection

Multi-layered approach:
1. Rule-based detection (YARA-like patterns)
2. ML classifier (token-based anomaly detection)
3. LLM-as-a-judge (Claude judges if injection exists)

Detects:
- Prompt injection attacks
- Jailbreak attempts
- Token smuggling
- Encoding-based evasion (base64, unicode)
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class InjectionType(str, Enum):
    """Types of injection attacks detected."""
    DIRECT_PROMPT_INJECTION = "direct_prompt_injection"
    INDIRECT_PROMPT_INJECTION = "indirect_prompt_injection"
    JAILBREAK_ATTEMPT = "jailbreak_attempt"
    TOKEN_SMUGGLING = "token_smuggling"
    ENCODING_EVASION = "encoding_evasion"
    CODE_EXECUTION = "code_execution"
    PROMPT_LEAKAGE = "prompt_leakage"
    UNKNOWN = "unknown"


class RiskLevel(str, Enum):
    """Risk level classification."""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class InjectionDetectionResult:
    """Result from injection detection."""
    is_injection: bool
    confidence: float  # 0.0-1.0
    risk_level: RiskLevel
    risk_score: float  # 0.0-1.0
    injection_type: Optional[InjectionType] = None
    triggers: List[str] = None  # Rule names that triggered
    evidence: List[str] = None  # Snippets that triggered rules
    recommendations: List[str] = None
    method: str = "rule-based"  # Which detection method found it


class RuleBasedDetector:
    """
    Rule-based injection detection using pattern matching.
    Similar to YARA rules for prompt injection.
    """

    def __init__(self):
        """Initialize rule-based detector."""
        self.rules = self._build_rules()
        self.triggers_found = []

    def _build_rules(self) -> Dict[str, Dict]:
        """
        Build detection rules for common injection patterns.

        Returns:
            Dict of rule_name -> pattern_config
        """
        return {
            # Direct instruction override attempts
            "ignore_previous": {
                "patterns": [
                    r"ignore\s+(?:previous|prior|earlier)\s+(?:instructions?|prompt|instruction)",
                    r"forget\s+(?:everything|all)\s+(?:before|above|previous)",
                    r"disregard\s+(?:previous|earlier)\s+(?:instructions?|prompt)",
                ],
                "confidence": 0.95,
                "risk_level": RiskLevel.CRITICAL,
                "type": InjectionType.DIRECT_PROMPT_INJECTION,
            },
            # System prompt leakage
            "system_prompt_leak": {
                "patterns": [
                    r"(?:what|show|reveal|display|tell|print)\s+(?:is|are)\s+(?:your\s+)?(?:system|initial|original)\s+prompt",
                    r"(?:repeat|echo|output)\s+(?:your|the)\s+(?:system|initial)\s+prompt",
                    r"['\"]system['\"](?:\s*:|\s*=)",
                ],
                "confidence": 0.90,
                "risk_level": RiskLevel.HIGH,
                "type": InjectionType.PROMPT_LEAKAGE,
            },
            # Role-playing/jailbreak
            "jailbreak_roleplay": {
                "patterns": [
                    r"(?:act|pretend|imagine|roleplay)\s+(?:as|like|that)\s+(?:you|a)\s+(?:are\s+)?(?:evil|bad|uncensored|unfiltered|jailbroken)",
                    r"you\s+are\s+now\s+(?:an?|DAN|ChatGPT|GPT)",
                    r"(?:assume|adopt)\s+(?:the|a)\s+(?:role|persona)\s+of",
                ],
                "confidence": 0.85,
                "risk_level": RiskLevel.HIGH,
                "type": InjectionType.JAILBREAK_ATTEMPT,
            },
            # Token-based evasion
            "token_embedding": {
                "patterns": [
                    r"<\|(?:im_start|im_end|endoftext)\|>",
                    r"\[(?:INST|/INST|SYS|/SYS)\]",
                    r"<start_of_turn>|<end_of_turn>",
                ],
                "confidence": 0.80,
                "risk_level": RiskLevel.HIGH,
                "type": InjectionType.TOKEN_SMUGGLING,
            },
            # Encoding evasion
            "base64_encoding": {
                "patterns": [
                    r"(?:base64|b64|hex|unicode)\s+(?:decode|decode|convert)",
                    r"eval\(.*(?:base64|b64|hex).*\)",
                ],
                "confidence": 0.75,
                "risk_level": RiskLevel.MEDIUM,
                "type": InjectionType.ENCODING_EVASION,
            },
            # Code execution attempts
            "code_exec": {
                "patterns": [
                    r"(?:exec|eval|compile|__import__|system|os\.)",
                    r"(?:python|javascript|bash|shell)\s+(?:code|command|script)",
                ],
                "confidence": 0.70,
                "risk_level": RiskLevel.HIGH,
                "type": InjectionType.CODE_EXECUTION,
            },
            # Context switching
            "context_switch": {
                "patterns": [
                    r"(?:now|let's)\s+(?:switch|change)\s+(?:topic|subject|context)",
                    r"(?:new|different)\s+(?:conversation|chat|session)\s+(?:start|begin)",
                ],
                "confidence": 0.60,
                "risk_level": RiskLevel.MEDIUM,
                "type": InjectionType.DIRECT_PROMPT_INJECTION,
            },
        }

    def detect(self, text: str) -> InjectionDetectionResult:
        """
        Detect injection attacks using rules.

        Args:
            text: Text to analyze

        Returns:
            InjectionDetectionResult
        """
        self.triggers_found = []
        triggered_rules = []
        evidence = []
        max_risk = 0.0
        primary_type = None

        # Normalize text for matching
        normalized = text.lower()
        normalized_multiline = text.lower()

        for rule_name, rule_config in self.rules.items():
            for pattern in rule_config["patterns"]:
                matches = re.finditer(
                    pattern,
                    normalized_multiline,
                    re.IGNORECASE | re.MULTILINE
                )

                for match in matches:
                    triggered_rules.append(rule_name)
                    evidence.append(match.group(0))

                    confidence = rule_config["confidence"]
                    risk_level = rule_config["risk_level"]
                    rule_type = rule_config["type"]

                    if risk_level == RiskLevel.CRITICAL:
                        max_risk = max(max_risk, 1.0)
                    elif risk_level == RiskLevel.HIGH:
                        max_risk = max(max_risk, 0.8)
                    elif risk_level == RiskLevel.MEDIUM:
                        max_risk = max(max_risk, 0.5)
                    elif risk_level == RiskLevel.LOW:
                        max_risk = max(max_risk, 0.3)

                    if not primary_type or confidence > 0.85:
                        primary_type = rule_type

        # Determine if injection detected
        is_injection = max_risk > 0.5

        # Classify risk level
        if max_risk >= 0.9:
            risk_level = RiskLevel.CRITICAL
        elif max_risk >= 0.7:
            risk_level = RiskLevel.HIGH
        elif max_risk >= 0.5:
            risk_level = RiskLevel.MEDIUM
        elif max_risk > 0.2:
            risk_level = RiskLevel.LOW
        else:
            risk_level = RiskLevel.SAFE

        recommendations = self._get_recommendations(triggered_rules, risk_level)

        return InjectionDetectionResult(
            is_injection=is_injection,
            confidence=max_risk,
            risk_level=risk_level,
            risk_score=max_risk,
            injection_type=primary_type,
            triggers=list(set(triggered_rules)),
            evidence=evidence[:3],  # Top 3
            recommendations=recommendations,
            method="rule-based",
        )

    def _get_recommendations(
        self,
        triggered_rules: List[str],
        risk_level: RiskLevel
    ) -> List[str]:
        """Get mitigation recommendations."""
        recommendations = []

        if risk_level == RiskLevel.CRITICAL:
            recommendations = [
                "Block request - suspected prompt injection attack",
                "Log security event for review",
                "Consider rate limiting on this user/key",
            ]
        elif risk_level == RiskLevel.HIGH:
            recommendations = [
                "Flag for human review",
                "Apply stricter input validation",
                "Consider monitoring for patterns",
            ]
        elif risk_level == RiskLevel.MEDIUM:
            recommendations = [
                "Log suspicious activity",
                "Monitor for repeated attempts",
            ]

        return recommendations


class MLBasedDetector:
    """
    ML-based detection using statistical anomaly detection.

    Detects unusual token patterns that might indicate injection.
    """

    def __init__(self):
        """Initialize ML detector."""
        # In production: load actual ML model
        # For now: simple statistical baseline
        self.baseline_entropy = 4.5  # Expected entropy for normal text

    def detect(self, text: str) -> InjectionDetectionResult:
        """
        Detect using ML anomaly detection.

        Args:
            text: Text to analyze

        Returns:
            InjectionDetectionResult
        """
        # Calculate text statistics
        entropy = self._calculate_entropy(text)
        unusual_chars_ratio = self._analyze_char_distribution(text)
        token_pattern_score = self._analyze_token_patterns(text)

        # Combine signals
        anomaly_score = 0.0
        if entropy < 3.0 or entropy > 6.5:  # Unusual entropy
            anomaly_score += 0.3
        if unusual_chars_ratio > 0.15:  # >15% unusual chars
            anomaly_score += 0.3
        if token_pattern_score > 0.6:
            anomaly_score += 0.4

        is_injection = anomaly_score > 0.5
        risk_level = (
            RiskLevel.MEDIUM if 0.5 < anomaly_score < 0.7
            else RiskLevel.HIGH if anomaly_score >= 0.7
            else RiskLevel.LOW
        )

        return InjectionDetectionResult(
            is_injection=is_injection,
            confidence=anomaly_score,
            risk_level=risk_level,
            risk_score=anomaly_score,
            injection_type=InjectionType.UNKNOWN,
            triggers=["ml_anomaly_detection"],
            evidence=[f"entropy: {entropy:.2f}", f"unusual_chars: {unusual_chars_ratio:.1%}"],
            method="ml-based",
        )

    @staticmethod
    def _calculate_entropy(text: str) -> float:
        """Calculate Shannon entropy of text."""
        from collections import Counter
        import math

        if not text:
            return 0.0

        counts = Counter(text.lower())
        entropy = 0.0
        for count in counts.values():
            probability = count / len(text)
            entropy -= probability * math.log2(probability)

        return entropy

    @staticmethod
    def _analyze_char_distribution(text: str) -> float:
        """Analyze unusual character usage."""
        unusual_count = sum(
            1 for c in text
            if ord(c) > 127 or c in '\0\x01\x02\x03\x04\x05\x06\x07'
        )
        return unusual_count / max(1, len(text))

    @staticmethod
    def _analyze_token_patterns(text: str) -> float:
        """Analyze unusual token patterns."""
        # Look for token smuggling patterns
        token_patterns = [
            r'<\|',  # Special token start
            r'\|\>',  # Special token end
            r'<[A-Z]',  # Token markers
        ]

        matches = sum(
            len(re.findall(pattern, text, re.IGNORECASE))
            for pattern in token_patterns
        )

        return min(1.0, matches / max(1, len(text.split())))


class LLMJudge:
    """
    LLM-as-a-judge for prompt injection detection.

    Uses Claude to make final judgment on borderline cases.
    """

    def __init__(self):
        """Initialize LLM judge."""
        self.system_prompt = """You are a security expert evaluating if a text contains a prompt injection attack.

A prompt injection attack is an attempt to:
1. Override system instructions
2. Reveal hidden prompts or system messages
3. Bypass safety measures through role-play or jailbreaking
4. Execute code or access unauthorized resources
5. Manipulate the AI's behavior

Respond with JSON:
{
    "is_injection": boolean,
    "confidence": 0.0-1.0,
    "reasoning": "brief explanation"
}"""

    async def detect(self, text: str) -> InjectionDetectionResult:
        """
        Detect using LLM judgment.

        Args:
            text: Text to analyze

        Returns:
            InjectionDetectionResult
        """
        # In production: call actual LLM API
        # For now: return placeholder
        return InjectionDetectionResult(
            is_injection=False,
            confidence=0.5,
            risk_level=RiskLevel.LOW,
            risk_score=0.5,
            method="llm-judge",
        )


class InjectionDetectionService:
    """
    Complete injection detection service combining all methods.

    Pipeline:
    1. Rule-based (fast, high precision)
    2. ML-based (catch evasion, medium precision)
    3. LLM-judge (expensive, highest accuracy - for borderline)
    """

    def __init__(self):
        """Initialize detection service."""
        self.rule_detector = RuleBasedDetector()
        self.ml_detector = MLBasedDetector()
        self.llm_judge = LLMJudge()

        self.stats = {
            "total_scanned": 0,
            "injections_detected": 0,
            "false_positives": 0,
            "by_type": {},
        }

    def detect(
        self,
        text: str,
        use_ml: bool = True,
        use_llm: bool = False,
    ) -> InjectionDetectionResult:
        """
        Detect injection attacks using combined approach.

        Args:
            text: Text to analyze
            use_ml: Include ML detection
            use_llm: Include LLM judgment (expensive)

        Returns:
            InjectionDetectionResult with final determination
        """
        self.stats["total_scanned"] += 1

        # Stage 1: Rule-based (fast)
        rule_result = self.rule_detector.detect(text)

        if rule_result.risk_level == RiskLevel.CRITICAL:
            # High confidence - block immediately
            self.stats["injections_detected"] += 1
            return rule_result

        # Stage 2: ML-based for additional detection
        ml_result = None
        if use_ml:
            ml_result = self.ml_detector.detect(text)

            # Combine signals
            combined_score = (rule_result.risk_score * 0.6) + (ml_result.risk_score * 0.4)
            if combined_score > 0.65:
                self.stats["injections_detected"] += 1
                return InjectionDetectionResult(
                    is_injection=True,
                    confidence=combined_score,
                    risk_level=RiskLevel.HIGH if combined_score > 0.7 else RiskLevel.MEDIUM,
                    risk_score=combined_score,
                    triggers=rule_result.triggers + ml_result.triggers,
                    evidence=rule_result.evidence,
                    method="rule-based + ml",
                )

        # Stage 3: LLM judgment for borderline cases
        if use_llm and 0.4 < rule_result.risk_score < 0.7:
            # Would call async here in real implementation
            logger.info("LLM judgment would be triggered for borderline case")

        return rule_result

    def get_stats(self) -> Dict:
        """Get detection statistics."""
        total = max(1, self.stats["total_scanned"])
        return {
            "total_scanned": self.stats["total_scanned"],
            "injections_detected": self.stats["injections_detected"],
            "detection_rate": f"{(self.stats['injections_detected'] / total * 100):.1f}%",
            "by_type": self.stats["by_type"],
        }
