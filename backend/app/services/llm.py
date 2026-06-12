from dataclasses import dataclass

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from app.core.config import settings


def build_llm(model: str, provider: str | None = None) -> ChatOpenAI:
    active = provider or settings.default_provider
    if active == "ollama":
        return ChatOpenAI(
            model=model,
            base_url=settings.ollama_base_url,
            api_key="ollama",
            temperature=0,
        )

    return ChatOpenAI(
        model=model,
        base_url=settings.groq_base_url,
        api_key=settings.groq_api_key,
        temperature=0,
    )


@dataclass
class LLMOutput:
    text: str
    provider: str
    model: str


def should_use_live_llm() -> bool:
    if not settings.enable_live_llm:
        return False
    key = settings.groq_api_key.strip()
    if settings.default_provider == "groq":
        return bool(key and not key.startswith("sample_"))
    return settings.default_provider == "ollama"


def invoke_llm(prompt: str, fast: bool = True) -> LLMOutput:
    provider = settings.default_provider
    if provider == "groq":
        model = settings.groq_fast_model if fast else settings.groq_model
    else:
        model = settings.ollama_fast_model if fast else settings.ollama_model

    llm = build_llm(model=model, provider=provider)
    message = llm.invoke([HumanMessage(content=prompt)])
    return LLMOutput(text=str(message.content), provider=provider, model=model)
