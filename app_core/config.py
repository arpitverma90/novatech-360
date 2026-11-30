"""Centralized configuration loader with secure environment & secrets handling."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

# Must be set before importing sqlalchemy in Windows environments where C-extension DLLs are restricted.
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)


@dataclass(frozen=True)
class AppConfig:
    """Immutable application configuration."""

    app_title: str = "Apex Mobility & Engineering Ltd."
    app_subtitle: str = "Cross-Functional Enterprise Intelligence & Decision Support Platform"
    pg_host: str = os.getenv("PG_HOST", "localhost")
    pg_port: int = int(os.getenv("PG_PORT", "5432"))
    pg_database: str = os.getenv("PG_DATABASE", "novatech")
    pg_user: str = os.getenv("PG_USER", "postgres")
    pg_password: str = os.getenv("PG_PASSWORD", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_max_tokens: int = int(os.getenv("OPENAI_MAX_TOKENS", "1400"))
    openai_temperature: float = float(os.getenv("OPENAI_TEMPERATURE", "0.2"))
    ai_cache_ttl_seconds: int = int(os.getenv("AI_CACHE_TTL_SECONDS", "1800"))
    ai_daily_call_limit: int = int(os.getenv("AI_DAILY_CALL_LIMIT", "200"))
    audit_log_path: Path = BASE_DIR / "logs" / "ai_audit_log.jsonl"

    @property
    def sqlalchemy_url(self) -> str:
        """Return SQLAlchemy PostgreSQL connection URL."""
        user = quote_plus(self.pg_user)
        if self.pg_password:
            pwd = quote_plus(self.pg_password)
            auth = f"{user}:{pwd}"
        else:
            auth = user
        return f"postgresql+psycopg2://{auth}@{self.pg_host}:{self.pg_port}/{self.pg_database}"

    @property
    def ai_enabled(self) -> bool:
        """Whether an OpenAI API key is configured."""
        return bool(self.openai_api_key)


def get_config() -> AppConfig:
    """Return current configuration snapshot (checking runtime env overrides)."""
    return AppConfig(
        pg_host=os.getenv("PG_HOST", "localhost"),
        pg_port=int(os.getenv("PG_PORT", "5432")),
        pg_database=os.getenv("PG_DATABASE", "novatech"),
        pg_user=os.getenv("PG_USER", "postgres"),
        pg_password=os.getenv("PG_PASSWORD", ""),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        openai_max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "1400")),
        openai_temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.2")),
        ai_cache_ttl_seconds=int(os.getenv("AI_CACHE_TTL_SECONDS", "1800")),
        ai_daily_call_limit=int(os.getenv("AI_DAILY_CALL_LIMIT", "200")),
    )
