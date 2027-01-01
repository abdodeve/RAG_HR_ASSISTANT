"""Settings: every value that changes between machines comes from environment variables.

Secrets (API key, database password) live in `.env`, which is never committed. This module is
the only place that reads the environment, so the rest of the code receives a plain `Settings`
object and stays easy to test (tests build a `Settings` directly, no `.env` needed).
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[3]

# Roles an API key can have (phase 9). "hr" may see sensitive chunks (salaries, named scores).
ROLE_EMPLOYEE = "employee"
ROLE_HR = "hr"
VALID_ROLES = {ROLE_EMPLOYEE, ROLE_HR}


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str = field(default="", repr=False)  # repr=False: never print the key
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    embedding_model: str = "cohere/embed-multilingual-v3.0"
    embedding_dimension: int = 1024  # must match the model; the database column uses it
    chat_model: str = ""
    postgres_host: str = "127.0.0.1"  # not "localhost": IPv6 is tried first and can time out
    postgres_port: int = 5432
    postgres_db: str = "hr_assistant"
    postgres_user: str = "hr_assistant"
    postgres_password: str = field(default="", repr=False)
    api_keys: dict = field(default_factory=dict, repr=False)  # {"key": "role"}
    rate_limit_per_minute: int = 30
    api_url: str = "http://127.0.0.1:8000"  # where the Streamlit test screen finds the API
    top_k: int = 5
    min_score: float = 0.0  # chunks less similar than this are ignored (0 = keep everything)

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


def parse_api_keys(text: str) -> dict:
    """'key1:hr,key2:employee' -> {'key1': 'hr', 'key2': 'employee'}. A bad role is an error."""
    keys = {}
    for item in filter(None, (part.strip() for part in text.split(","))):
        key, _, role = item.partition(":")
        role = role.strip() or ROLE_EMPLOYEE
        if not key.strip() or role not in VALID_ROLES:
            raise ValueError(
                f"API_KEYS entries must look like 'key:hr' or 'key:employee': {item!r}"
            )
        keys[key.strip()] = role
    return keys


def load_settings() -> Settings:
    """Read `.env` (if present) and the environment into a Settings object."""
    load_dotenv(REPO_ROOT / ".env")
    env = os.environ
    return Settings(
        openrouter_api_key=env.get("OPENROUTER_API_KEY", ""),
        openrouter_base_url=env.get("OPENROUTER_BASE_URL") or Settings.openrouter_base_url,
        embedding_model=env.get("EMBEDDING_MODEL") or Settings.embedding_model,
        embedding_dimension=int(env.get("EMBEDDING_DIMENSION") or Settings.embedding_dimension),
        chat_model=env.get("CHAT_MODEL", ""),
        postgres_host=env.get("POSTGRES_HOST") or Settings.postgres_host,
        postgres_port=int(env.get("POSTGRES_PORT") or Settings.postgres_port),
        postgres_db=env.get("POSTGRES_DB") or Settings.postgres_db,
        postgres_user=env.get("POSTGRES_USER") or Settings.postgres_user,
        postgres_password=env.get("POSTGRES_PASSWORD", ""),
        api_keys=parse_api_keys(env.get("API_KEYS", "")),
        rate_limit_per_minute=int(env.get("RATE_LIMIT_PER_MINUTE") or 30),
        api_url=env.get("API_URL") or Settings.api_url,
        top_k=int(env.get("TOP_K") or Settings.top_k),
        min_score=float(env.get("MIN_SCORE") or Settings.min_score),
    )
