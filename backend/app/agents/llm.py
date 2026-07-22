"""
Groq LLM client setup via langchain-groq.

Mandatory model: gemma2-9b-it.
llama-3.3-70b-versatile is used as an automatic fallback if the primary
model errors out (e.g. rate limit) or for steps that benefit from a
larger context window (root cause / CAPA reasoning).
"""
from langchain_groq import ChatGroq

from app.config import settings


def get_primary_llm(temperature: float = 0.2) -> ChatGroq:
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,          # gemma2-9b-it
        temperature=temperature,
    )


def get_fallback_llm(temperature: float = 0.3) -> ChatGroq:
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_fallback_model,  # llama-3.3-70b-versatile
        temperature=temperature,
    )


def invoke_with_fallback(prompt: str, use_fallback: bool = False, temperature: float = 0.2) -> str:
    """
    Calls the primary Groq model; falls back to the larger model on
    failure or when explicitly requested for a reasoning-heavy step.
    """
    llm = get_fallback_llm(temperature) if use_fallback else get_primary_llm(temperature)
    try:
        result = llm.invoke(prompt)
        return result.content
    except Exception as exc:  # noqa: BLE001 - surface a readable fallback
        if not use_fallback:
            fallback = get_fallback_llm(temperature)
            result = fallback.invoke(prompt)
            return result.content
        raise exc
