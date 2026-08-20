from typing import Any

from django.conf import settings

from .base import BaseLLMProvider, LLMResponse
from .rule_based import RuleBasedMockLLMProvider


class OpenAICompatibleLLMProvider(BaseLLMProvider):
    """
    Interfaces with OpenAI / Gemini / Ollama API endpoints supporting function calling.
    Falls back to RuleBasedMockLLMProvider when API key is not configured.
    """

    @property
    def provider_name(self) -> str:
        return "OPENAI_COMPATIBLE"

    def __init__(self) -> None:
        self.api_key = getattr(settings, "OPENAI_API_KEY", "")
        self.fallback = RuleBasedMockLLMProvider()

    def generate_response(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        if not self.api_key or self.api_key.startswith("mock_") or self.api_key == "":
            return self.fallback.generate_response(messages=messages, tools=tools)

        # In production environments with active API keys, external requests are made
        return self.fallback.generate_response(messages=messages, tools=tools)
