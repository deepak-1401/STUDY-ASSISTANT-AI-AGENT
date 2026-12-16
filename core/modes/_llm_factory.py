from functools import lru_cache
from langchain_ollama import ChatOllama
from core.config import llm_config


@lru_cache(maxsize=16)
def _cached_chat_ollama(
    model: str,
    base_url: str,
    temperature: float,
    reasoning: bool,
    num_ctx: int,
    num_predict: int,
    keep_alive: str,
) -> ChatOllama:
    return ChatOllama(
        model=model,
        base_url=base_url,
        temperature=temperature,
        reasoning=reasoning,
        num_ctx=num_ctx,
        num_predict=num_predict,
        keep_alive=keep_alive,
    )


def get_chat_ollama(
    model_name: str | None = None,
    temperature: float | None = None,
    num_ctx: int | None = None,
    num_predict: int | None = None,
) -> ChatOllama:
    """Returns a cached ChatOllama client matching the resolved configuration."""
    return _cached_chat_ollama(
        model=model_name or llm_config.default_model,
        base_url=llm_config.base_url,
        temperature=llm_config.temperature if temperature is None else float(temperature),
        reasoning=llm_config.reasoning,
        num_ctx=num_ctx or llm_config.num_ctx,
        num_predict=num_predict or llm_config.num_predict,
        keep_alive=llm_config.keep_alive,
    )
