"""LLM factory — resolves agent roles to configured model instances."""

from __future__ import annotations

from functools import lru_cache

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

from crossmarket_intel.config import AgentRole, settings


def _is_anthropic_model(model_name: str) -> bool:
    return "claude" in model_name.lower()


def _is_openai_model(model_name: str) -> bool:
    if settings.openai_base_url and "openrouter.ai" in settings.openai_base_url.lower():
        return True
    return any(p in model_name.lower() for p in ("gpt", "o1", "o3", "o4"))


@lru_cache(maxsize=16)
def get_llm(role: AgentRole, *, temperature: float = 0.0) -> BaseChatModel:
    """Get a chat model instance for the given agent role.

    Uses the model configured in settings/env, with provider auto-detection.
    Results are cached so the same (role, temperature) pair returns the same instance.
    """
    model_name = settings.get_model(role)

    if _is_anthropic_model(model_name):
        return ChatAnthropic(
            model=model_name,
            api_key=settings.anthropic_api_key,
            temperature=temperature,
            max_tokens=4096,
        )
    elif _is_openai_model(model_name):
        return ChatOpenAI(
            model=model_name,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url or None,
            temperature=temperature,
        )
    else:
        # Default to Anthropic for unknown model strings
        return ChatAnthropic(
            model=model_name,
            api_key=settings.anthropic_api_key,
            temperature=temperature,
            max_tokens=4096,
        )
