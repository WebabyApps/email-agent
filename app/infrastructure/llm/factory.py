from app.core.config import settings
from app.infrastructure.llm.base import LLMClient
from app.infrastructure.llm.providers import OpenAICompatibleLLM
from app.infrastructure.llm.rules import RuleBasedLLM


def build_llm_client() -> LLMClient:
    provider = settings.llm_provider.lower()
    if provider == "openai" and settings.openai_api_key:
        return OpenAICompatibleLLM(
            base_url="https://api.openai.com/v1",
            api_key=settings.openai_api_key,
            model=settings.llm_model,
        )
    if provider == "openrouter" and settings.openrouter_api_key:
        return OpenAICompatibleLLM(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.openrouter_api_key,
            model=settings.llm_model,
            default_headers={"HTTP-Referer": "https://local.ai-office-mail-agent"},
        )
    if provider == "ollama":
        return OpenAICompatibleLLM(
            base_url=f"{settings.ollama_base_url.rstrip('/')}/v1",
            api_key=None,
            model=settings.llm_model,
        )
    if provider == "azure" and settings.azure_openai_endpoint and settings.azure_openai_api_key:
        base = str(settings.azure_openai_endpoint).rstrip("/")
        return OpenAICompatibleLLM(
            base_url=f"{base}/openai/deployments/{settings.llm_model}",
            api_key=settings.azure_openai_api_key,
            model=settings.llm_model,
            default_headers={"api-key": settings.azure_openai_api_key},
        )
    return RuleBasedLLM()
