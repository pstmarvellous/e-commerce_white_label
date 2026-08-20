from .base import BaseLLMProvider
from .openai_compatible import OpenAICompatibleLLMProvider
from .rule_based import RuleBasedMockLLMProvider

_PROVIDERS: dict[str, type[BaseLLMProvider]] = {
    "RULE_BASED": RuleBasedMockLLMProvider,
    "OPENAI": OpenAICompatibleLLMProvider,
}


def get_llm_provider(provider_name: str = "RULE_BASED") -> BaseLLMProvider:
    """Resolve and instantiate the configured conversational AI provider."""
    provider_cls = _PROVIDERS.get(provider_name.upper(), RuleBasedMockLLMProvider)
    return provider_cls()
