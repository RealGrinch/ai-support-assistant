"""Build the configured LLM provider."""

from __future__ import annotations

from support_assistant.config import Settings
from support_assistant.exceptions import ConfigurationError
from support_assistant.llm.base import LLMProvider
from support_assistant.llm.fake import FakeLLM


def build_llm(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "fake":
        return FakeLLM()
    if settings.llm_provider == "openai":
        from support_assistant.llm.openai_compat import OpenAICompatProvider

        return OpenAICompatProvider(
            base_url=settings.openai_base_url,
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout_seconds,
        )
    if settings.llm_provider == "gigachat":
        from support_assistant.llm.gigachat import GigaChatProvider

        return GigaChatProvider(
            credentials=settings.gigachat_credentials,
            scope=settings.gigachat_scope,
            model=settings.gigachat_model,
            auth_url=settings.gigachat_auth_url,
            base_url=settings.gigachat_base_url,
            verify_ssl=settings.gigachat_verify_ssl,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout_seconds,
        )
    if settings.llm_provider == "yandexgpt":
        from support_assistant.llm.yandexgpt import YandexGPTProvider

        return YandexGPTProvider(
            api_key=settings.yandex_api_key,
            folder_id=settings.yandex_folder_id,
            model=settings.yandex_model,
            base_url=settings.yandex_base_url,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            timeout=settings.llm_timeout_seconds,
        )
    raise ConfigurationError(f"Unknown LLM provider: {settings.llm_provider}")
