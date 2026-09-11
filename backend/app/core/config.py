"""
Centralized application configuration.

Everything tunable — database URL, agent provider credentials, MCP
server allowlists, eval thresholds — lives here, sourced from
environment variables / .env. No secrets or magic numbers scattered
through the codebase.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration, sourced from env vars / .env."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="AGENTCTL_", extra="ignore")

    # --- App metadata ---
    app_name: str = "agentctl"
    app_version: str = "0.1.0"
    environment: str = "development"

    # --- Database ---
    database_url: str = "postgresql+asyncpg://agentctl:agentctl@localhost:5432/agentctl"

    # --- Agent providers ---
    # Real Claude API integration is optional — the platform runs entirely
    # on the simulated provider without it. Set this to enable the real one.
    anthropic_api_key: str = ""
    default_agent_provider: str = "simulated"  # "simulated" | "anthropic"

    # --- Agent execution ---
    max_concurrent_runs: int = 5
    run_timeout_seconds: int = 300
    max_steps_per_run: int = 25

    # --- Evaluation ---
    eval_provider: str = "simulated"  # "simulated" | "anthropic"
    eval_pass_threshold: float = 0.7

    # --- RAG ---
    embedding_dimension: int = 384
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    retrieval_top_k: int = 5

    # --- Auth (simple API-key based, see app/core/security.py) ---
    admin_api_key: str = "dev-admin-key-change-me"

    # --- Logging ---
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (avoids re-parsing env on every call)."""
    return Settings()
