# AI LLM Provider Integration Guide

## 1. Provider Abstraction Architecture

CommerceForge decouples the AI conversational layer from specific LLM vendors using the `BaseLLMProvider` interface.

```mermaid
classDiagram
    class BaseLLMProvider {
        <<Abstract>>
        +str provider_name
        +generate_response(messages, tools) LLMResponse
    }

    class OpenAICompatibleLLMProvider {
        +provider_name: "OPENAI_COMPATIBLE"
        +str api_key
        +generate_response()
    }

    class RuleBasedMockLLMProvider {
        +provider_name: "RULE_BASED_MOCK"
        +generate_response()
    }

    BaseLLMProvider <|-- OpenAICompatibleLLMProvider
    BaseLLMProvider <|-- RuleBasedMockLLMProvider
```

---

## 2. Configuration & Environment Variables

| Variable | Description | Default |
|---|---|---|
| `CHATBOT_LLM_PROVIDER` | `RULE_BASED`, `OPENAI` | `RULE_BASED` |
| `OPENAI_API_KEY` | API Key for external LLM service | `""` |
| `OPENAI_MODEL_NAME` | Model identifier (e.g. `gpt-4o-mini`, `gemini-1.5-pro`) | `gpt-4o-mini` |

---

## 3. Function Calling Protocol

When configuring custom LLM models, ensure tools adhere to the standard OpenAI-compatible tool specifications registered in `apps.chatbot.tools.registry.CHATBOT_TOOL_DEFINITIONS`.
