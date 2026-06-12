from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    enable_live_llm: bool = False
    request_timeout_sec: int = 25

    default_provider: str = "groq"

    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "qwen2.5-coder-32b"
    groq_fast_model: str = "llama-3.1-8b-instant"

    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "qwen2.5-coder:14b"
    ollama_fast_model: str = "llama3.1:8b"


settings = Settings()
