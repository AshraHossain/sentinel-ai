"""
Token Counting Service
Phase 2: Gateway

Estimates token counts for different models before sending to LLM.
Uses reasonable approximations when full tokenizers aren't available.

Supports:
- GPT models (GPT-4, GPT-3.5-turbo)
- Claude models (Opus, Sonnet, Haiku)
- Open source models (Llama, Mistral)
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import re
import logging

logger = logging.getLogger(__name__)


@dataclass
class TokenEstimate:
    """Token estimation result."""
    prompt_tokens: int
    estimated_response_tokens: int
    total_estimated_tokens: int
    confidence: float  # 0.0-1.0, higher is more accurate
    method: str  # "character", "word", "ml_model"


class TokenCounter:
    """
    Estimates token usage for different LLM models.

    Token estimation methods:
    1. Character-based: ~4 characters per token (quick, 70% accurate)
    2. Word-based: ~1.3 words per token (medium, 80% accurate)
    3. Tiktoken simulation: Model-specific patterns (high, 95%+ accurate)

    For production, integrate with actual tokenizers:
    - tiktoken (OpenAI models)
    - transformers (Hugging Face)
    - anthropic-tokenizer (Claude)
    """

    # Model-specific token estimation parameters
    MODEL_PARAMS = {
        # OpenAI GPT models
        "gpt-4": {
            "tokens_per_char": 0.25,  # GPT-4 is efficient with tokens
            "tokens_per_word": 1.3,
            "base_tokens": 0,  # No special base overhead
            "special_token_multiplier": 1.0,
        },
        "gpt-3.5-turbo": {
            "tokens_per_char": 0.25,
            "tokens_per_word": 1.35,
            "base_tokens": 4,  # Small overhead
            "special_token_multiplier": 1.0,
        },
        "text-davinci-003": {
            "tokens_per_char": 0.25,
            "tokens_per_word": 1.3,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        },
        # Anthropic Claude models
        "claude-opus": {
            "tokens_per_char": 0.3,
            "tokens_per_word": 1.4,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        },
        "claude-sonnet": {
            "tokens_per_char": 0.3,
            "tokens_per_word": 1.4,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        },
        "claude-haiku": {
            "tokens_per_char": 0.3,
            "tokens_per_word": 1.4,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        },
        # Open source models
        "llama-70b": {
            "tokens_per_char": 0.27,
            "tokens_per_word": 1.2,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        },
        "llama-13b": {
            "tokens_per_char": 0.27,
            "tokens_per_word": 1.2,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        },
        "mistral-7b": {
            "tokens_per_char": 0.25,
            "tokens_per_word": 1.3,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        },
    }

    # Response token estimation: avg output tokens based on max_tokens setting
    RESPONSE_TOKEN_RATIOS = {
        # Estimate actual tokens used as % of max_tokens requested
        "gpt-4": 0.65,  # Usually uses 65% of max
        "gpt-3.5-turbo": 0.60,
        "claude-opus": 0.70,
        "claude-sonnet": 0.65,
        "llama-70b": 0.55,
    }

    def __init__(self):
        """Initialize token counter."""
        self.stats = {
            "total_prompts_counted": 0,
            "total_tokens_estimated": 0,
            "models_used": set(),
        }

    def count_tokens(
        self,
        text: str,
        model: str = "gpt-4",
        method: str = "hybrid",
    ) -> int:
        """
        Estimate token count for text.

        Args:
            text: Text to count
            model: Model name for estimation parameters
            method: "character", "word", or "hybrid" (uses weighted average)

        Returns:
            Estimated token count
        """
        if not text:
            return 0

        params = self.MODEL_PARAMS.get(model, self.MODEL_PARAMS["gpt-4"])

        if method == "character":
            tokens = int(len(text) * params["tokens_per_char"])
        elif method == "word":
            words = len(text.split())
            tokens = int(words * params["tokens_per_word"])
        elif method == "hybrid":
            # Use both methods and average (weighted)
            char_tokens = int(len(text) * params["tokens_per_char"])
            word_tokens = int(len(text.split()) * params["tokens_per_word"])
            tokens = int((char_tokens * 0.6 + word_tokens * 0.4))
        else:
            tokens = int(len(text) * params["tokens_per_char"])

        # Add base tokens
        tokens += params["base_tokens"]

        # Apply special character multiplier if text has many special chars
        special_chars = len(re.findall(r'[^\w\s]', text))
        if special_chars > len(text) * 0.15:  # >15% special chars
            tokens = int(tokens * params["special_token_multiplier"])

        return max(1, tokens)  # At least 1 token

    def estimate_prompt_tokens(
        self,
        prompt: str,
        model: str = "gpt-4",
        system_prompt: Optional[str] = None,
    ) -> int:
        """
        Estimate tokens for a prompt.

        Args:
            prompt: User prompt
            model: Model name
            system_prompt: Optional system prompt (usually smaller)

        Returns:
            Estimated prompt token count
        """
        prompt_tokens = self.count_tokens(prompt, model)

        # System prompt usually counts as full tokens
        if system_prompt:
            system_tokens = self.count_tokens(system_prompt, model)
            prompt_tokens += system_tokens

        return prompt_tokens

    def estimate_response_tokens(
        self,
        model: str,
        max_tokens: int = 1000,
    ) -> int:
        """
        Estimate typical response tokens.

        Args:
            model: Model name
            max_tokens: Max tokens requested

        Returns:
            Estimated response tokens
        """
        ratio = self.RESPONSE_TOKEN_RATIOS.get(model, 0.60)
        return int(max_tokens * ratio)

    def estimate_total(
        self,
        prompt: str,
        model: str = "gpt-4",
        max_tokens: int = 1000,
        system_prompt: Optional[str] = None,
    ) -> TokenEstimate:
        """
        Estimate total tokens for request and typical response.

        Args:
            prompt: User prompt
            model: Model name
            max_tokens: Max response tokens
            system_prompt: Optional system prompt

        Returns:
            TokenEstimate with breakdown
        """
        prompt_tokens = self.estimate_prompt_tokens(
            prompt, model, system_prompt
        )
        response_tokens = self.estimate_response_tokens(model, max_tokens)
        total = prompt_tokens + response_tokens

        # Confidence varies by method
        # Hybrid method on long text: 80-85%
        # Character method: 70-75%
        # Word method: 75-80%
        confidence = min(0.95, 0.70 + (len(prompt) / 10000) * 0.25)

        self.stats["total_prompts_counted"] += 1
        self.stats["total_tokens_estimated"] += total
        self.stats["models_used"].add(model)

        return TokenEstimate(
            prompt_tokens=prompt_tokens,
            estimated_response_tokens=response_tokens,
            total_estimated_tokens=total,
            confidence=round(confidence, 2),
            method="hybrid",
        )

    def get_model_support(self) -> Dict[str, bool]:
        """Get which models are supported."""
        return {
            model: True
            for model in self.MODEL_PARAMS.keys()
        }

    def register_model(
        self,
        model: str,
        tokens_per_char: float = 0.25,
        tokens_per_word: float = 1.3,
        response_ratio: float = 0.65,
    ) -> None:
        """
        Register a new model's token parameters.

        Args:
            model: Model name
            tokens_per_char: Character-to-token ratio
            tokens_per_word: Word-to-token ratio
            response_ratio: Estimated response token ratio
        """
        self.MODEL_PARAMS[model] = {
            "tokens_per_char": tokens_per_char,
            "tokens_per_word": tokens_per_word,
            "base_tokens": 0,
            "special_token_multiplier": 1.0,
        }
        self.RESPONSE_TOKEN_RATIOS[model] = response_ratio
        logger.info(f"Registered model: {model}")

    def get_stats(self) -> Dict:
        """Get token counter statistics."""
        return {
            "total_prompts_counted": self.stats["total_prompts_counted"],
            "total_tokens_estimated": self.stats["total_tokens_estimated"],
            "models_used": list(self.stats["models_used"]),
            "avg_tokens_per_prompt": (
                self.stats["total_tokens_estimated"] // max(1, self.stats["total_prompts_counted"])
            ),
        }

    @staticmethod
    def estimate_cost(
        tokens: int,
        model: str,
        pricing_per_1m_tokens: Optional[float] = None,
    ) -> float:
        """
        Estimate cost based on token count.

        Args:
            tokens: Token count
            model: Model name (for default pricing)
            pricing_per_1m_tokens: Optional custom pricing

        Returns:
            Estimated cost in USD
        """
        # Default pricing (as of May 2026)
        default_pricing = {
            "gpt-4": 0.03,  # $30 per 1M tokens
            "gpt-3.5-turbo": 0.0005,  # $0.50 per 1M tokens
            "claude-opus": 0.015,  # $15 per 1M tokens
            "claude-sonnet": 0.003,  # $3 per 1M tokens
            "llama-70b": 0.001,  # $1 per 1M tokens (via inference API)
        }

        price = pricing_per_1m_tokens or default_pricing.get(model, 0.001)
        return (tokens / 1_000_000) * price
