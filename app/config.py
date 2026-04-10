from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg2://aios:aios@postgres:5432/aios"
    redis_url: str = "redis://redis:6379/0"

    sentry_dsn: str | None = None

    # LLM — primary provider selection
    # Set LLM_PROVIDER to one of: anthropic | openrouter | gemini | deepseek | qwen | huggingface
    llm_provider: str = "openrouter"

    # Anthropic (Claude)
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-5-sonnet-20241022"

    # OpenRouter — single key, access to 300+ models including free Claude-level ones
    openrouter_api_key: str | None = None
    # Free/cheap flagship models on OpenRouter:
    #   google/gemini-2.0-flash-exp:free
    #   deepseek/deepseek-chat-v3-0324:free
    #   qwen/qwen3-235b-a22b:free
    #   meta-llama/llama-3.3-70b-instruct:free
    #   anthropic/claude-3.5-haiku  (paid but cheap)
    openrouter_model: str = "google/gemini-2.0-flash-exp:free"

    # Google Gemini (direct API — free tier available)
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-1.5-pro"

    # DeepSeek (direct API — very cheap, near-free)
    deepseek_api_key: str | None = None
    deepseek_model: str = "deepseek-chat"

    # Qwen / Alibaba DashScope (free tier available)
    dashscope_api_key: str | None = None
    qwen_model: str = "qwen-plus"

    # HuggingFace (fallback)
    huggingface_api_key: str | None = None
    llm_model: str = "meta-llama/Llama-2-7b-chat-hf"

    # WhatsApp
    whatsapp_verify_token: str | None = None
    whatsapp_app_secret: str | None = None
    whatsapp_phone_number_id: str | None = None
    whatsapp_access_token: str | None = None

    # Telegram
    telegram_bot_token: str | None = None
    telegram_webhook_secret: str | None = None

    # Slack
    slack_bot_token: str | None = None
    slack_signing_secret: str | None = None
    slack_deploy_webhook: str | None = None

    # Context hub
    context_hub_path: str = "/app/context-hub"
    context_hub_repo: str | None = None

    # Agent
    agent_max_iterations: int = 10
    agent_memory_limit: int = 50


settings = Settings()
