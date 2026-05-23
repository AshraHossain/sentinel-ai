"""
Model Orchestration Service
Phase 6: Advanced Features

Intelligently routes requests to optimal models based on:
- Request complexity
- User preferences
- Model availability
- Cost optimization
- Response quality targets
- Fallback strategies
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import logging
import time

logger = logging.getLogger(__name__)


class ModelTier(str, Enum):
    """Model capability tiers."""
    FAST = "fast"  # Fast, cheap, lower quality
    STANDARD = "standard"  # Balanced
    ADVANCED = "advanced"  # Slow, expensive, highest quality
    CUSTOM = "custom"  # Custom/specialized


@dataclass
class ModelProfile:
    """Model capabilities and characteristics."""
    name: str
    tier: ModelTier
    provider: str  # openai, anthropic, together, etc.
    latency_ms: float  # Average response time
    cost_per_1m_tokens: float
    max_tokens: int
    supports_streaming: bool = False
    supports_vision: bool = False
    supports_function_calls: bool = False
    quality_score: float = 0.5  # 0-1, higher is better
    availability: float = 0.99  # 99% uptime
    specializations: List[str] = None  # e.g., ["code", "math", "reasoning"]


@dataclass
class RequestMetadata:
    """Request characteristics for routing."""
    prompt_length: int
    requires_streaming: bool = False
    requires_vision: bool = False
    requires_function_calls: bool = False
    preferred_tier: Optional[ModelTier] = None
    preferred_model: Optional[str] = None
    max_latency_ms: float = 10000.0
    budget_cents: float = 100.0
    quality_threshold: float = 0.5  # 0-1
    specialization_needed: Optional[str] = None


@dataclass
class RoutingDecision:
    """Routing decision for a request."""
    selected_model: str
    tier: ModelTier
    reasoning: str
    fallback_models: List[str]
    estimated_cost_cents: float
    estimated_latency_ms: float
    quality_score: float


class ModelRegistry:
    """Registry of available models."""

    def __init__(self):
        """Initialize model registry with default models."""
        self.models: Dict[str, ModelProfile] = {}
        self._register_default_models()

    def _register_default_models(self) -> None:
        """Register default model profiles."""
        # Fast tier - GPT-3.5, Llama
        self.register(ModelProfile(
            name="gpt-3.5-turbo",
            tier=ModelTier.FAST,
            provider="openai",
            latency_ms=500,
            cost_per_1m_tokens=0.50,
            max_tokens=4096,
            supports_streaming=True,
            quality_score=0.75,
        ))

        self.register(ModelProfile(
            name="llama-70b",
            tier=ModelTier.FAST,
            provider="together",
            latency_ms=800,
            cost_per_1m_tokens=0.30,
            max_tokens=4096,
            supports_streaming=True,
            quality_score=0.70,
        ))

        # Standard tier - Claude Sonnet, GPT-4 Turbo
        self.register(ModelProfile(
            name="claude-sonnet",
            tier=ModelTier.STANDARD,
            provider="anthropic",
            latency_ms=1200,
            cost_per_1m_tokens=3.00,
            max_tokens=200000,
            supports_streaming=True,
            quality_score=0.88,
            specializations=["reasoning", "analysis"],
        ))

        self.register(ModelProfile(
            name="gpt-4-turbo",
            tier=ModelTier.STANDARD,
            provider="openai",
            latency_ms=1500,
            cost_per_1m_tokens=10.00,
            max_tokens=128000,
            supports_streaming=True,
            supports_vision=True,
            supports_function_calls=True,
            quality_score=0.92,
            specializations=["vision", "function_calls"],
        ))

        # Advanced tier - Claude Opus, GPT-4
        self.register(ModelProfile(
            name="claude-opus",
            tier=ModelTier.ADVANCED,
            provider="anthropic",
            latency_ms=2000,
            cost_per_1m_tokens=15.00,
            max_tokens=200000,
            supports_streaming=True,
            quality_score=0.96,
            specializations=["reasoning", "analysis", "complex-tasks"],
        ))

        self.register(ModelProfile(
            name="gpt-4",
            tier=ModelTier.ADVANCED,
            provider="openai",
            latency_ms=2500,
            cost_per_1m_tokens=30.00,
            max_tokens=8192,
            supports_streaming=True,
            supports_vision=True,
            supports_function_calls=True,
            quality_score=0.95,
            specializations=["vision", "function_calls", "complex-reasoning"],
        ))

    def register(self, profile: ModelProfile) -> None:
        """Register a model."""
        self.models[profile.name] = profile
        logger.info(f"Model registered: {profile.name} ({profile.tier.value})")

    def get(self, name: str) -> Optional[ModelProfile]:
        """Get model profile."""
        return self.models.get(name)

    def list_by_tier(self, tier: ModelTier) -> List[ModelProfile]:
        """List models by tier."""
        return [m for m in self.models.values() if m.tier == tier]

    def list_by_specialization(self, spec: str) -> List[ModelProfile]:
        """List models by specialization."""
        return [
            m for m in self.models.values()
            if m.specializations and spec in m.specializations
        ]


class ModelOrchestrator:
    """
    Routes requests to optimal models based on:
    - Request characteristics
    - Cost/quality tradeoffs
    - Availability
    - User preferences
    """

    def __init__(self, registry: ModelRegistry = None):
        """
        Initialize orchestrator.

        Args:
            registry: ModelRegistry instance
        """
        self.registry = registry or ModelRegistry()
        self.routing_stats = {
            "total_requests": 0,
            "by_model": {},
            "by_tier": {},
            "avg_latency_ms": 0.0,
            "avg_cost_cents": 0.0,
        }

    def route(
        self,
        metadata: RequestMetadata,
    ) -> RoutingDecision:
        """
        Route request to optimal model.

        Args:
            metadata: Request metadata

        Returns:
            RoutingDecision with selected model and fallbacks
        """
        # If user specified preferred model, try to use it
        if metadata.preferred_model:
            profile = self.registry.get(metadata.preferred_model)
            if profile:
                return self._make_decision(profile, metadata, "user preference")

        # If preferred tier specified, consider only that tier
        if metadata.preferred_tier:
            candidates = self.registry.list_by_tier(metadata.preferred_tier)
        else:
            # Otherwise, select tier based on complexity
            tier = self._select_tier(metadata)
            candidates = self.registry.list_by_tier(tier)

        # Check specialization requirements
        if metadata.specialization_needed:
            specialized = self.registry.list_by_specialization(
                metadata.specialization_needed
            )
            if specialized:
                candidates = specialized

        # Score candidates
        scored = []
        for model in candidates:
            score = self._score_model(model, metadata)
            scored.append((model, score))

        # Sort by score
        scored.sort(key=lambda x: x[1], reverse=True)

        if not scored:
            # Fallback to cheapest available
            cheapest = min(
                self.registry.models.values(),
                key=lambda m: m.cost_per_1m_tokens
            )
            return self._make_decision(cheapest, metadata, "fallback - cheapest")

        selected = scored[0][0]
        decision = self._make_decision(selected, metadata, "optimal match")

        # Add fallbacks
        decision.fallback_models = [m.name for m, _ in scored[1:4]]  # Top 3 fallbacks

        # Track statistics
        self.routing_stats["total_requests"] += 1
        self.routing_stats["by_model"][selected.name] = (
            self.routing_stats["by_model"].get(selected.name, 0) + 1
        )
        self.routing_stats["by_tier"][selected.tier.value] = (
            self.routing_stats["by_tier"].get(selected.tier.value, 0) + 1
        )

        return decision

    def _select_tier(self, metadata: RequestMetadata) -> ModelTier:
        """Select model tier based on request complexity."""
        # Complex/long prompts need better models
        if metadata.prompt_length > 5000:
            return ModelTier.ADVANCED
        elif metadata.prompt_length > 2000:
            return ModelTier.STANDARD
        else:
            return ModelTier.FAST

    def _score_model(self, model: ModelProfile, metadata: RequestMetadata) -> float:
        """Score a model for this request."""
        score = 0.0

        # Quality score (weighted by threshold)
        quality_weight = min(1.0, metadata.quality_threshold)
        score += model.quality_score * quality_weight * 0.3

        # Cost score (lower is better, within budget)
        # Estimate cost for this request
        prompt_tokens = metadata.prompt_length / 4  # Rough estimate
        expected_response = 500
        total_tokens = prompt_tokens + expected_response
        cost = (total_tokens / 1_000_000) * model.cost_per_1m_tokens

        if cost <= metadata.budget_cents:
            cost_score = 1.0 - (cost / metadata.budget_cents) * 0.5
        else:
            cost_score = -1.0  # Over budget

        score += cost_score * 0.3

        # Latency score (lower is better)
        if model.latency_ms <= metadata.max_latency_ms:
            latency_score = 1.0 - (model.latency_ms / metadata.max_latency_ms) * 0.5
        else:
            latency_score = -1.0  # Too slow

        score += latency_score * 0.2

        # Feature support
        feature_score = 1.0
        if metadata.requires_streaming and not model.supports_streaming:
            feature_score -= 0.5
        if metadata.requires_vision and not model.supports_vision:
            feature_score -= 0.3
        if metadata.requires_function_calls and not model.supports_function_calls:
            feature_score -= 0.3

        score += feature_score * 0.2

        return score

    def _make_decision(
        self,
        model: ModelProfile,
        metadata: RequestMetadata,
        reasoning: str,
    ) -> RoutingDecision:
        """Create routing decision."""
        prompt_tokens = metadata.prompt_length / 4
        response_tokens = 500  # Estimate
        total_tokens = prompt_tokens + response_tokens
        cost = (total_tokens / 1_000_000) * model.cost_per_1m_tokens

        return RoutingDecision(
            selected_model=model.name,
            tier=model.tier,
            reasoning=reasoning,
            fallback_models=[],
            estimated_cost_cents=cost,
            estimated_latency_ms=model.latency_ms,
            quality_score=model.quality_score,
        )

    def get_stats(self) -> Dict:
        """Get routing statistics."""
        total = max(1, self.routing_stats["total_requests"])
        return {
            "total_requests": self.routing_stats["total_requests"],
            "by_model": self.routing_stats["by_model"],
            "by_tier": self.routing_stats["by_tier"],
            "unique_models_used": len(self.routing_stats["by_model"]),
        }


class ResponseOptimizer:
    """
    Optimizes responses for quality, latency, and cost.

    Techniques:
    - Response streaming
    - Summary generation
    - Format optimization
    - Caching
    """

    def __init__(self):
        """Initialize optimizer."""
        self.cache: Dict[str, str] = {}

    def optimize(
        self,
        response: str,
        target_length: Optional[int] = None,
        format: str = "text",  # text, json, markdown
        stream: bool = False,
    ) -> str:
        """
        Optimize response.

        Args:
            response: Raw response
            target_length: Target response length
            format: Output format
            stream: Whether to stream response

        Returns:
            Optimized response
        """
        # Apply length optimization
        if target_length and len(response) > target_length:
            response = self._truncate_intelligently(response, target_length)

        # Apply format optimization
        response = self._optimize_format(response, format)

        return response

    def _truncate_intelligently(self, text: str, max_length: int) -> str:
        """Truncate text intelligently."""
        if len(text) <= max_length:
            return text

        # Find natural break point (period, newline)
        truncated = text[:max_length]

        # Try to find a period
        last_period = truncated.rfind(".")
        if last_period > max_length * 0.8:
            return truncated[:last_period + 1]

        # Try to find a newline
        last_newline = truncated.rfind("\n")
        if last_newline > max_length * 0.8:
            return truncated[:last_newline]

        return truncated + "..."

    def _optimize_format(self, text: str, format: str) -> str:
        """Optimize format for output."""
        # Format-specific optimization
        if format == "markdown":
            # Ensure markdown formatting
            pass
        elif format == "json":
            # Try to parse and reformat as JSON
            pass

        return text
